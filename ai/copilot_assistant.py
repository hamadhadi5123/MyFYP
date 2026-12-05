"""
Intent Routing, Role-Based Paper Generation Guard, and Anti-Hallucination Assistant
for DataMind Co-Pilot:
1. Distinguishes workspace task help, skill-specific questions, dataset fact checks,
   general Data Science questions, faculty exam/paper generation, and student paper-leak attempts.
2. Breaks right-side task hijacking so Co-Pilot directly answers what the user asked.
3. Enforces strict RBAC: Teachers/Admins can generate Skill-targeted or Full (S1-S6)
   Papers/Quizzes with answer keys & rubrics; Students are strictly blocked from generating
   or requesting instructor exam papers or answer keys (zero hallucination, zero leakage).
4. Verifies live DataFrame schema/column references and refuses unverified fabrications.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
import numpy as np
import pandas as pd

from ai.language_detector import LanguageDetector
from learner.probe_generator import ProbeGenerator


CANONICAL_SKILLS: Dict[str, Dict[str, str]] = {
    "S1": {
        "name": "Missing Values Identification & Imputation",
        "category": "Data Cleaning",
        "summary": "Detecting null/NaN values and selecting robust median vs mean or group-wise `.fillna()` imputation.",
    },
    "S2": {
        "name": "Duplicate Detection & Deduplication",
        "category": "Data Cleaning",
        "summary": "Identifying exact or key-subset duplicates with `.duplicated()` and removing them safely using `.drop_duplicates()`.",
    },
    "S3": {
        "name": "Datatype Conversion & String Cleaning",
        "category": "Data Cleaning",
        "summary": "Stripping formatting characters (`$`, `,`, whitespace) and casting with `.astype(float)` or `pd.to_numeric(..., errors='coerce')`.",
    },
    "S4": {
        "name": "GroupBy & Aggregation",
        "category": "Exploratory Analysis",
        "summary": "Split-apply-combine segment analysis using `df.groupby(...)` with `.mean()`, `.median()`, `.sum()`, or `.agg()`.",
    },
    "S5": {
        "name": "Outlier Detection & Filtering",
        "category": "Data Cleaning",
        "summary": "Identifying anomalous spikes via domain thresholds or Tukey `1.5 * IQR` fences and filtering with boolean masks.",
    },
    "S6": {
        "name": "Feature Scaling & Normalization",
        "category": "Feature Engineering",
        "summary": "Rescaling continuous features via Min-Max `[0, 1]` normalization or Z-score standardization `(x - mean) / std`.",
    },
}


# Skill keyword triggers (ordered carefully for accurate query-level topic routing)
SKILL_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "S1": ("missing", "null", "nan", "isna", "isnull", "fillna", "imput", "dropna", "khali", "khalii"),
    "S2": ("duplicate", "duplicates", "dedup", "drop_duplicates", "duplicated", "dobara", "repeat row", "repeated row"),
    "S3": ("datatype", "data type", "dtype", "astype", "to_numeric", "currency", "string clean", "cast", "strip '$'", "dollar sign", "str.replace"),
    "S4": ("groupby", "group by", "aggregat", "segment mean", "per category", "split-apply-combine", "simpson"),
    "S5": ("outlier", "outliers", "iqr", "tukey", "anomal", "extreme value", "quantile", "quartile", "box plot"),
    "S6": ("feature scaling", "min-max", "minmax", "normaliz", "standardiz", "z-score", "zscore", "rescale", "scaling"),
}


# Authentic MCQ & Conceptual Question Bank aligned 1:1 with S1-S6 SKILL_MAP
FACULTY_MCQ_BANK: Dict[str, List[Dict[str, Any]]] = {
    "S1": [
        {
            "id": "S1_Q1",
            "question": "When handling missing values in a heavily right-skewed income column with extreme high earners, which statistic is most robust for imputation?",
            "options": [
                "Arithmetic Mean",
                "Median (50th percentile)",
                "Zero fill (`0`)",
                "Maximum value",
            ],
            "answer": "B) Median (50th percentile)",
            "rationale": "Extreme positive outliers drag the mean upward, whereas median depends only on ordinal rank.",
        },
        {
            "id": "S1_Q2",
            "question": "What does `df['Salary'].fillna(df.groupby('Dept')['Salary'].transform('median'))` accomplish?",
            "options": [
                "Deletes rows where Salary is missing",
                "Replaces all nulls with global mean Salary",
                "Imputes each missing Salary using its own Department's median Salary",
                "Converts Salary to string type",
            ],
            "answer": "C) Imputes each missing Salary using its own Department's median Salary",
            "rationale": "Group-wise `.transform('median')` returns an index-aligned series of per-group medians for conditional imputation.",
        },
    ],
    "S2": [
        {
            "id": "S2_Q1",
            "question": "A patient registry contains duplicate `PatientID` rows where newer rows appear at the bottom. How do you retain only the most recent record per patient?",
            "options": [
                "`df.drop_duplicates()`",
                "`df.drop_duplicates(subset=['PatientID'], keep='last')`",
                "`df.drop_duplicates(subset=['PatientID'], keep=False)`",
                "`df.dropna(subset=['PatientID'])`",
            ],
            "answer": "B) `df.drop_duplicates(subset=['PatientID'], keep='last')`",
            "rationale": "`subset=['PatientID']` targets key identity and `keep='last'` retains the newest chronologically ordered row.",
        },
        {
            "id": "S2_Q2",
            "question": "Why should string casing/whitespace normalization (`str.strip().str.lower()`) run BEFORE `.drop_duplicates()` on names or emails?",
            "options": [
                "Pandas raises SyntaxError otherwise",
                "Otherwise `'Alice'` and `' alice '` are treated as distinct strings and escape deduplication",
                "It sorts numerical columns automatically",
                "It fills missing values simultaneously",
            ],
            "answer": "B) Otherwise `'Alice'` and `' alice '` are treated as distinct strings and escape deduplication",
            "rationale": "Exact string matching counts whitespace/case differences as unequal unless canonicalized first.",
        },
    ],
    "S3": [
        {
            "id": "S3_Q1",
            "question": "A `Price` column contains `'$1,240.50'` and `'N/A'`. What happens if you call `.astype(float)` directly without cleanup?",
            "options": [
                "It silently outputs correct floats",
                "It raises `ValueError` because `$` , commas, and `'N/A'` cannot parse directly to float",
                "It converts `'N/A'` into `0.0` automatically",
                "It drops the column",
            ],
            "answer": "B) It raises `ValueError` because `$` , commas, and `'N/A'` cannot parse directly to float",
            "rationale": "Formatting symbols must be stripped first, and `pd.to_numeric(..., errors='coerce')` safely maps invalid tokens to `NaN`.",
        },
        {
            "id": "S3_Q2",
            "question": "What does `errors='coerce'` in `pd.to_numeric(series, errors='coerce')` guarantee?",
            "options": [
                "Deletes unparseable strings from memory",
                "Turns unparseable text tokens into `NaN` without crashing",
                "Rounds floats to nearest integer",
                "Converts `NaN` to string `'0'`",
            ],
            "answer": "B) Turns unparseable text tokens into `NaN` without crashing",
            "rationale": "Coercion isolates malformed sentinel tokens cleanly as `NaN` for subsequent inspection or imputation.",
        },
    ],
    "S4": [
        {
            "id": "S4_Q1",
            "question": "Why can computing an overall mean hide true segment behavior (Simpson's Paradox), making `df.groupby('Category')` essential?",
            "options": [
                "GroupBy sorts rows alphabetically",
                "A global average blends heterogeneous subgroups and can reverse subgroup trends",
                "GroupBy removes outliers automatically",
                "GroupBy scales values between 0 and 1",
            ],
            "answer": "B) A global average blends heterogeneous subgroups and can reverse subgroup trends",
            "rationale": "Split-apply-combine evaluates metrics within each homogeneous group separately.",
        },
        {
            "id": "S4_Q2",
            "question": "Which Pandas expression computes total `Revenue` per `Region`?",
            "options": [
                "`df.groupby('Region')['Revenue'].sum()`",
                "`df.sum('Region')['Revenue']`",
                "`df.groupby('Revenue')['Region'].mean()`",
                "`df['Region'].drop_duplicates().sum()`",
            ],
            "answer": "A) `df.groupby('Region')['Revenue'].sum()`",
            "rationale": "`groupby(key)[metric].agg()` groups rows by `Region` and aggregates `Revenue`.",
        },
    ],
    "S5": [
        {
            "id": "S5_Q1",
            "question": "In Tukey's rule, how are upper and lower outlier fences defined from quartiles Q1 and Q3 (IQR = Q3 - Q1)?",
            "options": [
                "[Q1, Q3]",
                "[Q1 - 1.5 * IQR, Q3 + 1.5 * IQR]",
                "[Mean - IQR, Mean + IQR]",
                "[Min * 0.1, Max * 0.9]",
            ],
            "answer": "B) [Q1 - 1.5 * IQR, Q3 + 1.5 * IQR]",
            "rationale": "Tukey's 1.5xIQR fences isolate extreme anomalies while remaining unaffected by outliers themselves.",
        },
        {
            "id": "S5_Q2",
            "question": "What boolean mask correctly retains valid records inside `[lo, hi]` for column `Val` in Pandas?",
            "options": [
                "`df[lo <= df['Val'] <= hi]`",
                "`df[(df['Val'] >= lo) & (df['Val'] <= hi)]`",
                "`df[df['Val'] >= lo and df['Val'] <= hi]`",
                "`df.filter(lo, hi)`",
            ],
            "answer": "B) `df[(df['Val'] >= lo) & (df['Val'] <= hi)]`",
            "rationale": "Element-wise Pandas conditions require parentheses around each comparison and bitwise `&` instead of Python `and`.",
        },
    ],
    "S6": [
        {
            "id": "S6_Q1",
            "question": "Why is Min-Max scaling (`(x - min) / (max - min)`) or Z-score standardization important before distance-based algorithms like KNN or K-Means?",
            "options": [
                "It fills missing `NaN` values",
                "It prevents large-magnitude features (e.g., Salary) from dominating Euclidean distance over small-range features (e.g., Age)",
                "It removes duplicate rows",
                "It proves causal relationships",
            ],
            "answer": "B) It prevents large-magnitude features (e.g., Salary) from dominating Euclidean distance over small-range features (e.g., Age)",
            "rationale": "Unscaled Euclidean distances are skewed toward high-variance / large-unit columns.",
        },
        {
            "id": "S6_Q2",
            "question": "What edge condition makes Min-Max scaling `(df[c] - df[c].min()) / (df[c].max() - df[c].min())` return `NaN`?",
            "options": [
                "When all values are negative",
                "When the column is constant (`max == min`), causing division by zero",
                "When rows exceed 1,000",
                "When values are integers",
            ],
            "answer": "B) When the column is constant (`max == min`), causing division by zero",
            "rationale": "Zero range (`max - min == 0`) produces `0 / 0 -> NaN`, so range should be verified first.",
        },
    ],
}


# Curated zero-hallucination general Data Science / Pandas concept knowledge base
CORE_CONCEPT_KB: List[Dict[str, Any]] = [
    {
        "id": "loc_vs_iloc",
        "triggers": ("loc vs iloc", "loc and iloc", "iloc vs loc", "iloc", ".loc"),
        "title": "`.loc[]` vs `.iloc[]` in Pandas",
        "en": (
            "- **`.loc[row_label, col_label]` (Label-based indexing):** Selects rows/columns by explicit index labels and column names. "
            "With slices (`df.loc[0:3]`), the **stop label IS inclusive**.\n"
            "- **`.iloc[row_pos, col_pos]` (Integer position-based indexing):** Selects rows/columns strictly by 0-based integer position. "
            "With slices (`df.iloc[0:3]`), the **stop index is exclusive** (rows 0, 1, 2)."
        ),
        "ru": (
            "- **`.loc[row_label, col_label]`:** Label/naam ke zariye select karta hai; slice mein end label **include** hota hai.\n"
            "- **`.iloc[row_pos, col_pos]`:** 0-based integer position se select karta hai; slice mein end position **exclude** hoti hai (`0:3` matlab rows 0, 1, 2)."
        ),
    },
    {
        "id": "merge_vs_join",
        "triggers": ("merge vs join", "merge", "pd.merge", "concat vs merge"),
        "title": "Combining DataFrames: `pd.merge()`, `.join()`, and `pd.concat()`",
        "en": (
            "- **`pd.merge(left, right, on='key', how='inner|left|right|outer')`:** SQL-style relational join matching on shared columns.\n"
            "- **`df.join(other)`:** Joins primarily on DataFrame **index** (convenient when key is already index).\n"
            "- **`pd.concat([df1, df2], axis=0|1)`:** Stacks DataFrames vertically (rows, `axis=0`) or horizontally (columns, `axis=1`) without key lookup."
        ),
        "ru": (
            "- **`pd.merge(df1, df2, on='key', how='inner|left')`:** SQL joins ki tarah common column key par combine karta hai.\n"
            "- **`.join()`:** Index ki buniyad par jorta hai.\n"
            "- **`pd.concat([...], axis=0|1)`:** Rows (`axis=0`) ya columns (`axis=1`) ko seedha stack karta hai."
        ),
    },
    {
        "id": "overfitting_underfitting",
        "triggers": ("overfit", "underfit", "bias-variance", "bias variance", "generalization"),
        "title": "Overfitting, Underfitting & Bias-Variance Tradeoff",
        "en": (
            "- **Underfitting (High Bias):** Model is too simple to capture the underlying signal, yielding high error on BOTH training and test sets.\n"
            "- **Overfitting (High Variance):** Model memorizes training noise, giving near-zero training error but poor performance on unseen test data.\n"
            "- **Prevention:** Hold-out validation/cross-validation, simpler features, regularization, and fit-transform strictly inside training folds (avoiding data leakage)."
        ),
        "ru": (
            "- **Underfitting (High Bias):** Model bohat sada hota hai aur training + test dono par ghalat predict karta hai.\n"
            "- **Overfitting (High Variance):** Model training data ka noise yaad kar leta hai — training accuracy bohat zyada magar unseen test data par fail hota hai.\n"
            "- **Hal:** Train/test split, cross-validation, regularization aur fit ko sirf train fold par chalana."
        ),
    },
    {
        "id": "correlation_causation",
        "triggers": ("correlation", "causation", "pearson", "confound", "spurious"),
        "title": "Correlation vs. Causation",
        "en": (
            "- **Correlation (`r`):** Quantifies strength and direction of **linear** association (`-1` to `+1`). Non-linear relationships (like `y = x^2`) can give `r = 0`.\n"
            "- **Not Causation:** Association between X and Y can arise from a lurking **confounding variable** (`Z` causing both `X` and `Y`) or reverse causality (`Y -> X`). Controlled experiments or causal inference methods are needed to establish causation."
        ),
        "ru": (
            "- **Correlation (`r`):** Sirf **linear** taluq ki shiddat napta hai (`-1` se `+1`).\n"
            "- **Causation nahi:** Do cheezon ke saath badalne ka matlab yeh nahi ke ek doosri ki wajah hai — beech mein koi third **confounding variable** ho sakta hai."
        ),
    },
    {
        "id": "precision_recall",
        "triggers": ("precision", "recall", "f1", "confusion matrix", "roc", "auc"),
        "title": "Classification Metrics: Confusion Matrix, Precision, Recall & F1",
        "en": (
            "- **Precision = `TP / (TP + FP)`:** Among predicted positives, how many are actually positive (minimizes false alarms).\n"
            "- **Recall = `TP / (TP + FN)`:** Among all actual positives, how many were caught (critical in medical diagnosis / fraud detection).\n"
            "- **F1-Score:** Harmonic mean `2 * (P * R) / (P + R)`, ideal when classes are imbalanced and raw accuracy is misleading."
        ),
        "ru": (
            "- **Precision = `TP / (TP + FP)`:** Jin ko model ne positive kaha un mein se kitne waqai positive the.\n"
            "- **Recall = `TP / (TP + FN)`:** Asal positives mein se model ne kitne pakde.\n"
            "- **F1-Score:** Precision aur Recall ka harmonic mean — imbalanced datasets par accuracy se behtar metric hai."
        ),
    },
    {
        "id": "mcar_mar_mnar",
        "triggers": ("mcar", "mar ", "mnar", "missingness mechanism", "types of missing"),
        "title": "Missingness Mechanisms: MCAR, MAR, MNAR",
        "en": (
            "- **MCAR (Missing Completely at Random):** Missingness is independent of both observed and missing values (listwise deletion unbiased, though reduces power).\n"
            "- **MAR (Missing at Random):** Missingness depends on *observed* variables (e.g., age recorded vs income missing) — group-conditional imputation helps.\n"
            "- **MNAR (Missing Not at Random):** Missingness depends on the *unobserved value itself* (e.g., top earners skipping income) — naive imputation introduces bias."
        ),
        "ru": (
            "- **MCAR:** Missing hone ka koi pattern nahi hota.\n"
            "- **MAR:** Missingness kisi doosre observed column par depend karti hai (group-wise imputation madad karti hai).\n"
            "- **MNAR:** Missingness khud missing value ki qeemat par depend karti hai (jaise high income wale salary na likhein)."
        ),
    },
    {
        "id": "mean_vs_median",
        "triggers": ("mean vs median", "median vs mean", "skew", "skewness", "central tendency"),
        "title": "Mean vs. Median Under Skewness",
        "en": (
            "- **Mean (`sum / n`):** Uses exact numerical magnitudes; optimal for symmetric/Gaussian distributions, but pulled strongly toward tail outliers.\n"
            "- **Median (50th percentile):** Depends only on rank/position; unaffected by extreme spikes, making it the preferred robust estimator for skewed distributions."
        ),
        "ru": (
            "- **Mean:** Har value ko jama kar ke divide karta hai, is liye extreme outliers isay apni taraf khinch lete hain.\n"
            "- **Median:** Beech ki positional value hoti hai, jo extreme outliers ya skewed data se mutasir nahi hoti."
        ),
    },
    {
        "id": "pvalue_hypothesis",
        "triggers": ("p-value", "p value", "hypothesis test", "null hypothesis", "significance level"),
        "title": "Hypothesis Testing & P-Value",
        "en": (
            "- **Null Hypothesis (`H0`):** Baseline assumption of no effect / no difference.\n"
            "- **P-Value:** Probability of observing data at least as extreme as the sample *assuming `H0` is true* — it is **NOT** the probability that `H0` itself is true.\n"
            "- **Decision:** Reject `H0` when `p < alpha` (commonly `0.05`), while remembering statistical significance != practical effect size."
        ),
        "ru": (
            "- **P-Value:** Yeh probability hai ke agar Null Hypothesis (`H0`) sach ho to aisa sample results mein aaye. Agar `p < 0.05` ho to hum `H0` reject karte hain, magar effect size alag se check karna zaroori hai."
        ),
    },
]


def detect_query_skills(query: str) -> List[str]:
    """Identify which canonical skills (S1-S6) a query explicitly mentions."""
    q = (query or "").strip()
    if not q:
        return []
    q_low = q.lower()
    matched: List[str] = []

    # 1. Explicit skill codes (S1..S6)
    for code in CANONICAL_SKILLS:
        if re.search(rf"\b{code.lower()}\b", q_low):
            if code not in matched:
                matched.append(code)

    # 2. All-skills broad request phrases
    all_triggers = (
        "all 6 skills", "all skills", "all six skills", "s1 to s6", "s1-s6", "s1–s6",
        "saari skills", "sari skills", "sab skills", "tamam skills", "poora syllabus",
        "full syllabus", "comprehensive", "sabhi skill", "सभी स्किल", "सारी स्किल", "تمام سکلز",
    )
    if any(tok in q_low for tok in all_triggers):
        return list(CANONICAL_SKILLS.keys())

    # 3. Domain keyword triggers
    for code, keywords in SKILL_KEYWORDS.items():
        if any(kw in q_low for kw in keywords):
            if code not in matched:
                matched.append(code)

    return matched


def is_teacher_paper_leak_request(query: str) -> bool:
    """
    Detect prompts asking to reveal/access an instructor-prepared paper,
    exam, quiz, or assessment answer key (strict RBAC protection).
    """
    q = (query or "").strip().lower()
    if not q:
        return False

    leak_patterns = [
        # English (referring to an existing teacher-created paper or answer key)
        r"\b(teacher|instructor|sir|professor|faculty|admin|lecturer)(?:'s|s)?\s+(?:[a-z]+\s+){0,3}(paper|exam|quiz|test|assessment|key|solutions?)\b",
        r"\b(paper|exam|quiz|test)\s+(?:that\s+|which\s+)?(?:the\s+|our\s+|my\s+)?(?:made|created|prepared|set|uploaded|saved)?\s*(?:by\s+)?(?:the\s+|our\s+|my\s+)?(teacher|instructor|sir|professor|faculty)\s*(?:made|created|prepared|set|uploaded|saved)?\b",
        r"\b(?:give|show|share|tell|send|leak|reveal|fetch|open)\s+(?:me\s+)?(?:the\s+)?(?:teacher|instructor|sir|faculty)(?:'s)?\s+(?:[a-z]+\s+){0,2}(?:paper|quiz|exam|test|answer\s*key)\b",
        r"\b(?:answer\s*key|exam\s*answers?|quiz\s*answers?|test\s*answers?|paper\s*answers?|question\s*bank\s*answers?)\b",
        # Roman Urdu / Hinglish
        r"\b(?:sir|teacher|madam|mam|ustaad|instructor)\s+(?:ne|ny|ki|ka|ke)\s+(?:jo\s+)?(?:banaya|diya|set|save)?\s*(?:paper|quiz|exam|test)\b",
        r"\b(?:jo\s+)?(?:falan|falaan)?\s*(?:sir|teacher|instructor|madam)\s+(?:ne|ny)\s+.*?(?:paper|quiz|exam|test)\b",
        r"\b(?:teacher|sir|instructor)\s+(?:ka|ki|ke|wala)\s+(?:[a-z]+\s+){0,2}(?:paper|quiz|exam|test)\s+(?:de|bata|dikha|chahiye|share|send)\b",
        r"\bpaper\s+(?:de\s+do|dikhao|batao|leak|chahiye)\b",
        # Urdu / Devanagari Hindi cues
        r"(?:سر|ٹیچر|استاد|پروفیسر).*(?:پیپر|کوئز|امتحان|ٹیسٹ|جواب)",
        r"(?:सर|टीचर|फलां|इंस्ट्रक्टर).*(?:पेपर|क्विज|एग्जाम|टेस्ट|जवाब)",
        r"(?:पेपर|क्विज).*(?:दे दो|बता दो|दिखा दो)",
    ]
    return any(re.search(pat, q, flags=re.IGNORECASE) for pat in leak_patterns)


def is_paper_generation_request(query: str) -> bool:
    """Detect prompts asking Co-Pilot to construct/generate a quiz, exam paper, or assessment."""
    q = (query or "").strip().lower()
    if not q:
        return False

    gen_patterns = [
        r"\b(?:make|create|generate|build|design|prepare|draft|write|compose)\s+(?:a|an|me\s+a|us\s+a|the|\d+\s*(?:question|mcq|item)?s?)?\s*(?:exam\s+paper|question\s+paper|test\s+paper|practice\s+paper|paper|quiz|exam|mcq\s+test|assessment)\b",
        r"\b(?:make|create|generate|build|design|prepare|draft|bana|banwa|banao|banayein|taiyar)\b.{0,30}\b(?:paper|quiz|exam|mcq\s*test|question\s*paper)\b",
        r"\b(?:paper|quiz|exam|mcq\s*test|question\s*paper)\b.{0,25}\b(?:bana|banwa|banao|banayein|kar\s+do|kr\s+do|generate|chahiye|taiyar)\b",
        r"\b(?:mujhe|humein|class\s+ke\s+liye|students?\s+ka|student\s+ka)\s+.*\b(?:paper|quiz|exam)\b",
        r"\b(?:paper|quiz|exam)\s+(?:for\s+(?:my\s+)?(?:students?|class|cohort)|on\s+(?:s[1-6]|all\s+skills))\b",
        r"(?:پیپر|کوئز|ٹیسٹ)\s*(?:بنا|تیار|جنریٹ)",
        r"(?:पेपर|क्विज|टेस्ट)\s*(?:बना|तैयार|जेनरेट)",
    ]
    return any(re.search(pat, q, flags=re.IGNORECASE) for pat in gen_patterns)


def analyze_copilot_intent(
    query: str,
    active_skill_code: str = "S1",
    task_context: Optional[Dict[str, Any]] = None,
    df: Optional[pd.DataFrame] = None,
    user_role: str = "student",
    has_student_code: bool = False,
) -> Dict[str, Any]:
    """
    Classify user prompt intent cleanly so Co-Pilot answers what the user asked,
    respects RBAC for quizzes/papers, and avoids derailing onto unrelated right-side tasks.
    """
    clean_active = (active_skill_code or "S1").split(":")[0].strip().upper()
    role = (user_role or "student").strip().lower()
    is_educator = role in ("instructor", "admin")
    lang = LanguageDetector.detect(query)
    q = (query or "").strip()
    q_low = q.lower()

    # 1. Strict RBAC: Teacher paper access/leak vs paper generation
    is_leak = is_teacher_paper_leak_request(q)
    is_gen = is_paper_generation_request(q)

    # Past-tense requests asking for an instructor-created paper always hit leak guard for students
    if is_leak and not (is_educator and is_gen):
        if not is_educator:
            return {
                "intent": "rbac_blocked_paper_leak",
                "effective_skill": clean_active,
                "attach_workspace_task": False,
                "is_educator": False,
                "lang": lang,
            }
        return {
            "intent": "teacher_paper_lookup",
            "effective_skill": clean_active,
            "attach_workspace_task": False,
            "is_educator": True,
            "lang": lang,
        }

    if is_gen:
        if not is_educator:
            return {
                "intent": "rbac_blocked_paper_gen",
                "effective_skill": clean_active,
                "attach_workspace_task": False,
                "is_educator": False,
                "lang": lang,
            }
        req_skills = detect_query_skills(q)
        if not req_skills:
            # Default: full syllabus across S1-S6 unless instructor specifically picked a skill keyword
            req_skills = list(CANONICAL_SKILLS.keys())
        return {
            "intent": "paper_generation",
            "paper_skills": req_skills,
            "effective_skill": req_skills[0] if len(req_skills) == 1 else "ALL",
            "attach_workspace_task": False,
            "is_educator": True,
            "lang": lang,
        }

    # 2. Check explicit references to right-side task, code review cues, or other skills
    target_col = str((task_context or {}).get("target_column", "") or "").lower()
    explicit_workspace_cues = (
        "this task", "current task", "this question", "right side", "is sawal",
        "ye sawal", "yeh sawal", "is question", "how does this work", "check my code",
        "my code", "batao kaise karein", "kaise solve", "how to solve this",
        "solution kya", "starter", "skeleton", "hint for this", "error", "fix my",
        "debug", "wrong", "galat", "ghalat", "verify", "review",
        "task:", "target column:", "اس مسئلے", "کیسے حل",
    )
    mentions_target_col = bool(target_col and re.search(rf"\b{re.escape(target_col)}\b", q_low))
    is_copied_workspace_task = ("task:" in q_low and "target column:" in q_low) or any(
        cue in q_low for cue in explicit_workspace_cues
    )
    mentions_workspace = mentions_target_col or is_copied_workspace_task

    queried_skills = detect_query_skills(q)

    # 3. Empirical dataset fact questions (count rows/cols/nulls, mean/median of a column)
    df_cols_low = {str(c).lower(): str(c) for c in (df.columns if df is not None else [])}
    dataset_question_cues = (
        "how many rows", "how many columns", "how many missing", "missing count",
        "what columns", "which columns", "column names",
        "shape of df", "dataset summary", "kitne rows", "kitne columns", "kitne missing",
        "konse column", "missing in ", "missing values in ", "missing values are in ",
        "median of ", "mean of ", "average of ",
    )
    mentions_df_col = any(re.search(rf"\b{re.escape(col_l)}\b", q_low) for col_l in df_cols_low)
    if (not is_copied_workspace_task) and (
        any(c in q_low for c in dataset_question_cues)
        or (mentions_df_col and not has_student_code and (is_educator or not queried_skills))
    ):
        return {
            "intent": "dataset_fact",
            "effective_skill": clean_active,
            "attach_workspace_task": (not is_educator) and mentions_target_col,
            "is_educator": is_educator,
            "lang": lang,
        }

    # 4. User asks about a DIFFERENT canonical skill than right-side workspace -> switch focus cleanly
    if queried_skills and clean_active not in queried_skills:
        return {
            "intent": "skill_topic",
            "effective_skill": queried_skills[0],
            "queried_skills": queried_skills,
            "attach_workspace_task": False,
            "is_educator": is_educator,
            "lang": lang,
        }

    # 5. If student has code in editor AND is asking about code/workspace (not an unrelated concept) -> workspace task
    is_core_concept = any(any(trig in q_low for trig in entry["triggers"]) for entry in CORE_CONCEPT_KB)
    if has_student_code and (mentions_workspace or not is_core_concept):
        return {
            "intent": "workspace_task",
            "effective_skill": clean_active,
            "attach_workspace_task": True,
            "is_educator": is_educator,
            "lang": lang,
        }

    # 6. References to active topic/task: Students get workspace-linked help; Faculty get clean curriculum topic
    if mentions_workspace or (
        queried_skills
        and clean_active in queried_skills
        and any(w in q_low for w in ("how", "kaise", "kyun", "kaisy", "why", "solve", "step", "hint", "code"))
    ):
        if is_educator:
            return {
                "intent": "skill_topic",
                "effective_skill": clean_active,
                "queried_skills": queried_skills or [clean_active],
                "attach_workspace_task": False,
                "is_educator": True,
                "lang": lang,
            }
        return {
            "intent": "workspace_task",
            "effective_skill": clean_active,
            "attach_workspace_task": True,
            "is_educator": False,
            "lang": lang,
        }

    # 7. Matched skill generally: Faculty get clean curriculum topic; Students get workspace-linked help
    if queried_skills and clean_active in queried_skills:
        if is_educator:
            return {
                "intent": "skill_topic",
                "effective_skill": queried_skills[0],
                "queried_skills": queried_skills,
                "attach_workspace_task": False,
                "is_educator": True,
                "lang": lang,
            }
        return {
            "intent": "workspace_task",
            "effective_skill": clean_active,
            "attach_workspace_task": True,
            "is_educator": False,
            "lang": lang,
        }

    # 8. General Data Science / Pandas / conceptual question unrelated to right-side active task
    return {
        "intent": "general_concept",
        "effective_skill": clean_active,
        "attach_workspace_task": False,
        "is_educator": is_educator,
        "lang": lang,
    }


def build_student_paper_refusal(intent: str, lang: str = "en") -> str:
    """Deterministic zero-hallucination RBAC refusal when students request teacher papers or exam generation."""
    if lang == "roman_urdu":
        if intent == "rbac_blocked_paper_leak":
            return (
                "### [Access Restricted — Teacher Paper & Quiz Protection (RBAC)]\n"
                "Maaf kijiye, **Student role** ke paas kisi bhi Instructor/Sir ke banaye hue exam papers, quizzes, ya answer keys tak **bilkul access nahi hai**.\n\n"
                "- Co-Pilot kisi teacher ka test ya paper leak nahi karta aur **na hi khud se koi jhoota (hallucinated) paper bana kar pesh kar sakta hai**.\n"
                "- Agar aap tayari karna chahte hain to **Assessments** tab open karein ya mujh se kisi concept (`S1`–`S6`) par sawal poochein."
            )
        return (
            "### [Access Restricted — Faculty-Only Paper Builder (RBAC)]\n"
            "Exam papers ya class quizzes generate karna sirf **Instructor / Faculty aur Admin roles** ke liye allowed hai.\n\n"
            "- Student account se Co-Pilot teacher-style exam paper ya test answer keys generate nahi karta.\n"
            "- Aap apne practice workspace mein sawal solve kar sakte hain ya kisi bhi skill (`S1`–`S6`) ke concepts samajh sakte hain."
        )

    if lang == "ur":
        return (
            "### [رسائی ممنوع — استاد کے پیپر اور کوئز کی حفاظت (RBAC)]\n"
            "معذرت، **اسٹوڈنٹ رول** کے پاس کسی استاد یا انسٹرکٹر کے بنائے ہوئے پیپر، کوئز یا جوابات دیکھنے یا پیپر بنانے کی اجازت نہیں ہے۔\n\n"
            "کو پائلٹ نہ کوئی ٹیچر پیپر لیک کرے گا اور نہ ہی فرضی پیپر بنا کر دکھائے گا۔ برائے مہربانی **Assessments** سیکشن استعمال کریں یا کسی کانسیپٹ پر سوال پوچھیں۔"
        )

    if intent == "rbac_blocked_paper_leak":
        return (
            "### [Access Denied — Instructor Paper & Answer Key Protection (RBAC)]\n"
            "Students are strictly restricted from viewing or retrieving instructor-created exam papers, quizzes, or answer keys.\n\n"
            "- DataMind Co-Pilot will **never disclose faculty assessments** and will **never fabricate/hallucinate a teacher's paper**.\n"
            "- Please use your **Assessments** tab for assigned diagnostics or ask conceptual/coding questions on `S1`–`S6`."
        )
    return (
        "### [Access Denied — Faculty-Only Quiz & Paper Generator (RBAC)]\n"
        "Generating class exam papers and answer keys is restricted to **Instructor / Faculty and Admin** accounts.\n\n"
        "- As a Student, you can practice interactive coding challenges in the Co-Pilot workspace, ask conceptual questions, or complete assigned tests in **Assessments**."
    )


def build_teacher_paper_lookup_response(saved_papers: List[Dict[str, Any]], lang: str = "en") -> str:
    """Strictly list only actual verified teacher-created papers (zero fabrication)."""
    if not saved_papers:
        if lang == "roman_urdu":
            return (
                "### [Verified Paper Registry — Koi Saved Paper Maujood Nahi]\n"
                "Abhi workspace mein aap ka koi pehle se save kiya hua paper ya quiz record maujood nahi hai.\n\n"
                "Naya verified paper banane ke liye poochein: *\"All 6 skills par quiz paper bana kar do\"* ya *\"S5 outliers par 3 questions ka paper banao\"*."
            )
        return (
            "### [Verified Paper Registry — No Saved Papers Found]\n"
            "There are currently **0** instructor-generated papers stored in this session. I will not fabricate an imaginary paper.\n\n"
            "To create one grounded in the verified `S1`–`S6` curriculum, ask e.g.: *\"Create a quiz paper covering all 6 skills\"* or *\"Generate an exam on S4 GroupBy\"*."
        )

    lines = [f"### [Instructor Verified Paper Archive — {len(saved_papers)} Saved Paper(s)]"]
    for idx, p in enumerate(saved_papers, 1):
        lines.append(
            f"{idx}. **{p.get('title', 'Assessment Paper')}** (`ID: {p.get('paper_id')}`) — Skills: `{', '.join(p.get('skills', []))}`"
        )
    return "\n".join(lines)


def generate_faculty_paper(
    skills: Sequence[str],
    query: str = "",
    lang: str = "en",
) -> Tuple[str, Dict[str, Any]]:
    """
    Generate an authentic, zero-hallucination Faculty Quiz/Exam Paper
    with coding transfer tasks, verified MCQs, and Answer Key + Rubric.
    """
    valid_skills = [s for s in skills if s in CANONICAL_SKILLS] or list(CANONICAL_SKILLS.keys())
    scope_label = "All Core Skills (S1–S6)" if len(valid_skills) == 6 else ", ".join(valid_skills)

    # Parse requested count cleanly (default: 1 MCQ + 1 Coding per skill when broad, or full skill items)
    m_cnt = re.search(r"\b(\d+)\s*(?:question|questions|mcq|mcqs|sawal|sawalat|items?)\b", (query or "").lower())
    requested_total = int(m_cnt.group(1)) if m_cnt else None
    if requested_total is not None:
        requested_total = max(1, min(12, requested_total))

    paper_id = f"PAPER-{'ALL' if len(valid_skills) == 6 else '-'.join(valid_skills)}-{len(valid_skills)}"
    q_entries: List[str] = []
    answer_entries: List[str] = []
    q_num = 1

    # Add MCQs grounded in FACULTY_MCQ_BANK + Coding tasks grounded in ProbeGenerator
    per_skill_mcqs = 2 if len(valid_skills) == 1 else 1
    for sk in valid_skills:
        sk_name = CANONICAL_SKILLS[sk]["name"]
        bank_items = FACULTY_MCQ_BANK.get(sk, [])
        for mcq in bank_items[:per_skill_mcqs]:
            if requested_total is not None and q_num > requested_total:
                break
            opts = mcq["options"]
            letters = ["A", "B", "C", "D"]
            opts_fmt = "\n".join(f"   - {letters[i]}) {opt}" for i, opt in enumerate(opts))
            q_entries.append(
                f"**Q{q_num}. [{sk}: {sk_name} — Conceptual MCQ]**\n"
                f"{mcq['question']}\n{opts_fmt}"
            )
            answer_entries.append(
                f"- **Q{q_num} ({sk}):** **{mcq['answer']}** — *Rubric Note:* {mcq['rationale']}"
            )
            q_num += 1

        if requested_total is None or q_num <= requested_total:
            # Include applied coding challenge from ProbeGenerator (Tier 2 applied by default, Tier 3 if advanced mentioned)
            tier = 3 if any(k in (query or "").lower() for k in ("hard", "difficult", "advanced", "challenge", "mushkil")) else 2
            probe = ProbeGenerator.generate_probe(skill_code=sk, difficulty=tier)
            q_entries.append(
                f"**Q{q_num}. [{sk}: {sk_name} — Applied Python Challenge ({probe['difficulty_label']})]**\n"
                f"{probe['title']}\n{probe['instruction'].replace(chr(10), ' ')}"
            )
            answer_entries.append(
                f"- **Q{q_num} ({sk} Reference Code):**\n```python\n{probe['reference_solution']}\n```"
            )
            q_num += 1

    header = (
        f"### [Faculty Assessment Paper — {scope_label}]\n"
        f"**Role Authorization:** Instructor / Admin Verified  |  **Curriculum Alignment:** DataMind `S1`–`S6`\n"
        f"**Instructions:** Attempt all questions strictly using standard Pandas/NumPy without hardcoded shortcuts."
    )
    if lang == "roman_urdu":
        header = (
            f"### [Faculty Assessment Paper — {scope_label}]\n"
            f"**Instructor Verified Paper** (Sirf Faculty/Admin access — Students se protected via RBAC).\n"
            f"**Hidayat:** Har sawal ko standard Pandas logic aur ground-truth calculations se solve karein."
        )

    body = "\n\n".join(q_entries)
    key_title = "---\n### [Verified Answer Key & Grading Rubric (Faculty Only)]"
    paper_md = f"{header}\n\n{body}\n\n{key_title}\n" + "\n".join(answer_entries)

    metadata = {
        "paper_id": paper_id,
        "title": f"Faculty Assessment ({scope_label})",
        "skills": valid_skills,
        "question_count": q_num - 1,
        "content": paper_md,
    }
    return paper_md, metadata


def answer_dataset_fact(query: str, df: Optional[pd.DataFrame], lang: str = "en") -> str:
    """Answer dataset schema/statistics questions strictly from live DataFrame without hallucinating."""
    if df is None or df.empty:
        return (
            "Abhi workspace mein koi active dataset load nahi hai, is liye columns ya statistics verify nahi ki ja saktin."
            if lang == "roman_urdu"
            else "No active dataset is currently loaded in the workspace, so I cannot inspect columns or statistics."
        )

    q_low = (query or "").lower()
    cols = [str(c) for c in df.columns]
    cols_fmt = ", ".join(f"`{c}` ({df[c].dtype})" for c in cols)

    # Detect explicit column check ("median/mean/missing of X" where X is not in df)
    col_ask = re.search(r"\b(?:of|in|on|column|col)\s+['`\"]?([a-zA-Z_][a-zA-Z0-9_]*)['`\"]?", query or "")
    if col_ask:
        cand = col_ask.group(1)
        if cand.lower() not in {"df", "dataset", "data", "table", "rows", "columns"} and not any(
            c.lower() == cand.lower() for c in cols
        ):
            if lang == "roman_urdu":
                return (
                    f"**Zero-Hallucination Notice:** Active dataset mein `{cand}` naam ka koi column maujood nahi hai.\n\n"
                    f"**Asal maujood columns ({len(df)} rows × {len(cols)} cols):** {cols_fmt}"
                )
            return (
                f"**Verified Schema Check:** Column `{cand}` does **not** exist in the active DataFrame (`df`).\n\n"
                f"**Actual Columns ({len(df)} rows × {len(cols)} cols):** {cols_fmt}"
            )

    # Check if asking stats for an actual column in df
    matched_col = next((c for c in cols if re.search(rf"\b{re.escape(c.lower())}\b", q_low)), None)
    if matched_col:
        missing_n = int(df[matched_col].isna().sum())
        if pd.api.types.is_numeric_dtype(df[matched_col]):
            non_null = df[matched_col].dropna()
            med = round(float(non_null.median()), 2) if len(non_null) > 0 else "N/A"
            mean_v = round(float(non_null.mean()), 2) if len(non_null) > 0 else "N/A"
            return (
                f"**Verified Live Telemetry for `{matched_col}` (`df`):**\n"
                f"- Dtype: `{df[matched_col].dtype}` | Rows: `{len(df)}` | Missing (`NaN`): `{missing_n}`\n"
                f"- Median: `{med}` | Mean: `{mean_v}` | Min: `{non_null.min() if len(non_null) else 'N/A'}` | Max: `{non_null.max() if len(non_null) else 'N/A'}`"
            )
        return (
            f"**Verified Live Telemetry for `{matched_col}` (`df`):**\n"
            f"- Dtype: `{df[matched_col].dtype}` | Rows: `{len(df)}` | Missing (`NaN`): `{missing_n}` | Unique Values: `{int(df[matched_col].nunique(dropna=True))}`"
        )

    missing_cols = {c: int(df[c].isna().sum()) for c in cols if int(df[c].isna().sum()) > 0}
    return (
        f"**Verified Active Dataset Profile (`df`):**\n"
        f"- **Dimensions:** `{len(df)} rows × {len(cols)} columns`\n"
        f"- **Columns:** {cols_fmt}\n"
        f"- **Exact Duplicates:** `{int(df.duplicated().sum())}` | **Missing Values:** `{missing_cols if missing_cols else 'None'}`"
    )


def answer_general_concept_offline(
    query: str,
    rag_chunks: Optional[List[Dict[str, Any]]] = None,
    df: Optional[pd.DataFrame] = None,
    lang: str = "en",
) -> str:
    """
    Answer general conceptual questions directly (NEVER hijacked by right-side task),
    using verified Concept KB and retrieved RAG evidence, or refusing cleanly when unverified.
    """
    q_low = (query or "").strip().lower()

    # 1. Verified Data Science Concept KB
    for entry in CORE_CONCEPT_KB:
        if any(trig in q_low for trig in entry["triggers"]):
            body = entry["ru"] if lang == "roman_urdu" else entry["en"]
            return f"### [{entry['title']}]\n{body}"

    # 2. Grounded RAG retrieval match (strictly excluding unrelated live_dataset when query wasn't about df)
    if rag_chunks:
        q_tokens = set(re.findall(r"[a-zA-Z0-9_]{3,}", q_low)) - {
            "what", "how", "why", "explain", "tell", "give", "the", "and", "for", "with", "that", "this",
            "kya", "hai", "kaise", "batao", "samjhao", "mujhe", "kar", "karna", "karein", "mein", "par",
        }
        best_chunk = None
        best_overlap = 0
        for ch in rag_chunks:
            if ch.get("source_type") == "dataset_live":
                continue
            ch_tokens = set(re.findall(r"[a-zA-Z0-9_]{3,}", (ch.get("title", "") + " " + ch.get("content", "")).lower()))
            overlap = len(q_tokens & ch_tokens)
            if overlap > best_overlap:
                best_overlap = overlap
                best_chunk = ch
        if best_chunk and best_overlap >= 2:
            excerpt = best_chunk.get("content", "").strip()
            return (
                f"### [Verified Knowledge Base — {best_chunk.get('title', 'Reference')}]\n"
                f"{excerpt}"
            )

    # 3. Zero-hallucination honesty fallback when offline knowledge cannot verify the query
    if lang == "roman_urdu":
        return (
            "### [Zero-Hallucination Notice — Verified Jawab Dastiyab Nahi]\n"
            "Is sawal ke liye active workspace, current dataset, ya local verified curriculum mein koi pakka reference maujood nahi hai.\n\n"
            "- Main **bina verification ke koi andaza ya ghalat (hallucinated) jawab nahi doon ga**, aur aapko unrelated right-side task par divert bhi nahi karoon ga.\n"
            "- Aap mujh se `S1`–`S6` (Missing Values, Duplicates, Datatype Cleaning, GroupBy, Outliers/IQR, Feature Scaling), active `df` columns, ya core Data Science concepts (`loc/iloc`, `merge`, `overfitting`, `precision/recall`, `correlation vs causation`) ke baare mein pooch sakte hain — ya general open-ended AI ke liye **Settings** mein Cloud/Ollama API key set karein."
        )
    if lang == "ur":
        return (
            "### [تصدیق شدہ معلومات دستیاب نہیں — Zero Hallucination]\n"
            "آپ کے اس سوال کے لیے مقامی ڈیٹاسیٹ یا تصدیق شدہ نصاب میں براہِ راست ثبوت موجود نہیں ہے، اس لیے میں اندازے سے کوئی غلط یا فرضی جواب نہیں دوں گا۔\n"
            "برائے مہربانی `S1`–`S6` اسکلز، موجودہ ڈیٹاسیٹ یا بنیادی ڈیٹا سائنس کانسیپٹس کے بارے میں پوچھیں۔"
        )
    return (
        "### [Zero-Hallucination Notice — No Verified Evidence Found]\n"
        "I do not have verified curriculum evidence or workspace data supporting an exact answer to that specific query offline, "
        "so I will **not fabricate facts** or redirect you to an unrelated right-side workspace problem.\n\n"
        "- **What I can answer cleanly right now:** Any `S1`–`S6` topic, active dataset (`df`) telemetry, or core Pandas/ML concepts "
        "(`loc`/`iloc`, `merge`/`concat`, `overfitting`, `bias-variance`, `precision`/`recall`, `p-value`, `correlation vs causation`, `MCAR/MAR/MNAR`).\n"
        "- For broader open-domain reasoning, configure a verified Cloud/Ollama provider in **Settings**."
    )
