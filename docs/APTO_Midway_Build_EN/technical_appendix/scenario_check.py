#!/usr/bin/env python3
"""Illustrative arithmetic only. Pages 7–8 and 30. Uses no external data."""
from math import isclose

def evaluate(held, rival_final, losses, reference_entries, extra_entries=0,
             prevented_exits=0, basket=103):
    """All cohorts are disjoint counts. Use item-level validation before publication."""
    counts = (held, rival_final, losses, reference_entries, extra_entries, prevented_exits, basket)
    if any(type(x) is not int or x < 0 for x in counts):
        raise ValueError("Use nonnegative integer counts")
    if not basket or max(held,rival_final)>basket:
        raise ValueError("Country count outside basket")
    if not prevented_exits<=losses<=held:
        raise ValueError("Avoided losses must be a subset of baseline losses")
    retained = held-losses+prevented_exits
    new = reference_entries+extra_entries
    if new>basket-held:
        raise ValueError("Too few initially unheld goods")
    total = retained+new
    target = rival_final+1
    return {"retained":retained, "new":new, "total":total,
            "rival":rival_final, "lead_target":target if target<=basket else None,
            "need_to_lead":max(0,target-total) if target<=basket else None}

def remaining_budget(budget, allocations):
    """Use one monetary unit throughout, e.g. integer millions of dollars."""
    if any(type(n) is not int or n<0 for n in (budget,*allocations)):
        raise ValueError("Invalid budget or allocation")
    remainder = budget - sum(allocations)
    if remainder<0:
        raise ValueError("Over budget")
    return remainder

def cagr_to_tie(start_value, rival_target, years):
    if start_value<=0 or rival_target<0 or years<=0:
        return None
    return (rival_target/start_value)**(1.0/years)-1

def verify(condition):
    if not condition:
        raise ValueError("Unexpected scenario result")

def main():
    verify(evaluate(53,66,0,0)["need_to_lead"]==14)
    verify(evaluate(53,69,4,0)["need_to_lead"]==21)
    print("Illustrative assumptions only. No link between funding and numerical outcomes.")
    print("case          retained   new    total   rival   need_to_lead")
    for name,extra,saved,expected in [
          ("Reference",0,0,[49,6,55,69,15]),("A",3,0,[49,9,58,69,12]),
          ("B",1,2,[51,7,58,69,12])]:
        out = evaluate(53,69,4,6,extra,saved)
        values = [out[k] for k in ("retained","new","total","rival","need_to_lead")]
        verify(values==expected)
        print(f"{name:12}"+"".join(f"{n:8}" for n in values))
    for amounts in [[450,350,100,100],[200,250,350,200]]:
        verify(remaining_budget(1000,amounts)==0)
    verify(remaining_budget(1000,[400,350,100,100])==50)
    verify(evaluate(53,53,0,0)["need_to_lead"]==1)
    verify(evaluate(53,52,0,0)["need_to_lead"]==0)
    verify(evaluate(53,103,0,0)["need_to_lead"] is None)
    for bad in [lambda: evaluate(53,66,0,51),lambda: evaluate(53,66,2,0,1,3),
                lambda: remaining_budget(1000,[850,200])]:
        try:
            bad()
        except ValueError:
            continue
        raise ValueError("Incorrectly accepted infeasible input")
    rate=cagr_to_tie(100,150,12)
    verify(isclose(100*(1+rate)**12,150))
    verify(cagr_to_tie(0,150,12) is None and cagr_to_tie(100,150,0) is None)
    print(f"CAGR to tie in the fictitious dollar example: {rate:.2%}")
    print("PASS: case arithmetic, budgets and boundaries.")

if __name__=="__main__":
    main()
