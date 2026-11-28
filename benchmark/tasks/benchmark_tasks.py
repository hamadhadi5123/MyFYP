"""
Benchmark Tasks Suite for DataMind.
Contains 40 verified analytical tasks across the 6 canonical analytical skills
with explicit ground-truth outputs, difficulty ratings, and evaluation rubrics.
"""

from typing import Dict, Any, List


BENCHMARK_TASKS: List[Dict[str, Any]] = [
    # -------------------------------------------------------------
    # S1: Dataset Inspection (5 tasks + 2 variants = 7 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S1-01",
        "skill_code": "S1",
        "title": "Row Count Inspection",
        "difficulty": 1,
        "question": "What is the total number of rows in the student benchmark dataset?",
        "expected": 10,
        "rubric": "Exact integer match: len(df)"
    },
    {
        "id": "BM-S1-02",
        "skill_code": "S1",
        "title": "Column Count Inspection",
        "difficulty": 1,
        "question": "What is the total number of columns in the student benchmark dataset?",
        "expected": 6,
        "rubric": "Exact integer match: len(df.columns)"
    },
    {
        "id": "BM-S1-03",
        "skill_code": "S1",
        "title": "Numeric Column Count",
        "difficulty": 1,
        "question": "How many columns in the student dataset have numeric data types?",
        "expected": 5,  # StudentID, Age, Score, HoursStudied, Passed
        "rubric": "Exact integer match: len(df.select_dtypes(include='number').columns)"
    },
    {
        "id": "BM-S1-04",
        "skill_code": "S1",
        "title": "Target Variable Data Type",
        "difficulty": 2,
        "question": "Is the Score column continuous (float) or discrete (integer)?",
        "expected": "float",
        "rubric": "String match: float"
    },
    {
        "id": "BM-S1-05",
        "skill_code": "S1",
        "title": "Head Record Verification",
        "difficulty": 1,
        "question": "What is the Name of the student in the first row?",
        "expected": "Alice",
        "rubric": "Case-insensitive string match"
    },
    {
        "id": "BM-S1-06",
        "skill_code": "S1",
        "title": "Salary Dataset Dimensions",
        "difficulty": 1,
        "question": "What are the dimensions (rows, cols) of the salary dataset?",
        "expected": (10, 5),
        "rubric": "Tuple match: df.shape"
    },
    {
        "id": "BM-S1-07",
        "skill_code": "S1",
        "title": "Categorical Columns Identification",
        "difficulty": 2,
        "question": "Name the categorical column in the salary dataset.",
        "expected": "Department",
        "rubric": "Case-insensitive string match"
    },

    # -------------------------------------------------------------
    # S2: Missing Value Analysis (5 tasks + 2 variants = 7 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S2-01",
        "skill_code": "S2",
        "title": "Missing Values Count in Age",
        "difficulty": 1,
        "question": "How many missing values are present in the Age column?",
        "expected": 2,
        "rubric": "Exact integer count: df['Age'].isna().sum()"
    },
    {
        "id": "BM-S2-02",
        "skill_code": "S2",
        "title": "Missing Values Count in Score",
        "difficulty": 1,
        "question": "How many missing values are present in the Score column?",
        "expected": 1,
        "rubric": "Exact integer count: df['Score'].isna().sum()"
    },
    {
        "id": "BM-S2-03",
        "skill_code": "S2",
        "title": "Total Null Cells Count",
        "difficulty": 1,
        "question": "What is the total count of null cells in the student dataset?",
        "expected": 3,
        "rubric": "Exact integer match: df.isna().sum().sum()"
    },
    {
        "id": "BM-S2-04",
        "skill_code": "S2",
        "title": "Percentage Missing in Age",
        "difficulty": 2,
        "question": "What percentage of Age records are missing?",
        "expected": 20.0,
        "rubric": "Float tolerance within 0.1%: (2/10)*100"
    },
    {
        "id": "BM-S2-05",
        "skill_code": "S2",
        "title": "Appropriate Imputation for Skewed Target",
        "difficulty": 2,
        "question": "For skewed numerical distributions with outliers, is Mean or Median the robust imputation?",
        "expected": "median",
        "rubric": "Case-insensitive match: median"
    },
    {
        "id": "BM-S2-06",
        "skill_code": "S2",
        "title": "Zero Missing Values Check",
        "difficulty": 1,
        "question": "Does the salary dataset contain any missing values?",
        "expected": False,
        "rubric": "Boolean match: df.isna().any().any()"
    },
    {
        "id": "BM-S2-07",
        "skill_code": "S2",
        "title": "Handling Small Sample Missingness",
        "difficulty": 3,
        "question": "Why is row deletion problematic when sample size is small (e.g. N=10)?",
        "expected": "power",
        "rubric": "Rubric: mentions statistical power, sample loss, or bias"
    },

    # -------------------------------------------------------------
    # S3: Duplicate Detection (5 tasks + 1 variant = 6 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S3-01",
        "skill_code": "S3",
        "title": "Duplicate Rows Count",
        "difficulty": 1,
        "question": "How many duplicate rows exist in the student dataset?",
        "expected": 1,
        "rubric": "Exact integer count: df.duplicated().sum()"
    },
    {
        "id": "BM-S3-02",
        "skill_code": "S3",
        "title": "Identify Duplicate Student ID",
        "difficulty": 1,
        "question": "Which StudentID is duplicated in the student dataset?",
        "expected": 108,
        "rubric": "Exact integer match: 108"
    },
    {
        "id": "BM-S3-03",
        "skill_code": "S3",
        "title": "Cleaned Row Count after Deduplication",
        "difficulty": 2,
        "question": "What is the row count after executing df.drop_duplicates()?",
        "expected": 9,
        "rubric": "Exact integer match: 9"
    },
    {
        "id": "BM-S3-04",
        "skill_code": "S3",
        "title": "Salary Dataset Duplicate Check",
        "difficulty": 1,
        "question": "How many duplicate rows are in the salary dataset?",
        "expected": 0,
        "rubric": "Exact integer match: 0"
    },
    {
        "id": "BM-S3-05",
        "skill_code": "S3",
        "title": "Deduplication Method Syntax",
        "difficulty": 2,
        "question": "Which pandas function removes duplicate rows?",
        "expected": "drop_duplicates",
        "rubric": "Sub-string match: drop_duplicates"
    },
    {
        "id": "BM-S3-06",
        "skill_code": "S3",
        "title": "Impact of Duplicates on Variance",
        "difficulty": 3,
        "question": "Does unaddressed record duplication falsely deflate standard error?",
        "expected": True,
        "rubric": "Boolean match: True (pseudoreplication artificially deflates standard error)"
    },

    # -------------------------------------------------------------
    # S4: Descriptive Statistics (5 tasks + 2 variants = 7 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S4-01",
        "skill_code": "S4",
        "title": "Mean Study Hours",
        "difficulty": 1,
        "question": "What is the mean of HoursStudied in the student dataset?",
        "expected": 13.8,
        "rubric": "Float tolerance within 0.1: sum(hours)/10 = 13.8"
    },
    {
        "id": "BM-S4-02",
        "skill_code": "S4",
        "title": "Salary Mean vs Median Skewness",
        "difficulty": 2,
        "question": "Is Salary mean substantially greater than median in the salary dataset?",
        "expected": True,
        "rubric": "Boolean match: True (Executive salary creates strong right skew)"
    },
    {
        "id": "BM-S4-03",
        "skill_code": "S4",
        "title": "Salary Median Value",
        "difficulty": 2,
        "question": "What is the median salary in the salary dataset?",
        "expected": 54000.0,
        "rubric": "Float tolerance within 100.0"
    },
    {
        "id": "BM-S4-04",
        "skill_code": "S4",
        "title": "Salary Distribution Shape",
        "difficulty": 2,
        "question": "What is the distribution shape of Salary (Symmetric, Right Skewed, Left Skewed)?",
        "expected": "right skewed",
        "rubric": "Case-insensitive string match: right"
    },
    {
        "id": "BM-S4-05",
        "skill_code": "S4",
        "title": "Standard Deviation Concept",
        "difficulty": 2,
        "question": "What does standard deviation measure: central tendency or dispersion?",
        "expected": "dispersion",
        "rubric": "Case-insensitive match: dispersion"
    },
    {
        "id": "BM-S4-06",
        "skill_code": "S4",
        "title": "Experience Years Range",
        "difficulty": 1,
        "question": "What is the range (max - min) of ExperienceYears in the salary dataset?",
        "expected": 19,  # 20 - 1
        "rubric": "Exact integer match: 19"
    },
    {
        "id": "BM-S4-07",
        "skill_code": "S4",
        "title": "Interquartile Range Robustness",
        "difficulty": 3,
        "question": "Is Interquartile Range (IQR) resistant to extreme outliers?",
        "expected": True,
        "rubric": "Boolean match: True"
    },

    # -------------------------------------------------------------
    # S5: Data Visualization (5 tasks + 1 variant = 6 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S5-01",
        "skill_code": "S5",
        "title": "Continuous Variable Distribution Chart",
        "difficulty": 1,
        "question": "Which chart type is best for visualizing continuous variable distribution (e.g. Score)?",
        "expected": "histogram",
        "rubric": "Case-insensitive match: histogram or box"
    },
    {
        "id": "BM-S5-02",
        "skill_code": "S5",
        "title": "Two Numeric Variables Relationship Chart",
        "difficulty": 1,
        "question": "Which chart type illustrates relationship between HoursStudied and Score?",
        "expected": "scatter",
        "rubric": "Case-insensitive match: scatter"
    },
    {
        "id": "BM-S5-03",
        "skill_code": "S5",
        "title": "Categorical Frequency Chart",
        "difficulty": 1,
        "question": "Which chart type displays counts of employees across Departments?",
        "expected": "bar",
        "rubric": "Case-insensitive match: bar"
    },
    {
        "id": "BM-S5-04",
        "skill_code": "S5",
        "title": "Outlier Detection Chart",
        "difficulty": 2,
        "question": "Which standard statistical chart visually displays quartiles and whisker outliers?",
        "expected": "box",
        "rubric": "Case-insensitive match: box"
    },
    {
        "id": "BM-S5-05",
        "skill_code": "S5",
        "title": "Pie Chart Anti-Pattern",
        "difficulty": 2,
        "question": "Why are pie charts discouraged when comparing many categories (>7)?",
        "expected": "angle",
        "rubric": "Rubric: mentions angle perception, readability, or clutter"
    },
    {
        "id": "BM-S5-06",
        "skill_code": "S5",
        "title": "Plotly Express Scatter Function",
        "difficulty": 2,
        "question": "In plotly.express (px), what function creates a scatter plot?",
        "expected": "scatter",
        "rubric": "Sub-string match: scatter"
    },

    # -------------------------------------------------------------
    # S6: Correlation Interpretation (5 tasks + 2 variants = 7 tasks)
    # -------------------------------------------------------------
    {
        "id": "BM-S6-01",
        "skill_code": "S6",
        "title": "Pearson Correlation Range",
        "difficulty": 1,
        "question": "What is the theoretical numerical range of Pearson correlation coefficient r?",
        "expected": (-1.0, 1.0),
        "rubric": "Range match: [-1, 1]"
    },
    {
        "id": "BM-S6-02",
        "skill_code": "S6",
        "title": "Correlation vs Causation Fallacy",
        "difficulty": 2,
        "question": "Does a correlation of r = 0.95 between two variables prove that X causes Y?",
        "expected": False,
        "rubric": "Boolean match: False (Correlation does not imply causation)"
    },
    {
        "id": "BM-S6-03",
        "skill_code": "S6",
        "title": "HoursStudied and Score Direction",
        "difficulty": 2,
        "question": "What is the direction of linear association between HoursStudied and Score (Positive or Negative)?",
        "expected": "positive",
        "rubric": "Case-insensitive match: positive"
    },
    {
        "id": "BM-S6-04",
        "skill_code": "S6",
        "title": "Non-Linear Relationship Limitation",
        "difficulty": 3,
        "question": "Can a Pearson correlation of r = 0 miss strong non-linear relationships (e.g. U-shaped)?",
        "expected": True,
        "rubric": "Boolean match: True"
    },
    {
        "id": "BM-S6-05",
        "skill_code": "S6",
        "title": "Spurious Correlation Confounder",
        "difficulty": 3,
        "question": "What is the term for a third hidden variable that causes two unrelated variables to correlate?",
        "expected": "confounding",
        "rubric": "Rubric: mentions confounder, lurking variable, or spurious"
    },
    {
        "id": "BM-S6-06",
        "skill_code": "S6",
        "title": "Correlation Matrix Diagonal Values",
        "difficulty": 1,
        "question": "What is the value along the main diagonal of any correlation matrix?",
        "expected": 1.0,
        "rubric": "Float match: 1.0"
    },
    {
        "id": "BM-S6-07",
        "skill_code": "S6",
        "title": "Effect of Severe Outlier on Pearson r",
        "difficulty": 3,
        "question": "Can a single extreme outlier heavily distort the Pearson correlation coefficient?",
        "expected": True,
        "rubric": "Boolean match: True"
    }
]


def get_all_benchmark_tasks() -> List[Dict[str, Any]]:
    """Return the complete set of 40 verified benchmark tasks."""
    return BENCHMARK_TASKS


def get_tasks_by_skill(skill_code: str) -> List[Dict[str, Any]]:
    """Filter benchmark tasks by skill domain."""
    return [t for t in BENCHMARK_TASKS if t["skill_code"].upper() == skill_code.upper()]
