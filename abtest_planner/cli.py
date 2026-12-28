"""Command-line interface for abtest-planner.

Examples:
    abtest-planner size --baseline 0.10 --lift 0.02
    abtest-planner power --baseline 0.10 --treatment 0.12 --n 3800
    abtest-planner assess --control-conv 500 --control-n 5000 \
        --treat-conv 560 --treat-n 5000 --lift 0.02
"""

from __future__ import annotations

import argparse
import sys

from abtest_planner.stats import (
    assess_result,
    power_two_proportions,
    sample_size_two_proportions,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="abtest-planner",
        description="Sample size, power and underpowered-result checks for A/B tests",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    size = sub.add_parser("size", help="sample size per group needed to detect a lift")
    size.add_argument("--baseline", type=float, required=True, help="control rate, e.g. 0.10")
    size.add_argument("--lift", type=float, required=True, help="absolute lift, e.g. 0.02")
    size.add_argument("--alpha", type=float, default=0.05, help="two-sided significance (default 0.05)")
    size.add_argument("--power", type=float, default=0.8, help="target power (default 0.8)")

    power = sub.add_parser("power", help="power achieved with a given sample size")
    power.add_argument("--baseline", type=float, required=True)
    power.add_argument("--treatment", type=float, required=True, help="true treatment rate")
    power.add_argument("--n", type=int, required=True, help="visitors per group")
    power.add_argument("--alpha", type=float, default=0.05)

    assess = sub.add_parser("assess", help="check a finished test for significance and power")
    assess.add_argument("--control-conv", type=int, required=True)
    assess.add_argument("--control-n", type=int, required=True)
    assess.add_argument("--treat-conv", type=int, required=True)
    assess.add_argument("--treat-n", type=int, required=True)
    assess.add_argument("--lift", type=float, required=True, help="target absolute lift")
    assess.add_argument("--alpha", type=float, default=0.05)
    assess.add_argument("--min-power", type=float, default=0.8)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "size":
            n = sample_size_two_proportions(args.baseline, args.lift, args.alpha, args.power)
            print(f"Required sample size: {n:,} visitors per group ({2 * n:,} in total)")
        elif args.command == "power":
            p = power_two_proportions(args.baseline, args.treatment, args.n, args.alpha)
            print(f"Power with n={args.n:,} per group: {p:.1%}")
        elif args.command == "assess":
            r = assess_result(
                args.control_conv,
                args.control_n,
                args.treat_conv,
                args.treat_n,
                args.lift,
                args.alpha,
                args.min_power,
            )
            print(f"Observed lift:    {r.observed_lift:+.4f}")
            low, high = r.lift_ci
            ci_label = f"{100 * (1 - args.alpha):g}% CI for lift:"
            print(f"{ci_label:<17} {low:+.4f} to {high:+.4f}")
            print(f"p-value:          {r.p_value:.4f}")
            print(f"Power for target: {r.achieved_power:.1%}")
            print(f"Verdict:          {r.verdict}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
