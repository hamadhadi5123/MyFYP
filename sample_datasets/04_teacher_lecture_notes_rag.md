# CS-401 Lab 4 Policy — Outlier Filtering & Verification Rule

## Core Requirement for HospitalBill and Numeric Outliers
In CS-401 (Data Science Lab 4), whenever students analyze skewed financial or healthcare columns such as `HospitalBill` or `OrderAmount`:
1. Always compute `Q1 = df[col].quantile(0.25)`, `Q3 = df[col].quantile(0.75)`, and `IQR = Q3 - Q1` before applying Tukey fences `[Q1 - 1.5*IQR, Q3 + 1.5*IQR]`.
2. Verify row counts before and after filtering (`before_n`, `after_n`) so valid records are never accidentally deleted.
3. Always reassign the filtered DataFrame (`df = df[...]`) instead of leaving an unstored boolean slice.
