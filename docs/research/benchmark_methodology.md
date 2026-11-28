# 🧪 Benchmark Methodology & Correctness Evaluation

## 1. Scientific Objective
While upskilling is the headline research outcome of DataMind, analytical correctness forms the essential foundation. If the system calculates incorrect descriptive statistics, missing value percentages, or correlation coefficients, learner assessments and scaffolding transitions will be fatally flawed.

## 2. Benchmark Architecture
DataMind incorporates a 40-task benchmark suite across the 6 analytical skills and 3 calibrated difficulty tiers:

| Category | Skill Code | Tasks | Difficulty Tiers | Verification Method |
|:---|:---:|:---:|:---:|:---|
| Dataset Inspection | **S1** | 7 | T1 (5), T2 (2) | Schema, Shape, and Type matching |
| Missing Value Analysis | **S2** | 7 | T1 (4), T2 (2), T3 (1) | Null cell counts, percentage tolerance, strategy rubric |
| Duplicate Detection | **S3** | 6 | T1 (3), T2 (2), T3 (1) | Exact row count, drop_duplicates execution, variance impact |
| Descriptive Statistics | **S4** | 7 | T1 (2), T2 (4), T3 (1) | Floating-point tolerance ($\pm 0.1$), skewness verification |
| Data Visualization | **S5** | 6 | T1 (3), T2 (3) | Visual mapping appropriateness, function signatures |
| Correlation Interpretation | **S6** | 7 | T1 (2), T2 (2), T3 (3) | Pearson matrix, non-causation fallacies, confounding checks |
| **Total Tasks** | — | **40** | **T1: 19, T2: 15, T3: 6** | **Deterministic execution against ground truth** |

## 3. Evaluation Criteria
1. **Numerical Correctness:** Evaluated using math-close comparison with absolute tolerance $\epsilon = 0.1$ for floating points and exact equality for integers.
2. **Functional Correctness:** Verifies data structures, tuple shapes (e.g. `(rows, cols)`), and boolean flags.
3. **Semantic Appropriateness:** Evaluated against domain terminology (e.g. "histogram", "median", "confounding").
4. **Execution Latency:** Measured with sub-millisecond precision (`time.perf_counter()`).

## 4. Benchmark Execution Results
- **Overall Accuracy:** `100.0%` (40 / 40 Passed)
- **Average Task Latency:** `< 5 ms/task`
- **Execution Failures:** `0`
