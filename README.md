# abtest-planner

[![CI](https://github.com/Chandra-Prkash/abtest-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/Chandra-Prkash/abtest-planner/actions/workflows/ci.yml)

A small Python tool that answers two questions A/B tests often get wrong:

1. **Before the test:** how many visitors do I need to detect the lift I care about?
2. **After the test:** a result is "significant", but could the test actually have
   detected the lift I was looking for?

Significance alone does not show that a test was powered to find the effect it is
being used to claim. A small test that shows a big jump will often report a
significant result that overstates the true effect. `abtest-planner assess` reports
both significance and power, so an underpowered "win" is flagged instead of shipped.

## Install

```bash
pip install -r requirements.txt
```

## Usage

**1. Plan a test: sample size per group**

```bash
python -m abtest_planner size --baseline 0.10 --lift 0.02
```

```
Required sample size: 3,841 visitors per group (7,682 in total)
```

Detecting a lift from 10% to 12% with two-sided alpha 0.05 and 80% power needs
about 3,841 visitors per group. This matches standard online calculators.

**2. Check the power of a planned sample**

```bash
python -m abtest_planner power --baseline 0.10 --treatment 0.12 --n 1000
```

```
Power with n=1,000 per group: 29.8%
```

Only 1,000 per group gives about a 30% chance of detecting that lift.

**3. Assess a finished test**

```bash
python -m abtest_planner assess --control-conv 20 --control-n 200 \
    --treat-conv 35 --treat-n 200 --lift 0.01
```

```
Observed lift:    +0.0750
p-value:          0.0294
Power for target: 6.2%
Verdict:          significant, but the test was underpowered for the target lift: a significant result from a small sample is likely to overstate the effect
```

The p-value is below 0.05, so the result is "significant". But with 200 visitors
per arm, the test had only 6% power for a 1-point lift. This is the case the tool
is designed to catch.

To install it as a command, run `pip install -e .` from the project folder. You can then
use `abtest-planner size ...` in place of `python -m abtest_planner size ...`.

## How it works

- **Sample size:** the standard normal-approximation formula for two proportions,
  using the pooled variance under the null and the unpooled variance under the
  alternative. Results are rounded up to a whole visitor.
- **Power:** the probability that the observed difference lands in either rejection
  region, given the true treatment rate.
- **p-value:** pooled two-proportion z-test, two-sided.
- **Assessment:** power is computed for the *target* lift you chose in advance,
  not the observed one. Using the observed lift would make every test look
  adequately powered after the fact.

## Limitations

- Uses the normal approximation, which is accurate for typical conversion rates and
  reasonable sample sizes. For very small samples or rates near 0 or 1, use an exact
  method.
- Assumes a single two-arm test with independent visitors and no peeking. Repeated
  looks at the data inflate false positives; use a sequential method for that.

## Tests

```bash
python -m pytest -q
```

The tests check the sample-size calculation against a published reference value,
confirm that power at the planned sample size is close to the target, and confirm
that an underpowered significant result is flagged.

## License

MIT. See [LICENSE](LICENSE).
