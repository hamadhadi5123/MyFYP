"""
Assessments Page for DataMind.
Implements standardized Pre-Test, Post-Test, and Dynamic Practice evaluation protocols
for empirical research and adaptive learning verification across all skills (S1–S6).
"""

import pandas as pd
import random
from typing import Tuple, Dict, Any, List, Optional
from database.connection import get_db_connection
from database.repositories import SkillRepository



# Comprehensive Question Bank covering all 6 Analytical Skills with Parallel Isomorphic Forms
QUESTION_BANK = {
    "S1": [
        {
            "id": "S1_1",
            "skill_code": "S1",
            "skill_id": 1,
            "skill_name": "Dataset Inspection",
            "question": "Before beginning statistical modeling, what is the primary purpose of inspecting df.shape and df.dtypes?",
            "options": [
                "To normalize numerical variables between 0 and 1",
                "To verify observation count (N), feature count (P), and identify continuous vs categorical columns",
                "To calculate the Pearson correlation matrix",
                "To remove duplicate observations from memory"
            ],
            "correct_index": 1,
            "rationale": "df.shape confirms dataset dimensions (N x P) and df.dtypes verifies data types, preventing silent type-coercion errors."
        },
        {
            "id": "S1_2",
            "skill_code": "S1",
            "skill_id": 1,
            "skill_name": "Dataset Inspection",
            "question": "If df.info() shows a total of 1,000 entries but the column 'Income' has only 850 non-null values, what does this indicate?",
            "options": [
                "The dataset has 150 duplicate rows",
                "There are 150 missing (null) values in the Income feature",
                "Income is a categorical variable with 150 distinct classes",
                "The Income column has an extreme right skew"
            ],
            "correct_index": 1,
            "rationale": "A non-null count of 850 out of 1,000 indicates exactly 150 missing (NaN/null) values requiring imputation or handling."
        },
        {
            "id": "S1_3",
            "skill_code": "S1",
            "skill_id": 1,
            "skill_name": "Dataset Inspection",
            "question": "When inspecting a newly loaded tabular dataset, why should one check df.head() alongside df.shape?",
            "options": [
                "To sort the data alphabetically by column headers",
                "To visually verify column alignment, sample values, and header formatting before heavy transformations",
                "To automatically impute all missing values",
                "To generate box plots of all numerical features"
            ],
            "correct_index": 1,
            "rationale": "df.head() offers immediate visual confirmation of delimiters, header rows, and sample values."
        }
    ],
    "S2": [
        {
            "id": "S2_1",
            "skill_code": "S2",
            "skill_id": 2,
            "skill_name": "Missing Value Analysis",
            "question": "When handling missing values in a skewed continuous salary column with extreme outliers, which imputation method is most robust?",
            "options": [
                "Mean Imputation",
                "Median Imputation",
                "Random Value Imputation",
                "Zero Imputation"
            ],
            "correct_index": 1,
            "rationale": "The median represents the 50th percentile and is resistant to extreme outliers, whereas the mean is dragged heavily by extremes."
        },
        {
            "id": "S2_2",
            "skill_code": "S2",
            "skill_id": 2,
            "skill_name": "Missing Value Analysis",
            "question": "Why is Mean Imputation generally inadvisable for a continuous variable with high positive skewness?",
            "options": [
                "It always produces negative values",
                "The mean is heavily pulled towards extreme positive outliers, biasing imputed values upward",
                "It cannot be calculated on float columns",
                "It automatically deletes the corresponding rows"
            ],
            "correct_index": 1,
            "rationale": "Extreme high values exert strong leverage on the arithmetic mean, causing imputed entries to be systematically overestimated."
        },
        {
            "id": "S2_3",
            "skill_code": "S2",
            "skill_id": 2,
            "skill_name": "Missing Value Analysis",
            "question": "In a dataset with 40% missing entries in a secondary feature, what is the major risk of complete-case analysis (df.dropna())?",
            "options": [
                "It increases computational memory usage",
                "It discards 40% of valid participant observations, severely reducing sample size and statistical power",
                "It forces categorical variables to become numeric",
                "It inflates the Pearson correlation to exactly 1.0"
            ],
            "correct_index": 1,
            "rationale": "Dropping rows with missing values causes massive statistical power loss and introduces attrition bias if data is not MCAR."
        }
    ],
    "S3": [
        {
            "id": "S3_1",
            "skill_code": "S3",
            "skill_id": 3,
            "skill_name": "Duplicate Detection",
            "question": "What is the primary statistical danger of retaining identical duplicate rows in a dataset before training predictive models?",
            "options": [
                "It automatically creates missing values in numerical columns",
                "It artificially deflates standard errors, creates false precision, and causes severe data leakage between train/test splits",
                "It converts continuous variables into string objects",
                "It inverts the direction of Pearson correlation coefficients"
            ],
            "correct_index": 1,
            "rationale": "Duplicate rows violate the assumption of independent observations, deflating variance estimates and causing test-set contamination."
        },
        {
            "id": "S3_2",
            "skill_code": "S3",
            "skill_id": 3,
            "skill_name": "Duplicate Detection",
            "question": "Which pandas method accurately identifies and eliminates duplicate observations across all feature columns?",
            "options": [
                "df.drop_na()",
                "df.drop_duplicates()",
                "df.unique()",
                "df.filter_duplicates()"
            ],
            "correct_index": 1,
            "rationale": "df.drop_duplicates() removes repeated rows while keeping the first occurrence by default."
        },
        {
            "id": "S3_3",
            "skill_code": "S3",
            "skill_id": 3,
            "skill_name": "Duplicate Detection",
            "question": "If an e-commerce transactions table contains duplicate transaction IDs caused by network retries, what is the best deduplication strategy?",
            "options": [
                "Keep all records to preserve transaction history",
                "Deduplicate based on subset=['transaction_id'] keeping the first occurrence",
                "Replace duplicate transaction amounts with zero",
                "Compute the average of all columns across duplicates"
            ],
            "correct_index": 1,
            "rationale": "Subsetting by primary key ('transaction_id') isolates the unique business entity without discarding legitimate identical values in other columns."
        }
    ],
    "S4": [
        {
            "id": "S4_1",
            "skill_code": "S4",
            "skill_id": 4,
            "skill_name": "Descriptive Statistics",
            "question": "If a company's salary data has Mean = $115,000 and Median = $62,000, what does this discrepancy indicate about distribution shape?",
            "options": [
                "The distribution is symmetric and normally distributed",
                "The distribution is right-skewed (positively skewed) due to high-earning outliers",
                "The distribution is left-skewed (negatively skewed)",
                "The standard deviation must be zero"
            ],
            "correct_index": 1,
            "rationale": "When Mean > Median, extreme large tail values pull the arithmetic mean upward, producing a positive (right) skew."
        },
        {
            "id": "S4_2",
            "skill_code": "S4",
            "skill_id": 4,
            "skill_name": "Descriptive Statistics",
            "question": "Which measure of statistical dispersion is resistant to extreme outliers in non-normal continuous data?",
            "options": [
                "Standard Deviation",
                "Interquartile Range (IQR = Q3 - Q1)",
                "Sample Variance",
                "Total Range (Max - Min)"
            ],
            "correct_index": 1,
            "rationale": "IQR spans the middle 50% of ordered data and ignores values in the extreme tails, making it highly robust."
        },
        {
            "id": "S4_3",
            "skill_code": "S4",
            "skill_id": 4,
            "skill_name": "Descriptive Statistics",
            "question": "When comparing two test score distributions with the same Mean of 75, Distribution A has Std = 5 while Distribution B has Std = 22. What does this mean?",
            "options": [
                "Distribution A has much higher variance than B",
                "Scores in Distribution B are much more widely dispersed away from the mean than in A",
                "Distribution B has more missing values than A",
                "Distribution A must be non-linear"
            ],
            "correct_index": 1,
            "rationale": "Standard deviation measures average distance from the mean; higher standard deviation reflects greater dispersion."
        }
    ],
    "S5": [
        {
            "id": "S5_1",
            "skill_code": "S5",
            "skill_id": 5,
            "skill_name": "Data Visualization",
            "question": "Which visualization is most appropriate for assessing both central tendency and extreme outliers in a numerical feature?",
            "options": [
                "Pie Chart",
                "Box Plot",
                "Stacked Area Chart",
                "Donut Chart"
            ],
            "correct_index": 1,
            "rationale": "A Tukey Box Plot shows the median line, IQR box, and individual points beyond 1.5 x IQR as outliers."
        },
        {
            "id": "S5_2",
            "skill_code": "S5",
            "skill_id": 5,
            "skill_name": "Data Visualization",
            "question": "Which visualization is best suited for examining the relationship and potential correlation between two continuous variables?",
            "options": [
                "Scatter Plot",
                "Pie Chart",
                "Histogram",
                "Categorical Bar Chart"
            ],
            "correct_index": 0,
            "rationale": "A 2D Scatter Plot maps pairs of continuous values to X and Y coordinates, revealing linear, non-linear, or clustered relationships."
        },
        {
            "id": "S5_3",
            "skill_code": "S5",
            "skill_id": 5,
            "skill_name": "Data Visualization",
            "question": "When visualizing the empirical probability distribution of a single continuous feature to verify Gaussian normality, which chart is standard?",
            "options": [
                "Donut Chart",
                "Histogram with Kernel Density Estimate (KDE)",
                "Tree Map",
                "Radar Chart"
            ],
            "correct_index": 1,
            "rationale": "A Histogram with KDE overlay plots bin frequencies and a smooth density curve, showing skewness, kurtosis, and modality."
        }
    ],
    "S6": [
        {
            "id": "S6_1",
            "skill_code": "S6",
            "skill_id": 6,
            "skill_name": "Correlation Interpretation",
            "question": "If two variables show a Pearson correlation of r = +0.89, which conclusion is statistically valid?",
            "options": [
                "Variable A definitely causes Variable B to increase.",
                "There is a strong positive linear association, but it does not prove causation.",
                "The data must be completely free of outliers.",
                "Both variables must follow a uniform distribution."
            ],
            "correct_index": 1,
            "rationale": "Pearson r measures linear co-variation, but cannot prove causation due to confounding, reverse causality, or coincidence."
        },
        {
            "id": "S6_2",
            "skill_code": "S6",
            "skill_id": 6,
            "skill_name": "Correlation Interpretation",
            "question": "Ice cream sales and drowning incidents have a strong positive correlation (r = +0.82). What best explains this finding?",
            "options": [
                "Eating ice cream causes swimming cramps and drowning",
                "A lurking confounding variable (e.g., hot summer weather) increases both ice cream consumption and swimming activity",
                "Drowning incidents cause vendors to sell more ice cream",
                "The calculation of Pearson correlation is mathematically invalid for weather"
            ],
            "correct_index": 1,
            "rationale": "This is a classic spurious correlation driven by a third confounding variable (summer temperature)."
        },
        {
            "id": "S6_3",
            "skill_code": "S6",
            "skill_id": 6,
            "skill_name": "Correlation Interpretation",
            "question": "Two continuous variables show a Pearson correlation of r = 0.00. Does this definitively prove the variables are completely independent?",
            "options": [
                "Yes, r = 0 proves no relationship of any kind exists",
                "No, Pearson r only measures linear relationships; a strong non-linear relationship could still exist",
                "Yes, r = 0 implies both variables are constants",
                "No, it proves the variables are inversely proportional"
            ],
            "correct_index": 1,
            "rationale": "Pearson r only captures linear associations; non-linear dependencies (such as y = x^2 centered at 0) yield r = 0."
        }
    ]
}


def evaluate_causal_why_probe(answer_text: str, probe_type: str) -> Tuple[int, str]:
    """
    Rubric-scored evaluator for conceptual 'Why' questions (Criterion 4: Causal Explainability).
    Scored on a 0–2 scale:
      0: Incorrect / Misconception
      1: Partial Conceptual Understanding
      2: Rigorous Causal / Mathematical Explanation
    """
    text_lower = answer_text.strip().lower()
    if len(text_lower) < 10:
        return 0, "Response is too brief or incomplete to demonstrate conceptual understanding."

    if probe_type == "correlation_causation":
        # Check for misconception: claiming it DOES prove causation
        if "proves that" in text_lower or "definitely causes" in text_lower:
            return 0, "Score 0/2: Fundamental Misconception — Claimed correlation proves causation."

        # Key elements: confounding / lurking / third variable, reverse causality, experiment / manipulation
        has_confound = any(k in text_lower for k in ["confound", "lurking", "third variable", "omitted", "another factor", "coincidence", "weather", "temperature"])
        has_mechanism = any(k in text_lower for k in ["association", "linear", "covari", "relation", "not cause", "does not mean", "reverse"])

        if has_confound and has_mechanism:
            return 2, "Score 2/2: Rigorous Causal Understanding — Accurately explained linear co-variation, explicitly distinguished association from causation, and identified confounding / third-variable mechanisms."
        elif has_mechanism or has_confound:
            return 1, "Score 1/2: Partial Understanding — Correctly stated that correlation is not causation, but lacked a complete discussion of confounding mechanisms or reverse causality."
        else:
            return 0, "Score 0/2: Insufficient conceptual depth on why correlation fails to establish a causal mechanism."

    elif probe_type == "median_robustness":
        # Key elements: position/rank/50th percentile vs summation/magnitude/leverage
        has_rank = any(k in text_lower for k in ["rank", "position", "order", "middle", "50th", "percentile"])
        has_leverage = any(k in text_lower for k in ["sum", "total", "magnitude", "leverage", "pull", "drag", "extreme", "weight"])

        if has_rank and has_leverage:
            return 2, "Score 2/2: Rigorous Mathematical Understanding — Explained that median depends only on ordinal position/rank, while the mean sums all magnitudes, allowing extreme outliers to exert leverage on the arithmetic total."
        elif has_rank or has_leverage:
            return 1, "Score 1/2: Partial Understanding — Recognized that outliers affect the mean more than the median, but did not fully contrast ordinal ranking with arithmetic summation."
        else:
            return 0, "Score 0/2: Vague or incomplete explanation of median outlier resistance."

    return 1, "Score 1/2: General response recorded."


def get_questions_for_phase(phase_choice: str, seed: int = 42) -> list:
    """Select appropriate question battery matching research design and test phase."""
    skills_order = ["S1", "S2", "S3", "S4", "S5", "S6"]
    
    if "Pre-Test" in phase_choice:
        # Form A: Variant 0 for all skills
        return [QUESTION_BANK[sk][0] for sk in skills_order]
    elif "Post-Test" in phase_choice:
        # Form B: Variant 1 (parallel isomorphic form) for all skills
        return [QUESTION_BANK[sk][1] for sk in skills_order]
    elif "Delayed Retention" in phase_choice:
        # Form C: Variant 2 (2-Week Delayed Retention - Soderstrom & Bjork, 2015)
        return [QUESTION_BANK[sk][2] for sk in skills_order]
    elif "Full 18-Question" in phase_choice:
        # Comprehensive Battery: All 3 variants for each of the 6 skills (18 questions total)
        all_q = []
        for sk in skills_order:
            all_q.extend(QUESTION_BANK[sk])
        return all_q
    else:
        # Randomized shuffle: Pick random variant from each skill
        rng = random.Random(seed)
        return [rng.choice(QUESTION_BANK[sk]) for sk in skills_order]



def render_assessments():
    import streamlit as st
    user_id = st.session_state.get("user_id")


    st.markdown("## 📝 Unaided Knowledge Assessments")
    st.caption("Standardized Pre-Test, Post-Test, and Dynamic Practice battery across skills S1 to S6.")

    col_phase, col_action = st.columns([2.5, 1.2])
    with col_phase:
        test_type = st.radio(
            "Select Assessment Battery:",
            [
                "Pre-Test (Baseline Diagnostic - Form A)",
                "Post-Test (Immediate Post-Intervention - Form B)",
                "Delayed Retention Test (2-Weeks Post-Intervention - Form C)",
                "Full 18-Question Comprehensive Diagnostic (All S1–S6 Items)",
                "Randomized Question Battery (Dynamic Shuffle)"
            ],
            horizontal=False
        )

    # Determine type_code
    if "Pre-Test" in test_type:
        type_code = "pre_test"
    elif "Post-Test" in test_type:
        type_code = "post_test"
    elif "Delayed Retention" in test_type:
        type_code = "delayed_retention"
    elif "Full 18-Question" in test_type:
        type_code = "comprehensive_18q"
    else:
        type_code = "randomized"

    # Seed management for shuffle
    shuffle_key = f"assessment_seed_{type_code}"
    if shuffle_key not in st.session_state:
        st.session_state[shuffle_key] = random.randint(1000, 99999)

    with col_action:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Generate New Question Set", use_container_width=True):
            st.session_state[shuffle_key] = random.randint(1000, 99999)
            # Clear previous answers
            for k in list(st.session_state.keys()):
                if k.startswith(f"q_{type_code}_") or k.startswith(f"why_{type_code}_"):
                    del st.session_state[k]
            st.session_state[f"last_assessment_result_{type_code}"] = None
            st.rerun()

    current_questions = get_questions_for_phase(test_type, seed=st.session_state[shuffle_key])

    st.markdown(
        f"""
        <div style="background:#172438; border:1px solid #1E293B; border-radius:10px; padding:14px 18px; margin-bottom:18px;">
            <span style="font-weight:700; color:#60A5FA;">Instructions for {test_type.split('(')[0].strip()}:</span>
            <p style="font-size:13px; color:#CBD5E1; margin:6px 0 0 0;">
                Complete this diagnostic independently without using the AI Co-Pilot.
                This battery tests <b>6 Analytical Skills (S1–S6)</b> to scientifically assess conceptual retention, transfer,
                and 2-week delayed retention under Soderstrom & Bjork (2015).
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Question Form
    answers = {}
    why_answers = {}
    with st.form(key=f"assessment_form_{type_code}"):
        for idx, q in enumerate(current_questions, start=1):
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; gap:8px; margin-top:14px; margin-bottom:4px;">
                    <span style="background:#1E293B; color:#93C5FD; font-size:11px; font-weight:700; padding:2px 8px; border-radius:4px; border:1px solid #3B82F6;">
                        Skill: {q['skill_code']} - {q['skill_name']}
                    </span>
                    <span style="font-size:11px; color:#94A3B8;">Item ID: {q['id']}</span>
                </div>
                <div style="font-size:15px; font-weight:600; color:#F8FAFC; margin-bottom:6px;">
                    Q{idx}. {q['question']}
                </div>
                """,
                unsafe_allow_html=True
            )
            choice = st.radio(
                f"Select your answer for Q{idx}:",
                q["options"],
                key=f"q_{type_code}_{q['id']}",
                label_visibility="collapsed"
            )
            answers[q["id"]] = choice
            st.markdown("<hr style='border:0; border-top:1px solid #1E293B; margin:16px 0;'>", unsafe_allow_html=True)

        # Rubric-Scored Conceptual 'Why' Probes (for Post-Test, Delayed Retention, and Comprehensive Diagnostic)
        include_why_probes = type_code in ("post_test", "delayed_retention", "comprehensive_18q")
        if include_why_probes:
            st.markdown(
                """
                <div style="background:#0F172A; border-left:4px solid #8B5CF6; padding:12px 16px; margin:20px 0 14px 0; border-radius:6px;">
                    <h4 style="margin:0 0 6px 0; color:#A78BFA;">🧠 Conceptual Explainability Probes (Rubric Scored: 0–2)</h4>
                    <span style="font-size:12px; color:#94A3B8;">Scientific Criterion 4: Demonstrating mechanistic understanding beyond rote formula completion.</span>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.markdown("<b>Why-Probe 1 (S6 Correlation vs Causation):</b> Explain in your own words why high correlation ($r=0.85$) does NOT establish a causal relationship. What role do confounding / third variables play?")
            why_answers["why_corr"] = st.text_area(
                "Why-Probe 1 Explanation:",
                key=f"why_{type_code}_corr",
                placeholder="Discuss linear association, confounding factors, and why an experimental intervention is needed...",
                height=90,
                label_visibility="collapsed"
            )

            st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
            st.markdown("<b>Why-Probe 2 (S4 Median vs Mean Robustness):</b> Explain why the median is mathematically resistant to extreme salary outliers, whereas the arithmetic mean is sensitive.")
            why_answers["why_median"] = st.text_area(
                "Why-Probe 2 Explanation:",
                key=f"why_{type_code}_median",
                placeholder="Explain the mathematical difference between 50th percentile rank order and summing total magnitudes...",
                height=90,
                label_visibility="collapsed"
            )
            st.markdown("<hr style='border:0; border-top:1px solid #1E293B; margin:16px 0;'>", unsafe_allow_html=True)

        submitted = st.form_submit_button("Submit Assessment", type="primary", use_container_width=True)

    if submitted:
        score = 0
        detailed_eval = []
        conn = get_db_connection()
        try:
            with conn:
                for q in current_questions:
                    chosen_opt = answers.get(q["id"])
                    correct_opt = q["options"][q["correct_index"]]
                    is_correct = (chosen_opt == correct_opt)
                    if is_correct:
                        score += 1

                    detailed_eval.append({
                        "id": q["id"],
                        "skill_code": q["skill_code"],
                        "skill_name": q["skill_name"],
                        "question": q["question"],
                        "chosen": chosen_opt,
                        "correct": correct_opt,
                        "is_correct": is_correct,
                        "rationale": q["rationale"]
                    })

                    # Record to database per skill
                    conn.execute(
                        """
                        INSERT INTO assessment_results (participant_id, assessment_type, skill_id, score, total_score)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (f"user_{user_id}", type_code, q["skill_id"], 1.0 if is_correct else 0.0, 1.0)
                    )

                # Process Why Probes if applicable
                why_eval = []
                if include_why_probes:
                    corr_text = why_answers.get("why_corr", "")
                    s_corr, r_corr = evaluate_causal_why_probe(corr_text, "correlation_causation")
                    why_eval.append({
                        "probe": "Correlation vs Causation",
                        "score": s_corr,
                        "response": corr_text,
                        "rubric_feedback": r_corr
                    })

                    med_text = why_answers.get("why_median", "")
                    s_med, r_med = evaluate_causal_why_probe(med_text, "median_robustness")
                    why_eval.append({
                        "probe": "Median Outlier Resistance",
                        "score": s_med,
                        "response": med_text,
                        "rubric_feedback": r_med
                    })
        finally:
            conn.close()

        total = len(current_questions)
        pct = (score / total) * 100
        st.session_state[f"last_assessment_result_{type_code}"] = {
            "score": score,
            "total": total,
            "pct": pct,
            "details": detailed_eval,
            "why_probes": why_eval if include_why_probes else []
        }
        st.rerun()

    # Display Results if available
    last_res = st.session_state.get(f"last_assessment_result_{type_code}")
    if last_res:
        score = last_res["score"]
        total = last_res["total"]
        pct = last_res["pct"]
        badge_color = "#10B981" if pct >= 80 else "#F59E0B" if pct >= 50 else "#EF4444"

        st.markdown(
            f"""
            <div style="background:#0F172A; border-left: 5px solid {badge_color}; border-radius:8px; padding:18px; margin:20px 0;">
                <h3 style="margin:0 0 8px 0; color:{badge_color};">🎯 Assessment Score: {score} / {total} ({pct:.0f}%)</h3>
                <p style="margin:0; font-size:13px; color:#CBD5E1;">
                    Your unaided diagnostic performance has been securely saved to empirical study records.
                    Review the skill-by-skill pedagogical rationale below:
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### 📋 Pedagogical Review & Solution Key")
        for item in last_res["details"]:
            status_badge = "✅ Correct" if item["is_correct"] else "❌ Incorrect"
            border_c = "#10B981" if item["is_correct"] else "#EF4444"
            st.markdown(
                f"""
                <div style="border-left: 3px solid {border_c}; background:#172438; border-radius:6px; padding:12px 16px; margin-bottom:12px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-weight:700; color:#93C5FD;">[{item['skill_code']}: {item['skill_name']}]</span>
                        <span style="font-weight:700; color:{border_c}; font-size:12px;">{status_badge}</span>
                    </div>
                    <div style="font-size:13px; color:#F1F5F9; margin:6px 0;"><b>Question:</b> {item['question']}</div>
                    <div style="font-size:12px; color:#94A3B8;"><b>Your Answer:</b> {item['chosen']}</div>
                    <div style="font-size:12px; color:#34D399;"><b>Correct Answer:</b> {item['correct']}</div>
                    <div style="font-size:12px; color:#60A5FA; margin-top:6px; border-top:1px solid #1E293B; padding-top:6px;">
                        💡 <b>Statistical Rationale:</b> {item['rationale']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Render Why-Probes Rubric Evaluation if present
        if last_res.get("why_probes"):
            st.markdown("### 🧠 Conceptual 'Why' Explainability Rubric Results")
            for wp in last_res["why_probes"]:
                p_score = wp["score"]
                p_color = "#10B981" if p_score == 2 else ("#F59E0B" if p_score == 1 else "#EF4444")
                st.markdown(
                    f"""
                    <div style="border-left: 3px solid {p_color}; background:#172438; border-radius:6px; padding:12px 16px; margin-bottom:12px;">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-weight:700; color:#A78BFA;">{wp['probe']}</span>
                            <span style="font-weight:700; color:{p_color}; font-size:13px;">Score: {p_score} / 2</span>
                        </div>
                        <div style="font-size:12px; color:#94A3B8; margin:6px 0;"><b>Your Explanation:</b> <i>"{wp['response']}"</i></div>
                        <div style="font-size:12px; color:#60A5FA; border-top:1px solid #1E293B; padding-top:6px;">
                            📋 <b>Rubric Feedback:</b> {wp['rubric_feedback']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # Historical Performance Table
    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)
    st.markdown("### 📊 Your Assessment Attempt History")
    conn = get_db_connection()
    try:
        history_df = pd.read_sql_query(
            """
            SELECT assessment_type, COUNT(*) as questions_tested, SUM(score) as correct_answers, assessed_at
            FROM assessment_results
            WHERE participant_id = ?
            GROUP BY assessed_at, assessment_type
            ORDER BY assessed_at DESC
            LIMIT 10
            """,
            conn,
            params=[f"user_{user_id}"]
        )
        if not history_df.empty:
            history_df["Score (%)"] = (history_df["correct_answers"] / history_df["questions_tested"] * 100).round(1)
            history_df.rename(columns={
                "assessment_type": "Assessment Battery",
                "questions_tested": "Total Questions",
                "correct_answers": "Score",
                "assessed_at": "Timestamp"
            }, inplace=True)
            st.dataframe(history_df[["Timestamp", "Assessment Battery", "Score", "Total Questions", "Score (%)"]], use_container_width=True)
        else:
            st.info("No previous assessment records found for this account. Complete the diagnostic above to record your baseline.")
    except Exception:
        pass
    finally:
        conn.close()
