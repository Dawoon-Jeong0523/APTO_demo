#!/usr/bin/env bash
# Submit only. No fits, browser runs or production builds on the login host.
set -euo pipefail
umask 077
repo=$(cd "$(dirname "$0")/.." && pwd -P)
mode=${1:-}
case "$mode" in smoke|full|resume) ;; *) echo "Expected smoke, full or resume" >&2;exit 2;; esac
: "${EC_ROOT:?Set the path to the Economic Complexity directory}"
: "${RUN_HOME:?Set a private run directory outside the repository}"
mkdir -p "$RUN_HOME/logs"
home=$(cd "$RUN_HOME" && pwd -P)
case "$home/" in "$repo/"*|"$(cd "$EC_ROOT" && pwd -P)/"*) echo "Private output must be outside source trees";exit 2;; esac
if [[ -z "${STUDY_PYTHON:-}" ]];then STUDY_PYTHON=$(command -v python3);fi
if [[ -z "${STUDY_NODE:-}" ]];then STUDY_NODE=$(command -v node);fi
account=${STUDY_ACCOUNT:-pi-jevans}
partition=${STUDY_PARTITION:-jevans}
qos=${STUDY_QOS:-jevans}
hash=$(git -C "$repo" rev-parse HEAD)
git -C "$repo" diff --exit-code --quiet HEAD -- trade websrc || { echo "Commit the reviewed source before submission." >&2; exit 2; }
printf '%s | %s | %s | %s | %s | %s\n' "$(date -u +%FT%TZ)" "$mode" "$hash" "$account" "$partition" "$qos" >> "$home/logs/submissions.txt"
args=(--export=NONE --parsable --account="$account" --partition="$partition" --qos="$qos" --job-name=apto-hs6
  --cpus-per-task=10 --mem=72G --time="${STUDY_TIME:-24:00:00}" --chdir="$repo"
  --output="$home/logs/%j.log" "$repo/trade/job.sbatch" "$mode" "$EC_ROOT" "$home" "$STUDY_PYTHON" "$STUDY_NODE" "$hash" "$repo")
job=$(timeout 35s sbatch "${args[@]}" 2>>"$home/logs/submit.err") || { echo "Submission failed. See $home/logs/submit.err";exit 1; }
job=${job%%;*}
[[ "$job" =~ ^[0-9]+$ ]]
echo "$job" | tee -a "$home/logs/job_ids"
if [[ "${WAIT_FOR_JOB:-0}" == 1 ]];then
  while true;do
    state=$(squeue -h -j "$job" -o "%T %M %R") || break
    if [[ -z "$state" ]];then break;fi
    printf '%s | %s | %s\n' "$(date -u +%FT%TZ)" "$job" "$state"
    if [[ -e "$home/logs/$job.log" ]];then tail -n 1 "$home/logs/$job.log";fi
    sleep 60
  done
  sacct -j "$job" -nP --format=JobID,State,ExitCode,Elapsed,MaxRSS |tee "$home/logs/accounting-$job.txt"
  grep -q "^$job|COMPLETED|0:0|" "$home/logs/accounting-$job.txt"
  tail -n 25 "$home/logs/$job.log"
fi
