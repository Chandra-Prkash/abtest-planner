import pytest

from abtest_planner import (
    assess_result,
    lift_confidence_interval,
    power_two_proportions,
    sample_size_two_proportions,
    two_proportion_p_value,
)


def test_sample_size_matches_reference_value():
    # 10% -> 12%, two-sided alpha 0.05, power 0.8. Standard calculators give ~3,834 per arm.
    n = sample_size_two_proportions(0.10, 0.02, alpha=0.05, power=0.8)
    assert 3800 <= n <= 3870


def test_sample_size_is_rounded_up_integer():
    n = sample_size_two_proportions(0.10, 0.02)
    assert isinstance(n, int)


def test_power_at_planned_sample_size_is_close_to_target():
    n = sample_size_two_proportions(0.10, 0.02, alpha=0.05, power=0.8)
    achieved = power_two_proportions(0.10, 0.12, n, alpha=0.05)
    assert achieved == pytest.approx(0.8, abs=0.01)


def test_power_increases_with_sample_size():
    small = power_two_proportions(0.10, 0.12, 500)
    large = power_two_proportions(0.10, 0.12, 5000)
    assert small < large


def test_power_is_alpha_when_there_is_no_effect():
    assert power_two_proportions(0.10, 0.10, 1000, alpha=0.05) == 0.05


def test_p_value_is_one_for_identical_rates():
    assert two_proportion_p_value(100, 1000, 100, 1000) == pytest.approx(1.0)


def test_p_value_detects_a_clear_difference():
    assert two_proportion_p_value(100, 1000, 150, 1000) < 0.05


def test_significant_but_underpowered_is_flagged():
    # Small sample, big observed jump: significant, but nowhere near enough
    # power to have detected a 1-point lift.
    result = assess_result(
        control_conversions=20,
        control_n=200,
        treatment_conversions=35,
        treatment_n=200,
        target_lift=0.01,
    )
    assert result.significant
    assert not result.adequately_powered
    assert "underpowered" in result.verdict


def test_well_powered_significant_result_is_accepted():
    result = assess_result(
        control_conversions=1000,
        control_n=10000,
        treatment_conversions=1250,
        treatment_n=10000,
        target_lift=0.025,
    )
    assert result.significant
    assert result.adequately_powered
    assert result.verdict == "significant and adequately powered"


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(baseline=0.0, target_lift=0.01),
        dict(baseline=1.2, target_lift=0.01),
        dict(baseline=0.10, target_lift=0.0),
        dict(baseline=0.10, target_lift=0.95),
    ],
)
def test_invalid_inputs_raise(kwargs):
    with pytest.raises(ValueError):
        sample_size_two_proportions(**kwargs)


@pytest.mark.parametrize(
    "counts, message",
    [
        ((1200, 1000, 100, 1000), "control conversions"),
        ((100, 1000, 1200, 1000), "treatment conversions"),
        ((100, 1000, -5, 1000), "treatment conversions"),
        ((0, 0, 100, 1000), "control sample size"),
    ],
)
def test_impossible_counts_raise(counts, message):
    with pytest.raises(ValueError, match=message):
        two_proportion_p_value(*counts)


def test_lift_interval_matches_newcombe_published_example():
    # Newcombe (1998), Statistics in Medicine 17:873-890, method 10:
    # 56/70 versus 48/80 gives a 95% interval of 0.0524 to 0.3339.
    low, high = lift_confidence_interval(48, 80, 56, 70)
    assert low == pytest.approx(0.0524, abs=5e-5)
    assert high == pytest.approx(0.3339, abs=5e-5)


def test_lift_interval_flips_sign_when_groups_are_swapped():
    low, high = lift_confidence_interval(48, 80, 56, 70)
    assert lift_confidence_interval(56, 70, 48, 80) == pytest.approx((-high, -low))


def test_lift_interval_is_wider_at_higher_confidence():
    low95, high95 = lift_confidence_interval(100, 1000, 130, 1000, alpha=0.05)
    low99, high99 = lift_confidence_interval(100, 1000, 130, 1000, alpha=0.01)
    assert low99 < low95 < 0.03 < high95 < high99


def test_lift_interval_has_width_when_nobody_converts():
    # The simple normal interval collapses to zero width here.
    low, high = lift_confidence_interval(0, 50, 0, 50)
    assert -1 <= low < 0 < high <= 1


def test_assessment_includes_lift_interval():
    result = assess_result(20, 200, 35, 200, target_lift=0.01)
    assert result.lift_ci == lift_confidence_interval(20, 200, 35, 200)
