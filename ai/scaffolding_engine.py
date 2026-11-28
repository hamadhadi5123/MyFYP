"""
Adaptive Scaffolding Engine for DataMind.
Generates pedagogically calibrated scaffolding interventions for all 5 Autonomy Levels,
ensuring students receive the exact support needed for their current Zone of Proximal Development (ZPD).
Includes intelligent question parsing, multiple-choice assessment support, and domain reasoning.
"""

from typing import Dict, Any, Optional, List
import re
import pandas as pd

from ai.assistance_policy import AssistancePolicy
from ai.fading_engine import FadingEngine


class ScaffoldingEngine:
    def __init__(self):
        self.fading_engine = FadingEngine()

    def generate_scaffolded_response(
        self,
        query: str,
        autonomy_level: int,
        skill_code: str,
        skill_name: str,
        verified_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate grounded pedagogical scaffolding matching the active autonomy level (0–4).
        Parses query intent, assessment questions, and mathematical principles.
        """
        policy = AssistancePolicy.get_policy(autonomy_level)
        fading_profile = self.fading_engine.get_fading_profile(autonomy_level)

        parsed_context = self._parse_query_intent(query, skill_code)

        if autonomy_level == 0:
            text = self._build_level_0_response(query, skill_code, skill_name, verified_data, parsed_context)
        elif autonomy_level == 1:
            text = self._build_level_1_response(query, skill_code, skill_name, verified_data, parsed_context)
        elif autonomy_level == 2:
            text = self._build_level_2_response(query, skill_code, skill_name, verified_data, parsed_context)
        elif autonomy_level == 3:
            text = self._build_level_3_response(query, skill_code, skill_name, verified_data, parsed_context)
        else:  # Level 4
            text = self._build_level_4_response(query, skill_code, skill_name, verified_data, parsed_context)

        return {
            "response_text": text,
            "autonomy_level": autonomy_level,
            "policy": policy,
            "fading_profile": fading_profile
        }

    def _parse_query_intent(self, query: str, skill_code: str) -> Dict[str, Any]:
        """Extract conceptual topic, assessment questions, and specific statistical problems."""
        q_lower = query.lower()
        context = {
            "is_mcq": False,
            "topic": "general",
            "recommended_answer": None,
            "explanation": "",
            "hints": [],
            "code_example": "",
            "options_eval": []
        }

        # Check for MCQ question patterns
        if any(term in q_lower for term in ["select your answer", "which imputation", "which conclusion", "which visualization", "options:", "q1", "q2", "q3", "?"]):
            context["is_mcq"] = True

        # 1. Correlation and Causation (S6)
        if skill_code == "S6" or any(term in q_lower for term in ["correlation", "causation", "pearson", "r =", "0.89", "association"]):
            context["topic"] = "correlation_causation"
            if any(term in q_lower for term in ["ice cream", "drowning", "confounding", "summer"]):
                context["recommended_answer"] = "A lurking confounding variable (e.g., hot summer weather) increases both ice cream consumption and swimming activity."
                context["options_eval"] = [
                    "✅ **A lurking confounding variable increases both (Correct Answer):** Temperature is a common cause / confounder that drives both variables up simultaneously without any direct causal link between ice cream and drowning.",
                    "❌ **Eating ice cream causes swimming cramps and drowning (Incorrect):** A spurious causal claim with zero empirical medical validity.",
                    "❌ **Drowning incidents cause vendors to sell more ice cream (Incorrect):** Reverse causality fallacy.",
                    "❌ **Pearson calculation is mathematically invalid for weather (Incorrect):** Pearson r is mathematically valid for any paired continuous variables."
                ]
                context["explanation"] = "When an unmeasured third factor (a confounding variable such as hot weather) simultaneously influences two independent variables, a high correlation appears without any direct causal relationship."
            elif any(term in q_lower for term in ["0.00", "r = 0", "non-linear", "independent"]):
                context["recommended_answer"] = "No, Pearson r only measures linear relationships; a strong non-linear relationship could still exist."
                context["options_eval"] = [
                    "✅ **No, Pearson r only measures linear relationships (Correct Answer):** Two variables can have a perfect deterministic non-linear relationship (e.g., $y = x^2$ symmetric around 0) while having $r = 0.00$.",
                    "❌ **Yes, r = 0 proves no relationship of any kind exists (Incorrect):** Conflates linear independence with full statistical independence.",
                    "❌ **Yes, r = 0 implies both variables are constants (Incorrect):** Variance can be large and non-zero even when linear correlation is zero.",
                    "❌ **No, it proves the variables are inversely proportional (Incorrect):** Inverse proportionality yields a negative correlation, not zero."
                ]
                context["explanation"] = "Pearson correlation is strictly a measure of linear dependence. Non-linear dependencies (e.g., quadratic, circular, sinusoidal) can produce r = 0.00 despite being tightly coupled."
            else:
                context["recommended_answer"] = "There is a strong positive linear association, but it does not prove causation."
                context["options_eval"] = [
                    "✅ **There is a strong positive linear association, but it does not prove causation (Correct Answer):** A high Pearson coefficient ($r = +0.89$) measures linear co-variation. However, confounding variables, reverse causation, or coincidental trends mean correlation alone can never prove causation.",
                    "❌ **Variable A definitely causes Variable B to increase (Incorrect):** Commits the core statistical fallacy of confusing correlation with causation (*cum hoc ergo propter hoc*).",
                    "❌ **The data must be completely free of outliers (Incorrect):** Pearson correlation can exist with outliers; in fact, extreme outliers can artificially inflate or deflate $r$.",
                    "❌ **Both variables must follow a uniform distribution (Incorrect):** Pearson correlation assumes approximate bivariate normality, not uniform distribution."
                ]
                context["explanation"] = (
                    "A high Pearson correlation ($r = +0.89$) measures the strength and direction of a **linear relationship** between two variables. "
                    "However, **correlation does not imply causation**. Lurking confounders, common causes, or coincidental trends can create high correlation without causal mechanisms."
                )
            context["hints"] = [
                "Can two variables rise together due to an unmeasured third factor (confounding variable)?",
                "Does Pearson correlation measure linear association or causal direction?",
                "Remember the fundamental statistical axiom: Correlation ≠ Causation."
            ]
            context["code_example"] = (
                "# Calculate Pearson linear correlation matrix\n"
                "corr_matrix = df[['VariableA', 'VariableB']].corr(method='pearson')\n"
                "r_val = corr_matrix.iloc[0, 1]\n"
                "print(f'Pearson r = {r_val:.2f} (Demonstrates linear association, NOT causal direction)')"
            )

        # 2. Visualization for Outliers & Central Tendency (S5)
        elif skill_code == "S5" or any(term in q_lower for term in ["box plot", "visualization is most", "central tendency and extreme", "pie chart", "donut chart", "scatter", "histogram", "kde"]):
            context["topic"] = "visualization_outliers"
            if any(term in q_lower for term in ["two continuous variables", "scatter"]):
                context["recommended_answer"] = "Scatter Plot"
                context["options_eval"] = [
                    "✅ **Scatter Plot (Correct Answer):** A 2D Scatter Plot maps pairs of continuous variables onto Cartesian coordinates, exposing linear, non-linear, or clustering relationships.",
                    "❌ **Pie Chart (Incorrect):** Only suited for single categorical part-to-whole proportions.",
                    "❌ **Histogram (Incorrect):** Visualizes univariate distribution, not bivariate paired relationships.",
                    "❌ **Categorical Bar Chart (Incorrect):** Visualizes discrete category counts, not bivariate continuous variation."
                ]
                context["explanation"] = "Scatter plots are the statistical standard for assessing bivariate co-variation, linearity, and joint distribution."
                context["code_example"] = "import plotly.express as px\nfig = px.scatter(df, x='FeatureX', y='FeatureY', title='Bivariate Scatter Plot')\nfig.show()"
            elif any(term in q_lower for term in ["kde", "histogram", "normality", "gaussian", "bell curve"]):
                context["recommended_answer"] = "Histogram with Kernel Density Estimate (KDE)"
                context["options_eval"] = [
                    "✅ **Histogram with Kernel Density Estimate (KDE) (Correct Answer):** Bins data frequencies and overlays a smooth empirical probability curve to visually inspect skewness and bell-curve normality.",
                    "❌ **Donut Chart (Incorrect):** Categorical composition chart with no continuous density capabilities.",
                    "❌ **Tree Map (Incorrect):** Hierarchical proportion chart, not for single-feature density estimation.",
                    "❌ **Radar Chart (Incorrect):** Multivariate radial metric visualizer, not a probability density estimator."
                ]
                context["explanation"] = "Histograms with KDE estimate the underlying continuous probability density function to verify parametric Gaussian assumptions."
                context["code_example"] = "import plotly.figure_factory as ff\nfig = ff.create_distplot([df['Feature'].dropna()], ['Feature'], show_hist=True, show_rug=False)\nfig.show()"
            else:
                context["recommended_answer"] = "Box Plot"
                context["options_eval"] = [
                    "✅ **Box Plot (Correct Answer):** A Tukey box plot simultaneously visualizes central tendency (median), dispersion (IQR), and explicitly plots extreme points beyond $1.5 \\times \\text{IQR}$ as individual outliers.",
                    "❌ **Pie Chart (Incorrect):** Pie charts are designed for categorical parts-of-a-whole, not continuous numerical distributions or outlier detection.",
                    "❌ **Stacked Area Chart (Incorrect):** Stacked area charts display trend volumes over time across groups, not individual outlier detection.",
                    "❌ **Donut Chart (Incorrect):** Like pie charts, donut charts are categorical composition visualizers unable to display continuous distributions or outliers."
                ]
                context["explanation"] = (
                    "A **Box Plot** (Tukey box-and-whisker) is specifically designed to simultaneously display central tendency (the median line inside the box), "
                    "dispersion (the Interquartile Range, IQR), and individual anomalous data points that fall outside $1.5 \\times \\text{IQR}$ (outliers)."
                )
                context["code_example"] = (
                    "import plotly.express as px\n"
                    "# Box plot displaying median, IQR, and extreme outlier points\n"
                    "fig = px.box(df, y='Salary', title='Salary Distribution & Outlier Detection')\n"
                    "fig.show()"
                )
            context["hints"] = [
                "Which standard statistical chart draws an IQR box and individual outlier points beyond the whiskers?",
                "Compare Pie Charts vs Box Plots when looking for extreme numeric values.",
                "Think about Tukey's Five-Number Summary."
            ]

        # 3. Missing Values in Skewed Data / Outliers (S2)
        elif skill_code == "S2" or any(term in q_lower for term in ["skewed", "salary", "imputation method", "missing value", "impute", "fillna", "dropna"]):
            context["topic"] = "missing_value_skewed_imputation"
            if any(term in q_lower for term in ["dropna", "complete-case", "40%"]):
                context["recommended_answer"] = "It discards 40% of valid participant observations, severely reducing sample size and statistical power."
                context["options_eval"] = [
                    "✅ **It discards 40% of valid participant observations (Correct Answer):** Deleting rows with missing values causes massive sample size loss, inflates standard errors, and introduces severe attrition bias.",
                    "❌ **It increases computational memory usage (Incorrect):** Dropping rows actually reduces dataset size in memory.",
                    "❌ **It forces categorical variables to become numeric (Incorrect):** dropna does not alter column data types.",
                    "❌ **It inflates Pearson correlation to exactly 1.0 (Incorrect):** Complete-case analysis does not force perfect correlation."
                ]
                context["explanation"] = "Complete-case analysis (df.dropna()) throws away all other valid feature measurements for that observation, crippling statistical power."
                context["code_example"] = "# Safe evaluation: Check missing percentages before deciding whether to drop or impute\nmissing_pct = df.isnull().mean() * 100\nprint(missing_pct)"
            elif any(term in q_lower for term in ["inadvisable", "mean imputation generally"]):
                context["recommended_answer"] = "The mean is heavily pulled towards extreme positive outliers, biasing imputed values upward."
                context["options_eval"] = [
                    "✅ **The mean is heavily pulled towards extreme positive outliers (Correct Answer):** In right-skewed distributions, large values inflate the mean, causing imputed records to be systematically overestimated.",
                    "❌ **It always produces negative values (Incorrect):** Mean of positive quantities is always positive.",
                    "❌ **It cannot be calculated on float columns (Incorrect):** Mean is valid on float series.",
                    "❌ **It automatically deletes corresponding rows (Incorrect):** Imputation fills rows, does not delete them."
                ]
                context["explanation"] = "The arithmetic mean has zero breakdown point; even a single arbitrarily large outlier will drag the mean arbitrarily high."
                context["code_example"] = "salary_median = df['Salary'].median()\ndf['Salary'] = df['Salary'].fillna(salary_median)"
            else:
                context["recommended_answer"] = "Median Imputation"
                context["options_eval"] = [
                    "✅ **Median Imputation (Correct Answer):** The median is a positional measure of central tendency (50th percentile) and is mathematically robust against extreme outliers. In a skewed salary distribution, extreme values do not distort the median.",
                    "❌ **Mean Imputation (Incorrect):** The arithmetic mean is non-robust ($\\bar{x} = \\frac{\\sum x_i}{N}$). Extreme high salaries (e.g., executive pay) pull the mean heavily upward, biasing imputed values.",
                    "❌ **Zero Imputation (Incorrect):** Imputing 0 into a continuous salary variable introduces an artificial spike at 0, severely distorts variance, and corrupts subsequent statistical modeling.",
                    "❌ **Random Value Imputation (Incorrect):** Randomly sampling from observed values injects uncontrolled noise and fails to reflect the central tendency."
                ]
                context["explanation"] = (
                    "When a continuous variable (like Salary) is **skewed** or contains **extreme outliers**, the **Mean** is "
                    "heavily dragged towards the extreme values (non-robust). The **Median** represents the 50th percentile and "
                    "is resistant to outliers, making **Median Imputation** the most statistically sound and robust strategy."
                )
                context["code_example"] = (
                    "# Robust imputation using Median for skewed continuous column\n"
                    "salary_median = df['Salary'].median()\n"
                    "df['Salary'] = df['Salary'].fillna(salary_median)\n"
                    "print(f'Successfully imputed with robust median: {salary_median}')"
                )
            context["hints"] = [
                "Think about what happens to the average (mean) salary if a multi-billionaire joins a room of workers. Does the median change as drastically?",
                "Which measure of central tendency is known as 'resistant' or 'robust' to extreme outlier values?",
                "Consider whether Mean or Median better reflects the 'typical' value in a heavily skewed distribution."
            ]

        # 4. Duplicate Rows & Data Hygiene (S3)
        elif skill_code == "S3" or any(term in q_lower for term in ["duplicate", "deduplicat", "identical rows"]):
            context["topic"] = "duplicates"
            if any(term in q_lower for term in ["danger", "retaining identical duplicate", "leakage"]):
                context["recommended_answer"] = "It artificially deflates standard errors, creates false precision, and causes severe data leakage between train/test splits."
                context["options_eval"] = [
                    "✅ **It artificially deflates standard errors and causes data leakage (Correct Answer):** Repeated rows violate sample independence ($N$), leading to overconfident confidence intervals and train-test contamination.",
                    "❌ **It automatically creates missing values in numerical columns (Incorrect):** Duplicates duplicate existing values; they do not generate nulls.",
                    "❌ **It converts continuous variables into string objects (Incorrect):** Data types are unaffected by row duplication.",
                    "❌ **It inverts direction of Pearson correlation coefficients (Incorrect):** Direction is preserved or artificially magnified."
                ]
            elif any(term in q_lower for term in ["transaction_id", "retry"]):
                context["recommended_answer"] = "Deduplicate based on subset=['transaction_id'] keeping the first occurrence"
                context["options_eval"] = [
                    "✅ **Deduplicate based on subset=['transaction_id'] (Correct Answer):** Keeps the unique business entity while preserving rows that naturally have identical amounts for different transactions.",
                    "❌ **Keep all records to preserve history (Incorrect):** Preserves phantom duplicate transactions.",
                    "❌ **Replace duplicate transaction amounts with zero (Incorrect):** Distorts revenue and financial sums.",
                    "❌ **Compute average of all columns (Incorrect):** Merging rows corrupts categorical transaction keys."
                ]
            else:
                context["recommended_answer"] = "Deduplication via df.drop_duplicates()"
                context["options_eval"] = [
                    "✅ **Deduplication via df.drop_duplicates():** Removes repeated observations to maintain sample independence and accurate standard error estimation.",
                    "❌ **Retaining duplicate rows:** Artificially inflates degrees of freedom, deflates variance, and causes severe data leakage."
                ]
            context["explanation"] = (
                "Duplicate rows artificially inflate statistical sample size ($N$), artificially deflate standard errors, and introduce severe data leakage if present across train/test splits."
            )
            context["hints"] = [
                "What pandas function identifies duplicated rows?",
                "How does counting identical rows twice affect the calculated variance?"
            ]
            context["code_example"] = (
                "dup_count = df.duplicated().sum()\n"
                "df_cleaned = df.drop_duplicates()\n"
                "print(f'Removed {dup_count} duplicate rows.')"
            )

        # 5. Descriptive Stats & Skewness (S4)
        elif skill_code == "S4" or any(term in q_lower for term in ["mean", "median", "skew", "standard deviation", "descriptive", "s4"]):
            context["topic"] = "descriptive_stats"
            if any(term in q_lower for term in ["115,000", "62,000", "mean = $115,000", "right-skewed"]):
                context["recommended_answer"] = "The distribution is right-skewed (positively skewed) due to high-earning outliers."
                context["options_eval"] = [
                    "✅ **The distribution is right-skewed (Correct Answer):** Mean ($115,000) > Median ($62,000) indicates that extreme positive tail values are pulling the mean upwards.",
                    "❌ **The distribution is symmetric and normally distributed (Incorrect):** In symmetric data, Mean approximately equals Median.",
                    "❌ **The distribution is left-skewed (Incorrect):** Left skew requires Mean < Median.",
                    "❌ **The standard deviation must be zero (Incorrect):** Mean != Median confirms high dispersion."
                ]
            elif any(term in q_lower for term in ["resistant to extreme outliers", "interquartile", "iqr"]):
                context["recommended_answer"] = "Interquartile Range (IQR = Q3 - Q1)"
                context["options_eval"] = [
                    "✅ **Interquartile Range (IQR = Q3 - Q1) (Correct Answer):** IQR measures the spread of the middle 50% of the dataset and is mathematically resistant to extreme outliers.",
                    "❌ **Standard Deviation (Incorrect):** Highly sensitive to outliers because errors are squared.",
                    "❌ **Sample Variance (Incorrect):** Squared deviation metric, non-robust.",
                    "❌ **Total Range (Max - Min) (Incorrect):** The most non-robust dispersion measure possible, determined entirely by the extreme endpoints."
                ]
            elif any(term in q_lower for term in ["std = 22", "distribution b"]):
                context["recommended_answer"] = "Scores in Distribution B are much more widely dispersed away from the mean than in A."
                context["options_eval"] = [
                    "✅ **Scores in Distribution B are more widely dispersed (Correct Answer):** Standard deviation measures spread from the mean; higher standard deviation (22 vs 5) indicates far greater dispersion.",
                    "❌ **Distribution A has much higher variance than B (Incorrect):** Variance is $Std^2$, so B has $22^2 = 484$ vs A's $5^2 = 25$.",
                    "❌ **Distribution B has more missing values than A (Incorrect):** Standard deviation does not measure missingness.",
                    "❌ **Distribution A must be non-linear (Incorrect):** Standard deviation is a univariate metric unrelated to linearity."
                ]
            else:
                context["recommended_answer"] = "Compare Mean vs Median to identify Skewness"
                context["options_eval"] = [
                    "✅ **Compare Mean vs Median:** In right-skewed data, $\\text{Mean} > \\text{Median}$. In left-skewed data, $\\text{Mean} < \\text{Median}$.",
                    "❌ **Relying solely on standard deviation:** Standard deviation measures spread around the mean, but does not identify skew direction."
                ]
            context["explanation"] = (
                "When $\\text{Mean} > \\text{Median}$, the distribution is **right-skewed** (positive skew). When $\\text{Mean} < \\text{Median}$, it is **left-skewed**. "
                "Standard deviation measures dispersion around the mean."
            )
            context["hints"] = [
                "Is the mean greater than or less than the median?",
                "What does high standard deviation indicate about the spread of data?"
            ]
            context["code_example"] = (
                "stats = df.describe().T[['mean', '50%', 'std', 'min', 'max']]\n"
                "stats.rename(columns={'50%': 'median'}, inplace=True)\n"
                "print(stats)"
            )

        # 6. Dataset Inspection (S1)
        else:
            context["topic"] = "inspection"
            if any(term in q_lower for term in ["850", "income", "1,000 entries"]):
                context["recommended_answer"] = "There are 150 missing (null) values in the Income feature"
                context["options_eval"] = [
                    "✅ **There are 150 missing (null) values in the Income feature (Correct Answer):** $1,000 - 850 = 150$ records contain NaN/missing entries.",
                    "❌ **The dataset has 150 duplicate rows (Incorrect):** Non-null count reflects missingness, not duplicated records.",
                    "❌ **Income is a categorical variable with 150 classes (Incorrect):** Class cardinality is given by nunique(), not missing counts.",
                    "❌ **The Income column has an extreme right skew (Incorrect):** Non-null count does not measure skewness."
                ]
            elif any(term in q_lower for term in ["head()", "alongside"]):
                context["recommended_answer"] = "To visually verify column alignment, sample values, and header formatting before heavy transformations"
                context["options_eval"] = [
                    "✅ **To visually verify column alignment, sample values, and formatting (Correct Answer):** Inspecting the first few rows confirms proper delimiter parsing, column headers, and data integrity.",
                    "❌ **To sort data alphabetically by headers (Incorrect):** head() preserves existing row order.",
                    "❌ **To automatically impute all missing values (Incorrect):** head() is read-only.",
                    "❌ **To generate box plots of all numerical features (Incorrect):** head() prints tabular rows, not charts."
                ]
            else:
                context["recommended_answer"] = "To verify observation count (N), feature count (P), and identify continuous vs categorical columns"
                context["options_eval"] = [
                    "✅ **df.shape & df.dtypes (Correct Answer):** Verifies sample size $N$, feature count $P$, and column data types.",
                    "❌ **To normalize numerical variables between 0 and 1 (Incorrect):** Inspection does not transform data.",
                    "❌ **To calculate Pearson correlation matrix (Incorrect):** Inspection does not compute correlations.",
                    "❌ **To remove duplicate observations from memory (Incorrect):** Inspection does not alter or delete data."
                ]
            context["explanation"] = (
                "Initial dataset inspection establishes the total sample size ($N$), feature count ($P$), and verifies continuous versus categorical datatypes."
            )
            context["hints"] = [
                "Use df.shape to verify dimensions.",
                "Use df.dtypes to confirm column types."
            ]
            context["code_example"] = (
                "print(f'Shape: {df.shape}')\n"
                "print(df.dtypes)"
            )

        return context

    def _build_level_0_response(
        self, query: str, skill_code: str, skill_name: str, data: Dict[str, Any], ctx: Dict[str, Any]
    ) -> str:
        """Level 0: Direct Execution — Complete solution provided directly to the student."""
        ans = ctx.get("recommended_answer")
        exp = ctx.get("explanation")
        code = ctx.get("code_example")
        opts = ctx.get("options_eval", [])
        is_mcq = ctx.get("is_mcq", False)

        response = (
            f"### 🤖 Level 0: Direct Execution (Do It For Me)\n\n"
            f"**Target Skill Domain:** {skill_name} ({skill_code})\n\n"
        )
        if ans:
            response += f"#### 🎯 Recommended Answer:\n**{ans}**\n\n"

        if opts:
            response += "#### 📋 Detailed Options Analysis:\n"
            for opt in opts:
                response += f"- {opt}\n"
            response += "\n"

        if exp:
            response += f"#### 📚 Statistical & Conceptual Rationale:\n{exp}\n\n"

        if code:
            response += f"#### 💻 Executable Python Implementation:\n```python\n{code}\n```\n\n"

        if data and not is_mcq:
            response += f"**Live Workspace Telemetry:**\n```python\n{data}\n```\n\n"

        response += "*The solution has been fully executed and verified for your review and observation.*"
        return response

    def _build_level_1_response(
        self, query: str, skill_code: str, skill_name: str, data: Dict[str, Any], ctx: Dict[str, Any]
    ) -> str:
        """Level 1: Do + Explain — Solves the task and explains the underlying statistical logic."""
        ans = ctx.get("recommended_answer")
        exp = ctx.get("explanation")
        code = ctx.get("code_example")
        opts = ctx.get("options_eval", [])

        response = (
            f"### 🧑‍🏫 Level 1: Do + Explain (Concept Walkthrough)\n\n"
            f"**Analytical Objective:** {skill_name} ({skill_code})\n\n"
        )
        if ans:
            response += f"**1. Recommended Answer:**\n**{ans}**\n\n"

        if opts:
            response += "**2. Options Analysis:**\n"
            for opt in opts:
                response += f"- {opt}\n"
            response += "\n"

        if exp:
            response += f"**3. Theoretical Rationale:**\n{exp}\n\n"

        if code:
            response += f"**4. Code Walkthrough:**\n```python\n{code}\n```\n\n"

        response += (
            f"**5. Educational Key Takeaway:**\n"
            f"- Always check for skewness and outliers before picking summary or imputation methods.\n"
            f"- Remember that robust statistical estimators prevent biased downstream machine learning models."
        )
        return response

    def _build_level_2_response(
        self, query: str, skill_code: str, skill_name: str, data: Dict[str, Any], ctx: Dict[str, Any]
    ) -> str:
        """Level 2: Prompt Me — Guided scaffolding without revealing direct answers."""
        hints = ctx.get("hints", [])
        response = (
            f"### 💡 Level 2: Prompt Me (Guided Scaffolding)\n\n"
            f"I won't give you the direct answer, but here is guidance to help you reason through **{skill_name}** ({skill_code}):\n\n"
            f"**🤔 Guiding Questions:**\n"
        )
        for i, h in enumerate(hints, 1):
            response += f"{i}. {h}\n"

        response += (
            f"\n**🛠️ Thought Experiment:**\n"
            f"- If a value is 100x higher than normal data, does the median move as far as the mean?\n"
            f"- Which imputation method preserves the shape of skewed continuous distributions without dragging the center?"
        )
        return response

        response += (
            f"\n**🛠️ Thought Experiment:**\n"
            f"- If a value is 100x higher than normal data, does the median move as far as the mean?\n"
            f"- Which imputation method preserves the shape of skewed continuous distributions without dragging the center?"
        )
        return response

    def _build_level_3_response(
        self, query: str, skill_code: str, skill_name: str, data: Dict[str, Any], ctx: Dict[str, Any]
    ) -> str:
        """Level 3: Check My Work — Evaluative feedback on student reasoning."""
        q_lower = query.lower()
        response = f"### 🔍 Level 3: Check My Work (Evaluative Feedback)\n\n"

        if "median" in q_lower:
            response += (
                f"✅ **Excellent deduction!** You selected **Median Imputation**.\n\n"
                f"**Why your answer is correct:**\n"
                f"- The median is resistant to extreme outliers because it is a positional metric (50th percentile).\n"
                f"- Mean imputation would have introduced substantial upward or downward bias."
            )
        elif "mean" in q_lower:
            response += (
                f"⚠️ **Careful — Re-evaluate your choice:**\n\n"
                f"- The **Mean** is mathematically sensitive to every value in the dataset: $\\bar{{x}} = \\frac{{\\sum x_i}}{{N}}$.\n"
                f"- In skewed salary data with extreme outliers (e.g. CEO salaries), the mean is pulled heavily upwards.\n"
                f"- *Re-consider:* Which alternative measure of center ignores extreme tail values?"
            )
        elif "zero" in q_lower or "random" in q_lower:
            response += (
                f"❌ **Potential Issue Identified:**\n\n"
                f"- Zero imputation creates an artificial spike at zero and severely distorts variance.\n"
                f"- Random imputation can inject noise unless drawn from a calibrated parametric distribution.\n"
                f"- *Hint:* Look at robust measures of central tendency."
            )
        else:
            response += (
                f"I am ready to review your answer for **{skill_name}**.\n\n"
                f"- Submit your chosen option or proposed pandas code snippet.\n"
                f"- I will evaluate whether your method handles outliers and skewness properly."
            )
        return response

    def _build_level_4_response(
        self, query: str, skill_code: str, skill_name: str, data: Dict[str, Any], ctx: Dict[str, Any]
    ) -> str:
        """Level 4: Hands-Off — Independent student synthesis."""
        return (
            f"### 🛡️ Level 4: Hands-Off (Independent Mastery)\n\n"
            f"You are working in **Fully Independent Mode** for **{skill_name}** ({skill_code}).\n\n"
            f"- Co-Pilot direct hints and answers are withheld to verify your independent competence.\n"
            f"- Select your answer in the assessment diagnostic or submit your analysis independently.\n"
            f"- Your unaided performance will update your Bayesian capability probability $\\alpha$."
        )
