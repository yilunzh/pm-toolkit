"""Approximate sample size for a two-proportion, fixed-horizon, equal-allocation experiment.

  python3 sample_size.py --baseline 0.02 --target 0.03 [--monthly-visitors 1000] [--alpha 0.05] [--power 0.8]

Defaults: two-sided alpha 0.05, power 0.80, independent visitors, binary outcomes. Cluster designs,
rare events and sequential methods need other methods. Traffic means visitors eligible for the
experiment, not total sessions. A planning estimate, not evidence of uplift or guarantee eligibility.
"""
import argparse
import json
import math
from statistics import NormalDist


def sample_size(baseline, target, monthly_visitors=None, alpha=.05, power=.8):
    vals = (baseline, target, alpha, power)
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in vals):
        raise ValueError("Rates, alpha and power must be finite numbers.")
    if not 0 < baseline < target < 1:
        raise ValueError("Require 0 < baseline < target < 1; rates are proportions.")
    if not 0 < alpha < 1 or not .5 < power < 1:
        raise ValueError("Require 0 < alpha < 1 and .5 < power < 1.")
    if monthly_visitors is not None and (isinstance(monthly_visitors, bool) or not math.isfinite(monthly_visitors) or monthly_visitors <= 0):
        raise ValueError("Monthly eligible visitors must be positive and finite.")
    p = (baseline + target) / 2
    z = NormalDist().inv_cdf(1-alpha/2)
    zp = NormalDist().inv_cdf(power)
    n = math.ceil((z*math.sqrt(2*p*(1-p)) + zp*math.sqrt(baseline*(1-baseline)+target*(1-target)))**2 / (target-baseline)**2)
    return {"per_variant": n, "total_visitors": 2*n,
            "estimated_months": round(2*n/monthly_visitors, 2) if monthly_visitors else None,
            "absolute_percentage_points": round(100*(target-baseline), 4),
            "relative_lift_percent": round(100*(target/baseline-1), 4),
            "alpha_two_sided": alpha, "power": power,
            "method": "Normal approximation, equal allocation, independent visitors, binary outcomes, fixed horizon",
            "limitation": "Planning estimate, not evidence of uplift or guarantee eligibility."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--baseline", required=True, type=float)
    p.add_argument("--target", required=True, type=float)
    p.add_argument("--monthly-visitors", type=float)
    p.add_argument("--alpha", type=float, default=.05)
    p.add_argument("--power", type=float, default=.8)
    a = p.parse_args(argv)
    try:
        result = sample_size(a.baseline, a.target, a.monthly_visitors, a.alpha, a.power)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
