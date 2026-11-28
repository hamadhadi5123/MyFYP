# 🧠 DataMind Learner Model Methodology (Approach A)

## 1. Theoretical Foundation
The DataMind Learner Model operationalizes **Scaffolding Theory** as formulated by **Wood, Bruner, and Ross (1976)**. The theoretical model posits three critical components:
1. **Contingency:** Scaffolding support must strictly correspond to the learner's empirical competence within their Zone of Proximal Development (ZPD; Vygotsky, 1978).
2. **Fading:** Scaffolding interventions must diminish systematically as independent competence is demonstrated.
3. **Transfer of Responsibility:** The ultimate goal is unaided, autonomous analytical execution.

## 2. Mathematical Formalism: Beta-Binomial Conjugate Model
Traditional educational data mining often employs standard Bayesian Knowledge Tracing (BKT) with four latent parameters ($p_{init}, p_{transit}, p_{slip}, p_{guess}$). However, BKT requires expectation-maximization or Markov Chain Monte Carlo (MCMC) parameter estimation that can yield non-deterministic or uninterpretable parameters over small data analysis samples.

To ensure **deterministic updates, computational transparency, and statistical explainability**, DataMind implements a conjugate **Beta-Binomial Bayesian Model**.

### 2.1 Prior Distribution
For each student $u$ and analytical skill $s \in \{S_1, \dots, S_6\}$, the prior probability density of mastery $\theta_{u,s}$ follows a Beta distribution:
$$\theta_{u,s} \sim \text{Beta}(\alpha_0, \beta_0)$$
With uninformative regularized prior parameters:
$$\alpha_0 = 2.0, \quad \beta_0 = 2.0$$
Yielding a baseline point estimate:
$$P(\text{Success}) = \mathbb{E}[\theta] = \frac{\alpha}{\alpha + \beta} = \frac{2}{2 + 2} = 0.50$$

### 2.2 Conjugate Posterior Updates
Upon verification of a student's independent attempt $y \in \{0, 1\}$ on a task in skill $s$:
- If $y = 1$ (Verified Success):
  $$\alpha_{new} = \alpha + 1$$
  $$\beta_{new} = \beta$$
- If $y = 0$ (Verified Failure / Incomplete):
  $$\alpha_{new} = \alpha$$
  $$\beta_{new} = \beta + 1$$

The updated posterior expectation is:
$$P(\text{Success}) = \frac{\alpha_{new}}{\alpha_{new} + \beta_{new}}$$

### 2.3 Evidence Gating
Under Wood, Bruner & Ross (1976), assisting a student to solve a task does not demonstrate that the student has acquired the capability to solve it unaided. Therefore:
- **Independent Attempts** (Level 3/4 or Level 2 without requesting hints) update $\alpha$ or $\beta$.
- **Solution-Assisted Attempts** (Level 0/1 or hint consumption) do **not** artificially inflate $\alpha$. They preserve mastery state without false promotion.

## 3. The Six Analytical Skills (S1–S6)
| ID | Skill Domain | Description | What System Measures |
|:---|:---|:---|:---|
| **S1** | Dataset Inspection | Schema, shapes, column types | Understanding structural dimensions |
| **S2** | Missing Value Analysis | Null detection & imputation strategy | Appropriate data cleaning without distorting distribution |
| **S3** | Duplicate Detection | Row deduplication & variance impact | Awareness of pseudoreplication |
| **S4** | Descriptive Statistics | Mean, median, mode, IQR, skewness | Central tendency vs dispersion |
| **S5** | Data Visualization | Plotly chart selection by data type | Mapping continuous/discrete variables to visual representations |
| **S6** | Correlation Interpretation | Pearson matrix & non-causation | Distinguishing linear association from causal mechanisms |

## 4. Difficulty-Aware Evidence Calibration
Tasks are categorized into three calibrated tiers:
- **Tier 1 (Easy):** Direct inspection, single-column checks.
- **Tier 2 (Medium):** Strategy selection, skewness interpretation, multi-column plots.
- **Tier 3 (Hard):** Confounding variables, non-linear patterns, causality critique.

To avoid ad-hoc distortion of the Beta-Binomial conjugate update, difficulty performance is tracked in parallel without applying arbitrary multipliers to $\alpha$ and $\beta$.
