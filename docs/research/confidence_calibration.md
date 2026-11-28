# 🎯 Student Confidence & Prediction Error Calibration (Approach A)

## 1. Research Motivation
In educational data science, cognitive competence must be coupled with **metacognitive self-awareness** (Flavell, 1979). An AI tutor must not merely assess correctness; it must determine whether a student can accurately calibrate their own capability.
- **Overconfidence:** High confidence on incorrect analyses can lead to dangerous real-world data decisions (e.g. false positives in medical or financial data).
- **Underconfidence:** Low confidence despite correct execution signifies imposter hesitation, where premature fading can induce cognitive anxiety.

## 2. Confidence Capture Protocol
Following every analytical task attempt, students are prompted to rate their subjective certainty:
$$\text{Confidence} \in \{1, 2, 3, 4, 5\}$$
- **1:** Pure Guessing / Unsure
- **2:** Low Confidence
- **3:** Moderate Confidence
- **4:** High Confidence
- **5:** Absolute Certainty

Normalized subjective confidence is computed as:
$$c_{norm} = \frac{\text{Confidence}}{5.0} \in [0.20, 1.00]$$

## 3. Mathematical Metrics

### 3.1 Brier Score
The model's probability calibration is evaluated via the quadratic Brier score:
$$BS = \frac{1}{N} \sum_{i=1}^N (p_i - y_i)^2$$
Where:
- $p_i \in [0, 1]$ is the model's predicted probability of success under the Beta-Binomial prior/posterior.
- $y_i \in \{0, 1\}$ is the actual empirical outcome (1 = Success, 0 = Failure).
- $N$ is total task attempts.

A **Brier Score of 0.00** represents perfect probability calibration. In our empirical testing across 40 benchmark tasks, DataMind maintains a Brier Score $< 0.20$.

### 3.2 Confidence Calibration Error
The individual metacognitive gap for attempt $i$ is:
$$\Delta C_i = c_{norm, i} - y_i$$
- **Overconfidence:** $c_{norm, i} \ge 0.80$ (rating 4 or 5) and $y_i = 0$.
- **Underconfidence:** $c_{norm, i} \le 0.40$ (rating 1 or 2) and $y_i = 1$.
- **Calibrated:** $c_{norm}$ aligns with outcome $y_i$.

### 3.3 Metacognitive Indices
- **Overconfidence Rate (OCR):**
  $$OCR = \frac{\text{Overconfident Attempts}}{N} \times 100$$
- **Underconfidence Rate (UCR):**
  $$UCR = \frac{\text{Underconfident Attempts}}{N} \times 100$$
- **Reliability Diagram:** Groups attempts into 5 empirical probability bins $[0, 0.2), [0.2, 0.4), \dots, [0.8, 1.0]$ and plots predicted vs empirical success rate.
