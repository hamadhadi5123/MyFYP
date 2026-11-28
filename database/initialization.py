"""
Database initialization and seed script for DataMind.
Executes schema.sql and seeds initial skills (S1 to S6) and sample tasks.
"""

import sqlite3
from pathlib import Path
import config
from database.connection import get_db_connection
from database.schema import initialize_schema


DEFAULT_SKILLS = [
    ("S1", "Dataset Inspection", "Data Understanding", "Inspecting dataset dimensions, schema, column data types, and head/tail records."),
    ("S2", "Missing Value Analysis", "Data Cleaning", "Identifying missing values, calculating percentage nulls, and selecting appropriate handling strategy (deletion vs imputation)."),
    ("S3", "Duplicate Detection", "Data Cleaning", "Detecting duplicate rows and understanding deduplication impact on statistical validity."),
    ("S4", "Descriptive Statistics", "Statistical Analysis", "Calculating and interpreting central tendency (mean, median, mode) and dispersion (std dev, IQR, quartiles)."),
    ("S5", "Data Visualization", "Exploratory Analysis", "Selecting and generating appropriate Plotly visual charts (bar, histogram, box, scatter) matching variable types."),
    ("S6", "Correlation Interpretation", "Advanced Analytics", "Computing Pearson correlation matrix and interpreting linear relationships without claiming causation.")
]

DEFAULT_TASKS = [
    (
        "S2",
        "Missing Value Identification & Strategy",
        "Identify all columns containing missing values in the student performance dataset, compute null percentages, and propose the best imputation method.",
        "analysis",
        0.5,
        '{"missing_columns": ["Age", "Marks"], "total_missing": 2, "recommended_handling": {"Age": "mean", "Marks": "median"}}'
    ),
    (
        "S4",
        "Salary & Age Central Tendency",
        "Calculate mean, median, and standard deviation for the numerical columns and explain any skewness.",
        "analysis",
        0.6,
        '{"skewness_check": "Compare mean vs median"}'
    ),
    (
        "S5",
        "Distribution & Outlier Visualization",
        "Create a box plot and histogram for the target continuous variable to detect anomalies.",
        "visualization",
        0.5,
        '{"chart_type": "box"}'
    )
]


from typing import Optional, Union


def init_database(db_path: Optional[Union[str, Path, sqlite3.Connection]] = None) -> None:
    """Initialize database tables, indexes, and seed skills & tasks."""
    if isinstance(db_path, sqlite3.Connection):
        conn = db_path
        should_close = False
    else:
        conn = get_db_connection(db_path)
        should_close = True
    try:
        initialize_schema(conn)

        with conn:
            cursor = conn.cursor()
            # Seed S1 to S6
            for code, name, cat, desc in DEFAULT_SKILLS:
                cursor.execute(
                    """
                    INSERT INTO skills (skill_code, skill_name, category, description)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(skill_code) DO UPDATE SET
                        skill_name=excluded.skill_name,
                        category=excluded.category,
                        description=excluded.description
                    """,
                    (code, name, cat, desc)
                )

            # Seed default tasks
            for code, title, desc, ttype, diff, truth in DEFAULT_TASKS:
                cursor.execute("SELECT id FROM skills WHERE skill_code = ?", (code,))
                row = cursor.fetchone()
                if row:
                    skill_id = row["id"]
                    cursor.execute(
                        """
                        INSERT OR IGNORE INTO tasks (skill_id, title, description, task_type, difficulty, ground_truth)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (skill_id, title, desc, ttype, diff, truth)
                    )
    finally:
        if should_close:
            conn.close()


def initialize_database(db_path: Optional[Union[str, Path]] = None) -> None:
    """Alias for init_database."""
    init_database(db_path)


if __name__ == "__main__":
    init_database()
    print("Database initialized and seeded successfully.")
