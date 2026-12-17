#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${SLURM_JOB_ID:?Use run.sh to request a CPU allocation}"
unset GITHUB_TOKEN GH_TOKEN GIT_ASKPASS SSH_AUTH_SOCK GIT_CONFIG_PARAMETERS
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
mode=$1;export EC_ROOT=$2 RUN_HOME=$3
python=$4;node=$5;hash=$6;repo=$7
export PATH="$(dirname "$node"):$(dirname "$python"):/usr/local/bin:/usr/bin:/bin"
export OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 OMP_NUM_THREADS=2 NUMEXPR_MAX_THREADS=2 PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export MPLCONFIGDIR="$RUN_HOME/mpl" MPLBACKEND=Agg
cd "$repo"
git cat-file -e "$hash^{commit}"
temp=$(mktemp -d "$RUN_HOME/build-${SLURM_JOB_ID}-XXXX")
trap 'echo "$SLURM_JOB_ID | status $? | $BASH_COMMAND" >>"$RUN_HOME/logs/failures.txt"' ERR
snapshot(){
  local rev=$1 target=$2
  mkdir -p "$target"
  git archive --format=tar "$rev" | tar -xf - -C "$target"
}
snapshot "$hash" "$temp/clean"
base=$(cd "$temp/clean" && "$python" -c 'import json;print(json.load(open("trade/config.json"))["base"])')
snapshot "$base" "$temp/legacy"
for part in legacy clean;do
 (
  cd "$temp/$part"
  "$python" -B websrc/build.py
  "$node" websrc/model.test.cjs
  (cd websrc && "$python" -B -m unittest -v test_forecast)
 ) >"$RUN_HOME/logs/${part}-${SLURM_JOB_ID}.log" 2>&1
done
cd "$temp/clean"
# The generated candidate remains private until reviewed and restaged.
mkdir -p "$RUN_HOME/release"
"$python" -B websrc/build.py --output "$RUN_HOME/release/index.html"
cmp index.html "$RUN_HOME/release/index.html"
if ! cmp -s index.html "$temp/legacy/index.html";then
 echo "Release candidate differs from the tracked historical build. Review the candidate before committing the artifact."
fi
"$node" websrc/trade.test.cjs > "$RUN_HOME/logs/model-${SLURM_JOB_ID}.json"
"$python" -B -m unittest discover -s trade -p 'test_*.py' -v
export STUDY_COMMIT=$hash
printf 'Job %s on %s | partition %s | account %s | QoS %s | commit %s\n' \
  "$SLURM_JOB_ID" "$(hostname)" "${SLURM_JOB_PARTITION:-unknown}" "${SLURM_JOB_ACCOUNT:-unknown}" "${SLURM_JOB_QOS:-unknown}" "$hash"
browser_failures=0
check_browser(){
  local label=$1 page=$2 dest=$3 rc
  if "$python" -B trade/browser.py "$page" "$dest";then
    printf 'Passed %s browser checks\n' "$label"
  else
    rc=$?
    browser_failures=$((browser_failures+1))
    printf '%s | status %s | %s browser checks failed. Release blocked.\n' \
      "$SLURM_JOB_ID" "$rc" "$label" | tee -a "$RUN_HOME/logs/failures.txt" >&2
  fi
}
check_browser fixture index.html "$RUN_HOME/fixture-browser"
for phase in smoke full;do
 if [[ "$phase" == full ]];then
    mkdir -p "$RUN_HOME/full"
    for v in V202501 V202601;do
       if [[ ! -e "$RUN_HOME/full/$v" ]];then
           cp -R "$RUN_HOME/smoke/$v" "$RUN_HOME/full/$v"
       fi
    done
 fi
 export STUDY_MODE=$phase TRADE_OUT="$RUN_HOME/$phase"
 mkdir -p "$TRADE_OUT"
 "$python" -B trade/pipeline.py
 check_browser "$phase" "$TRADE_OUT/private/index.html" "$TRADE_OUT/browser"
 if [[ "$mode" == smoke ]];then break;fi
done
if (( browser_failures ));then
  echo "$browser_failures browser check groups failed. Inspect the logs before release." >&2
  exit 1
fi
printf '%s\n' "Completed $mode at $hash for $SLURM_JOB_ID"
