"""
Domain Knowledge Retrieval-Augmented Generation (RAG) for DataMind.
Prevents LLM hallucinations by retrieving verified, authoritative statistical
and data engineering methodology chunks matching the user's query and active skill.
Theoretical Foundation: Grounded Pedagogical Scaffolding.
"""

from typing import List, Dict, Any, Tuple
import re


DOMAIN_KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "id": "RAG-S1-01",
        "skill": "S1",
        "topic": "dataset_schema_and_types",
        "keywords": ["shape", "dtypes", "columns", "info", "head", "tail", "dimensions", "types"],
        "content": "Canonical Rule for Dataset Inspection: Always verify df.shape before running memory-intensive queries. Numerical columns mistakenly typed as 'object' must be cast using pd.to_numeric(errors='coerce'). Inspect head(3) and tail(3) to detect header shifts and footer metadata corruption."
    },
    {
        "id": "RAG-S2-01",
        "skill": "S2",
        "topic": "imputation_decision_rules",
        "keywords": ["missing", "impute", "imputation", "fillna", "null", "nan", "mean vs median", "skewed"],
        "content": "Canonical Imputation Protocol: Compute absolute skewness |skew|. If |skew| < 0.5 (symmetric), impute with Mean to minimize L2 loss. If |skew| >= 0.5 (skewed), impute with Median to minimize L1 loss and protect against extreme outliers. Never impute target variable y in supervised ML."
    },
    {
        "id": "RAG-S2-02",
        "skill": "S2",
        "topic": "missingness_mechanisms",
        "keywords": ["mcar", "mar", "mnar", "missingness", "pattern", "drop"],
        "content": "Missing Data Mechanisms: MCAR (Missing Completely At Random) allows safe listwise deletion if < 5%. MAR (Missing At Random) requires conditional imputation. MNAR (Missing Not At Random) requires explicit binary missingness indicator column df['col_isnan'] = df['col'].isnull().astype(int)."
    },
    {
        "id": "RAG-S3-01",
        "skill": "S3",
        "topic": "deduplication_integrity",
        "keywords": ["duplicate", "duplicates", "drop_duplicates", "deduplicate", "leakage", "identical"],
        "content": "Deduplication Rule: Exact row duplication artificially inflates sample size N and narrows confidence intervals by factor sqrt(k). In ML, duplicates across train/test splits cause catastrophic data leakage and synthetic test accuracy inflation."
    },
    {
        "id": "RAG-S4-01",
        "skill": "S4",
        "topic": "central_tendency_and_dispersion",
        "keywords": ["mean", "median", "mode", "std", "variance", "iqr", "skewness", "kurtosis"],
        "content": "Descriptive Statistics Protocol: For skewed data, report Median and Interquartile Range (IQR = Q3 - Q1) instead of Mean and Standard Deviation. Positive skew (mean > median) indicates heavy right tail; negative skew (mean < median) indicates heavy left tail."
    },
    {
        "id": "RAG-S5-01",
        "skill": "S5",
        "topic": "chart_selection_rules",
        "keywords": ["chart", "visualization", "plot", "histogram", "box", "scatter", "bar", "violin"],
        "content": "Visualization Mapping: Continuous distributions must be visualized with Box Plot (for Tukey outliers) or Histogram with KDE. 3D charts and Pie charts with > 5 categories are strictly prohibited due to cognitive angle distortion."
    },
    {
        "id": "RAG-S6-01",
        "skill": "S6",
        "topic": "correlation_and_causation_fallacy",
        "keywords": ["correlation", "causation", "pearson", "spearman", "confounder", "spurious", "association"],
        "content": "Fundamental Causal Axiom: Pearson r measures linear association between continuous variables only; Spearman measures monotonic association. Neither implies causal direction. Observational correlation without randomized experimental control (do-calculus) cannot eliminate lurking confounding variables."
    }
]


def retrieve_grounding_context(query: str, skill_code: str = "S2", top_k: int = 2) -> List[Dict[str, Any]]:
    """
    Retrieves the most authoritative domain knowledge chunks matching the query and skill.
    Prevents LLM hallucination by supplying verified analytical guidelines.
    """
    q_words = set(re.findall(r"\w+", query.lower()))
    scored_chunks = []

    for chunk in DOMAIN_KNOWLEDGE_BASE:
        # Boost chunk if it matches current skill
        skill_boost = 3.0 if chunk["skill"] == skill_code else 0.5
        overlap = sum(1 for kw in chunk["keywords"] if kw in q_words)
        score = overlap * skill_boost

        if score > 0:
            scored_chunks.append((score, chunk))

    # Sort descending by relevance score
    scored_chunks.sort(key=lambda x: x[0], reverse=True)

    if not scored_chunks:
        # Fallback to general skill chunk
        fallbacks = [c for c in DOMAIN_KNOWLEDGE_BASE if c["skill"] == skill_code]
        return fallbacks[:top_k] if fallbacks else [DOMAIN_KNOWLEDGE_BASE[1]]

    return [c for _, c in scored_chunks[:top_k]]
