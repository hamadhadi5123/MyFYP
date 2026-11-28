# 📊 Learning Analytics and Decreasing Dependence Metrics

## 1. Core Thesis Claim
> *"An AI Co-Pilot that upskills its user instead of deskilling them."*

To scientifically defend this thesis, system evaluation cannot rely exclusively on standard AI benchmark accuracy. We define and track three interdependent capability metrics.

## 2. Core Quantitative Metrics

### 2.1 Independent Success Rate (ISR)
Measures the percentage of unaided analytical tasks solved correctly:
$$ISR = \frac{\text{Independent Successful Tasks}}{\text{Total Independent Tasks}} \times 100$$
Where an independent task is defined as any attempt conducted at Level 3 (Check my work) or Level 4 (Hands-off) without requesting hints.

### 2.2 Assistance Dependency Rate (ADR)
Measures the proportion of problem-solving episodes requiring AI scaffolding:
$$ADR = \frac{\text{Assisted Attempts}}{\text{Total Attempts}} \times 100$$
A downward trajectory of ADR over successive sessions indicates successful transfer of responsibility from machine to human.

### 2.3 Skill Improvement ($\Delta S$)
Measures net capability gain between initial pre-test and terminal post-test assessments:
$$\Delta S = S_{post} - S_{pre}$$

### 2.4 Three-Pillar Headline Evaluation
A system move to Level 4 alone does not prove upskilling if the learner fails tasks when unaided. Up-skilling is validated **only** when all three conditions hold:
1. **Unaided performance improves** ($ISR \uparrow$)
2. **Assistance dependency diminishes** ($ADR \downarrow$)
3. **Accuracy is maintained or improved** ($\Delta S \ge 0$)

## 3. Summary Metric Matrix
| Metric | Formal Notation | Target Direction | Pedagogical Meaning |
|:---|:---:|:---:|:---|
| **Independent Success Rate** | $ISR$ | $\uparrow$ Increase | Human problem-solving autonomy |
| **Assistance Dependency Rate** | $ADR$ | $\downarrow$ Decrease | Reduced reliance on AI intervention |
| **Brier Score** | $BS$ | $\downarrow \to 0$ | High predictive probability calibration |
| **Skill Mastery Gain** | $\Delta S$ | $\uparrow > 0$ | Empirical knowledge acquisition |
| **Overconfidence Rate** | $OCR$ | $\downarrow < 15\%$ | Grounded self-awareness |
| **Average Hints per Task** | $\bar{H}$ | $\downarrow$ Fading | Diminishing intervention intensity |
