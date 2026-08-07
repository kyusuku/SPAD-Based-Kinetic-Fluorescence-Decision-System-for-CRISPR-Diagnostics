# How the Real-Time SPAD UI Calculates Concentration and Confidence Bounds

This note explains the algorithms used by the current real-time SPAD dashboard after the
linear regression has been fitted. The units shown by the UI are `ug/mL` (micrograms per
millilitre, conventionally written as µg/mL).

## Overview

The real-time calculation pipeline is:

1. Apply background correction to each SPAD histogram.
2. Invert the saved linear regression to obtain one concentration estimate per valid frame.
3. Average the frame estimates into non-overlapping 2-second blocks.
4. Use the accumulated 2-second block means in a sequential Student's t calculation.
5. Display the lower bound, midpoint, and upper bound when the lower bound reaches a new
   record high.
6. Separately average the 2-second means into complete 30-second windows for the block-mean
   chart.

The important distinction is that the **confidence bounds are calculated from all accumulated
2-second block means**. The **30-second average is a separate visualization** and is not used
to calculate the confidence bounds or the POSITIVE/NEGATIVE decision.

## 1. Background-corrected signal for each frame

Each SPAD frame contains 3,840 histogram bins. The fluorescence window covers bins 1924 to
1964, inclusive, which gives 41 bins. The background is estimated from bins 2600 to 3839,
inclusive, which gives 1,240 bins.

For histogram-bin values $h_i$, the integrated signal is:

$$
S = \sum_{i=1924}^{1964} h_i
    - 41\left(\frac{1}{1240}\sum_{i=2600}^{3839}h_i\right)
$$

In words:

- Sum the counts in the 41-bin fluorescence window.
- Calculate the mean count in the background region.
- Multiply that background mean by 41.
- Subtract the estimated background contribution from the fluorescence-window sum.

## 2. Per-frame concentration estimate

The saved linear calibration is:

$$
S = 1.8989778572C + 149.325082142
$$

where $S$ is the background-corrected signal and $C$ is concentration. The UI inverts this
equation for every frame:

$$
C_{\text{frame}} = \frac{S - 149.325082142}{1.8989778572}
$$

Only finite estimates in the calibrated range from 0 to 290 ug/mL are passed into the live
plots, block averaging, and detection calculation. Malformed or out-of-range frames are
counted separately and excluded from these calculations.

## 3. Non-overlapping 2-second block means

Valid frame estimates are grouped by **active run time** into half-open 2-second intervals:

$$
[0,2), [2,4), [4,6), \ldots
$$

If block $j$ contains $N_j$ valid frame estimates, its mean is:

$$
B_j = \frac{1}{N_j}\sum_{i=1}^{N_j}C_{ij}
$$

Paused time is removed from active run time, so pausing does not advance the block index.
Empty blocks are skipped rather than filled with zero. A block with fewer valid frames can
still produce a mean from the valid frames that it contains.

## 4. Sequential confidence calculation

The dashboard does not show a confidence interval until at least 10 completed 2-second block
means are available. After that, it recalculates the statistics whenever another block is
completed, using **all completed block means since the run started**.

For $n$ block means $B_1, B_2, \ldots, B_n$, first calculate their arithmetic mean:

$$
\bar{B} = \frac{1}{n}\sum_{j=1}^{n}B_j
$$

Then calculate the sample standard deviation:

$$
s = \sqrt{\frac{\sum_{j=1}^{n}(B_j-\bar{B})^2}{n-1}}
$$

and the standard error:

$$
SE = \frac{s}{\sqrt{n}}
$$

### Alpha spending

Because the UI performs another statistical test after every new block, it uses an
alpha-spending rule instead of applying the full 0.05 significance level repeatedly.

The first statistical look occurs when $n=10$. The look number is:

$$
k = n - 9
$$

The alpha allocated to look $k$ is:

$$
\alpha_k = \frac{0.05}{k(k+1)}
$$

This sequence spends no more than 0.05 in total because:

$$
\sum_{k=1}^{\infty}\frac{0.05}{k(k+1)} = 0.05
$$

For example, at the first look, $n=10$, $k=1$, and $\alpha_1=0.025$.

### Lower bound and upper bound

Let $t^*$ be the Student's t quantile with $n-1$ degrees of freedom:

$$
t^* = t^{-1}_{n-1}(1-\alpha_k)
$$

The UI calculates:

$$
\text{Lower bound} = \bar{B} - t^*SE
$$

$$
\text{Upper bound} = \bar{B} + t^*SE
$$

### Midpoint

The midpoint is calculated directly from the two displayed bounds:

$$
\text{Midpoint}
= \frac{\text{Lower bound}+\text{Upper bound}}{2}
= \bar{B}
$$

Therefore, the midpoint is **not a separate regression result**. Because the interval is
symmetric, it is algebraically equal to the cumulative mean of the 2-second block means at
that statistical look.

If the block means have exactly zero sample variance, the current implementation does not
publish an interval because it does not manufacture a confidence result from a zero standard
error.

## 5. When the displayed values update

The statistics are recalculated after every new completed 2-second block, but the three
numbers shown in the Detection Result panel are not replaced every time.

The UI publishes a new lower bound, midpoint, and upper bound only when:

$$
\text{new lower bound} > \text{previously published lower bound}
$$

This is a strict record-high rule. If a later calculation produces a lower or equal lower
bound, the displayed triplet remains unchanged. Consequently, all three displayed numbers
represent the most recent statistical look that produced a record-high lower bound, not
necessarily the latest completed block.

## 6. POSITIVE decision and time to positive

The prototype uses 30 ug/mL as its operational decision threshold. At each statistical look,
the UI also calculates the one-sided t-test statistic and p-value:

$$
t = \frac{\bar{B}-30}{SE}
$$

$$
p = 1-F_{t,n-1}(t)
$$

The result becomes POSITIVE only when both conditions are satisfied:

$$
p < \alpha_k
$$

and

$$
\text{Lower bound} > 30\ \text{ug/mL}
$$

POSITIVE is latched: once the result becomes positive, it does not return to negative during
that run. Time to positive is saved as the active-time endpoint of the block that first
crossed the threshold. That time remains fixed, although later record-high bounds can still
update the displayed concentration values.

The upper bound is displayed for context but is not used to make the positive decision.

## 7. Complete 30-second block-mean average

The 30-second graph starts from the completed 2-second block means $B_j$. It divides active
time into complete, non-overlapping windows:

$$
(0,30], (30,60], (60,90], \ldots
$$

For 30-second window $w$, containing $m_w$ completed 2-second block means, the plotted value
is:

$$
A_w = \frac{1}{m_w}\sum_{j\in w}B_j
$$

Under continuous acquisition, one complete 30-second window normally contains 15 two-second
means. Each 2-second mean has equal weight, even if the blocks contain different numbers of
valid frames. Therefore, this is a **mean of block means**, not a direct frame-weighted mean.

The first point is plotted at 30 seconds and represents block means with timestamps greater
than 0 and less than or equal to 30 seconds. The next point is plotted at 60 seconds and
represents timestamps greater than 30 and less than or equal to 60 seconds, and so on.

Additional rules:

- Only complete 30-second active-time windows are plotted.
- The incomplete final window is omitted.
- Paused wall-clock time contributes neither frames nor elapsed active time.
- If a complete window contains some missing 2-second blocks, the available non-empty block
  means are still averaged.
- A complete window containing no block means is skipped.

The live chart uses a 0-100 ug/mL vertical axis until any 30-second average exceeds 100
ug/mL. It then uses a 0-300 ug/mL vertical axis.

## Short explanation for a teammate

> Each SPAD histogram is background-corrected, and we invert the saved linear calibration to
> obtain one concentration estimate per valid frame. We average those frame estimates into
> non-overlapping 2-second blocks. Starting with the tenth block, we use all accumulated
> block means in a sequential Student's t calculation with alpha spending. The midpoint is
> the mean of those block means, while the lower and upper bounds are the mean minus or plus
> the t critical value times the standard error. The UI only publishes a new triplet when the
> lower bound reaches a strict new high, and it latches POSITIVE when that lower bound exceeds
> the operational 30 ug/mL threshold. Separately, the 30-second graph takes an equal-weight
> average of the completed 2-second means in each complete 30-second active-time window.

## Interpretation limitations

These values should be described as the **UI's sequential t-based bounds conditional on the
saved linear calibration**. The calculation includes the observed variability among live
2-second block means, but it does not propagate uncertainty in the fitted calibration slope
or intercept. It also relies on the usual statistical assumptions behind the t calculation.

The 30 ug/mL threshold is a project-defined operational comparator for this prototype. It is
not a universal qPCR limit of detection; a qPCR limit of detection depends on the assay,
target, sample matrix, extraction method, and validation evidence.

## Relevant implementation files

- `model_equations.json`: saved calibration coefficients and valid range
- `src/app/utils/concentrationPredictor.js`: background correction and inverse regression
- `src/app/utils/blockAggregator.js`: 2-second block means
- `src/app/utils/predictionConfidence.js`: sequential t calculation and alpha spending
- `src/app/utils/detectionEngine.js`: record-high publishing and positive latch
- `src/app/App.tsx`: 30-second window calculation and display
