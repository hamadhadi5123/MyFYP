# Functional Requirements Specification (FRS)

## 1. User Management & Authentication (FR-01 to FR-06)
- **FR-01: User Registration**: The system shall permit new users to create an account by providing Full Name, Email, and Password with confirmation.
- **FR-02: Input Validation**: The system shall validate email syntax, ensure required fields are not empty, and enforce password complexity (minimum 8 characters with at least one uppercase letter, one lowercase letter, and one numeric digit).
- **FR-03: Secure Credential Storage**: Passwords must be hashed using PBKDF2-HMAC-SHA256 with 600,000 iterations and a cryptographically secure 32-byte per-user salt. Plaintext passwords must never be stored.
- **FR-04: User Authentication**: The system shall verify credentials against stored hashes and authenticate valid users.
- **FR-05: User Session Management**: The system shall maintain an active in-memory user session upon login, identify the current user across screens, and clear the session completely on logout.
- **FR-06: Default Preferences**: Upon registration, the system shall initialize user preferences in the database (Default Theme: Dark, Default Autonomy Level: 2).

## 2. Desktop Interface & Navigation (FR-07 to FR-11)
- **FR-07: Window Management**: The application shall present a responsive Windows desktop window with minimum dimensions 1100x700, supporting standard window states (maximize, minimize, restore, resize).
- **FR-08: Sidebar Navigation**: The application shall provide persistent sidebar navigation to switch between all core views: Dashboard, Datasets, Analysis, Visualizations, AI Tutor, Learning, and Settings.
- **FR-09: Route Protection**: Protected application screens shall be inaccessible without an active authenticated user session.
- **FR-10: Theme Switching**: The system shall provide instant theme switching between Dark Theme and Light Theme, persisting the selection immediately to the database.
- **FR-11: State Persistence**: User settings (theme, autonomy dial preference) shall be restored upon subsequent application launches.

## 3. Dataset Management (FR-12 to FR-15)
- **FR-12: Dataset Upload**: Users shall be able to upload tabular data files in `.csv`, `.xlsx`, and `.xls` formats.
- **FR-13: Dataset Metadata Storage**: The system shall store uploaded dataset metadata (file name, original name, path, row count, column count, upload timestamp) in the SQLite database associated with the active `user_id`.
- **FR-14: Dataset Ownership Isolation**: Users shall only view and interact with datasets uploaded under their own account.
- **FR-15: Dataset Preview**: The system shall present an interactive tabular preview displaying column headers, data types, sample rows, and dimensions.

## 4. Statistical Analysis & Visualizations (FR-16 to FR-19)
- **FR-16: Automated Data Quality Inspection**: The system shall calculate missing value counts per column, duplicate row counts, and data type summaries.
- **FR-17: Descriptive Statistics**: The system shall compute central tendency (mean, median, mode) and dispersion (standard deviation, min, max, quartiles) for numeric attributes.
- **FR-18: Visualization Engine**: The system shall render embedded charts (bar chart, histogram, scatter plot, box plot, correlation matrix) based on selected columns.
- **FR-19: Visualization Export**: The system shall allow users to export generated charts as PNG or PDF files.

## 5. AI Tutor & Autonomy Dial (FR-20 to FR-23)
- **FR-20: Autonomy Dial Controls**: The system shall provide an interactive Autonomy Dial with three distinct levels (1: Independent, 2: Guided, 3: Detailed).
- **FR-21: Conversation Tracking**: The system shall persist conversation sessions and messages linked to the active user and selected dataset.
- **FR-22: Context-Aware Dialogue**: The AI Tutor interface shall display the current dataset context, active autonomy level badge, and chat history.
- **FR-23: Safe Degradation**: If an AI service is not configured or offline, the interface shall clearly inform the user with actionable instructions rather than crashing.

## 6. Learning Progress & Activity Log (FR-24 to FR-25)
- **FR-24: Activity Recording**: Analytical actions, dataset uploads, and completed educational exercises shall be logged in the `learning_progress` table.
- **FR-25: Learning Overview**: The application shall display visual summaries of completed activities, analysis runs, and dataset interactions.
