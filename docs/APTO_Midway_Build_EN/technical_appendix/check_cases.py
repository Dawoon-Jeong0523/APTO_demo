"""Check the packaged test vectors against the design, offline, with the standard library."""
from collections import Counter
from pathlib import Path
from math import isclose, log10
import json
import scenario_check

def check(condition, name):
    if not condition:
        raise ValueError(f"Unexpected result for {name}")

def call(case, func, **kwargs):
    try:
        value = func(**kwargs)
    except ValueError:
        check(case.get("reject") is True,case["id"])
        return None
    check(not case.get("reject"),case["id"])
    return value

def main():
    spec=json.loads(Path(__file__).with_name("acceptance_cases.json").read_text(encoding="utf-8"))
    counts=Counter()
    for c in spec["scenario_cases"]:
        vals = dict(spec["scenario_defaults"],**c["override"])
        out=call(c,scenario_check.evaluate,**vals)
        if out is not None:
            out["need_to_tie"]=max(0,out["rival"]-out["total"])
            check(out==c["expected"],c["id"])
        counts["scenarios"] += 1
    for c in spec["budget_cases"]:
        result=call(c,scenario_check.remaining_budget,budget=c["budget"],allocations=c["allocations"])
        check(result==c.get("balance"), c["id"])
        counts["budgets"] += 1
    for c in spec["growth_cases"]:
        result=scenario_check.cagr_to_tie(c["start"], c["target"], c["years"])
        check((result is None and c["rate"] is None) or
              (result is not None and c["rate"] is not None and isclose(result,c["rate"],abs_tol=1e-12)), c["id"])
        counts["rates"] += 1
    for c in spec["frontier_cases"]:
        observed=None
        if c["n_positive"] >=40:
            if "gain_log10" in c:
                observed=c["gain_log10"]>0.10
            elif c["prior"] is not None:
                ratio=c["current"]/c["prior"] if c["direction"]=="higher" else c["prior"]/c["current"]
                observed=log10(ratio)>0.10
        check(observed is c["jump"],c["id"])
        counts["frontiers"] += 1
    print("PASS",sum(counts.values()),"design cases",dict(counts))

if __name__=="__main__":
    main()
