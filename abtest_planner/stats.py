"""Two-proportion A/B test statistics.

Uses the pooled-variance z-test for the null hypothesis and the unpooled
variance for the alternative, which is the standard textbook approach
(e.g. Fleiss, Levin & Paik). Two-sided tests throughout.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from math import sqrt

from scipy.stats import norm


def _validate_rate(name: str, value: float) -> None:
    if not 0.0 < value < 1.0:
        raise ValueError(f"{name} must be strictly between 0 and 1, got {value}")


def _validate_alpha_power(alpha: float, power: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"alpha must be between 0 and 1, got {alpha}")
    if not 0.0 < power < 1.0:
        raise ValueError(f"power must be between 0 and 1, got {power}")


def _validate_counts(group: str, conversions: int, n: int) -> None:
    if n <= 0:
        raise ValueError(f"{group} sample size must be positive, got {n}")
    if not 0 <= conversions <= n:
        raise ValueError(
            f"{group} conversions must be between 0 and the sample size ({n}), got {conversions}"
        )


def sample_size_two_proportions(
    baseline: float,
    target_lift: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> int:
    """Return the required sample size per group for a two-sided test.

    Args:
        baseline: Control conversion rate, e.g. 0.10 for 10%.
        target_lift: Absolute difference you want to be able to detect,
            e.g. 0.02 for +2 percentage points. May be negative.
        alpha: Two-sided significance level.
        power: Desired probability of detecting ``target_lift`` if it is real.

    Returns:
        The smallest integer n per group that reaches ``power``.
    """
    _validate_rate("baseline", baseline)
    _validate_alpha_power(alpha, power)
    treatment = baseline + target_lift
    _validate_rate("baseline + target_lift", treatment)
    if target_lift == 0:
        raise ValueError("target_lift must be non-zero")

    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)
    pooled = (baseline + treatment) / 2
    se_null = sqrt(2 * pooled * (1 - pooled))
    se_alt = sqrt(baseline * (1 - baseline) + treatment * (1 - treatment))
    n = ((z_alpha * se_null + z_beta * se_alt) ** 2) / (target_lift**2)

    # Round up: a fractional visitor cannot be assigned.
    return math.ceil(n)


def power_two_proportions(
    baseline: float,
    treatment_rate: float,
    n_per_group: int,
    alpha: float = 0.05,
) -> float:
    """Return the power of a two-sided test with ``n_per_group`` per arm.

    Power is the probability of rejecting the null when the true treatment
    rate is ``treatment_rate``.
    """
    _validate_rate("baseline", baseline)
    _validate_rate("treatment_rate", treatment_rate)
    _validate_alpha_power(alpha, 0.5)
    if n_per_group <= 0:
        raise ValueError("n_per_group must be positive")

    delta = treatment_rate - baseline
    if delta == 0:
        return alpha  # under the null, power equals the false-positive rate
    z_alpha = norm.ppf(1 - alpha / 2)
    pooled = (baseline + treatment_rate) / 2
    se_null = sqrt(2 * pooled * (1 - pooled) / n_per_group)
    se_alt = sqrt(
        (baseline * (1 - baseline) + treatment_rate * (1 - treatment_rate)) / n_per_group
    )
    # Two-sided: probability that the observed difference lands in either
    # rejection region (beyond +/- z_alpha * se_null).
    upper = norm.cdf((abs(delta) - z_alpha * se_null) / se_alt)
    lower = norm.cdf((-abs(delta) - z_alpha * se_null) / se_alt)
    return float(upper + lower)


def two_proportion_p_value(
    control_conversions: int,
    control_n: int,
    treatment_conversions: int,
    treatment_n: int,
) -> float:
    """Return the two-sided p-value of the pooled two-proportion z-test."""
    _validate_counts("control", control_conversions, control_n)
    _validate_counts("treatment", treatment_conversions, treatment_n)
    p1 = control_conversions / control_n
    p2 = treatment_conversions / treatment_n
    pooled = (control_conversions + treatment_conversions) / (control_n + treatment_n)
    se = sqrt(pooled * (1 - pooled) * (1 / control_n + 1 / treatment_n))
    if se == 0:
        return 1.0
    z = (p2 - p1) / se
    return float(2 * norm.sf(abs(z)))


@dataclass(frozen=True)
class AssessmentResult:
    p_value: float
    observed_lift: float
    achieved_power: float
    significant: bool
    adequately_powered: bool

    @property
    def verdict(self) -> str:
        if self.significant and self.adequately_powered:
            return "significant and adequately powered"
        if self.significant and not self.adequately_powered:
            return (
                "significant, but the test was underpowered for the target lift: "
                "a significant result from a small sample is likely to overstate the effect"
            )
        if not self.significant and not self.adequately_powered:
            return "not significant and underpowered: this test cannot rule out the target lift"
        return "not significant, but adequately powered: the target lift is unlikely"


def assess_result(
    control_conversions: int,
    control_n: int,
    treatment_conversions: int,
    treatment_n: int,
    target_lift: float,
    alpha: float = 0.05,
    min_power: float = 0.8,
) -> AssessmentResult:
    """Check whether a finished test is both significant and adequately powered.

    Significance alone does not show that the test could have detected the
    lift you care about. This function reports both, so an underpowered
    "win" is not mistaken for a reliable one.
    """
    p_value = two_proportion_p_value(
        control_conversions, control_n, treatment_conversions, treatment_n
    )
    baseline = control_conversions / control_n
    observed_lift = treatment_conversions / treatment_n - baseline
    achieved_power = power_two_proportions(
        baseline=baseline,
        treatment_rate=baseline + target_lift,
        n_per_group=min(control_n, treatment_n),
        alpha=alpha,
    )
    return AssessmentResult(
        p_value=p_value,
        observed_lift=observed_lift,
        achieved_power=achieved_power,
        significant=p_value < alpha,
        adequately_powered=achieved_power >= min_power,
    )
