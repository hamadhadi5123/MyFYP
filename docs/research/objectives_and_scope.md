# Project Objectives and Scope

## 1. Project Objectives
1. **Dataset Understanding**: Assist students in uploading, inspecting, and understanding tabular datasets (CSV and Excel formats).
2. **Data Quality Identification**: Detect missing values, duplicate records, and invalid data types automatically to prompt student awareness.
3. **Statistical Literacy**: Explain fundamental statistical indicators (mean, median, mode, variance, standard deviation, interquartile range, correlation) in intuitive terms.
4. **Interactive Data Visualization**: Generate clear visual representations (bar charts, histograms, scatter plots, box plots, correlation heatmaps) embedded natively in the desktop application.
5. **Adaptive Educational Guidance**: Provide an embedded AI Tutor that explains concepts without short-circuiting the student's cognitive effort.
6. **Autonomy Dial Regulation**: Empower the student to dynamically regulate AI assistance across three pedagogical tiers:
   - **Level 1 (Independent)**: High-level hints and reflective questions.
   - **Level 2 (Guided)**: Step-by-step conceptual hints and guided clues.
   - **Level 3 (Detailed)**: Comprehensive conceptual explanations and step-by-step breakdowns.
7. **Learning Progress Tracking**: Track completed analytical tasks, activities, and exploratory queries over time.

## 2. Project Scope

### In-Scope
- Native Windows 10/11 desktop application developed in Python 3.11 with PySide6 (Qt).
- Local secure SQLite database storing user profiles, dataset metadata, chat sessions, and progress.
- Clean separation of UI components, core services, database repositories, and future AI orchestration.
- Tabular dataset upload (CSV, XLSX, XLS) with schema inspection, preview, and descriptive metrics.
- Matplotlib visualizations rendered inside the PySide6 canvas.
- Secure authentication with salted PBKDF2-HMAC-SHA256 password hashing.
- Light and Dark theme toggling with persistent user preference storage.
- Isolated Docker Compose setup for reproducible backend and repository testing.

### Out-of-Scope (Boundaries)
- General-purpose multi-modal conversational chatbot.
- Tutoring for unrelated programming domains (e.g., web frontend frameworks, mobile OS development).
- Advanced automated causal modeling, distributed computing, or cloud-scale Big Data pipelines.
- Blind trust in raw LLM statistical calculations (all numbers are computed deterministically via Pandas/NumPy).
