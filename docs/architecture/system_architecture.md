# System Architecture Specification

## 1. Architectural Overview
DataMind is structured as a layered, modular desktop application following modern software engineering patterns. The architecture enforces a clean separation of concerns among the Presentation Layer (PySide6), the Application/Service Layer, the Domain Computation Engine (Pandas, NumPy, Scikit-learn), the Persistence Layer (SQLite), and the External AI Adapter.

```
+-------------------------------------------------------------------------+
|                          STUDENT USER INTERACTION                       |
+-------------------------------------------------------------------------+
                                   |
                                   v
+-------------------------------------------------------------------------+
|                       PRESENTATION LAYER (PySide6)                      |
|  - Windows: LoginWindow, SignupWindow, MainWindow                       |
|  - Pages: Dashboard, Datasets, Analysis, Visualizations, AI Tutor, ...  |
|  - Components: Sidebar, Navbar, StatCards, AutonomyDialWidget           |
|  - Styling: Light.qss & Dark.qss (QStyleSheet Dynamic Injection)        |
+-------------------------------------------------------------------------+
                                   |
                                   v
+-------------------------------------------------------------------------+
|                       APPLICATION & SERVICES LAYER                      |
|  - AuthService (Authentication & Salted Hashing)                        |
|  - UserSession (In-Memory State & Current User Context)                 |
|  - InputValidators (Regex, Length, Password Strength)                   |
|  - AnalysisEngine (Pandas / NumPy Summary Statistics)                   |
|  - VisualizationService (Matplotlib Canvas Rendering)                   |
+-------------------------------------------------------------------------+
                    |                                 |
                    v                                 v
+------------------------------------+   +--------------------------------+
|       PERSISTENCE LAYER (SQLite)   |   |      AI ADAPTER & ORCHESTRATION|
|  - connection.py (PRAGMA foreign)  |   |  - Autonomy Prompt Scaffolder  |
|  - schema.py (DDL & Migrations)    |   |  - Cloud LLM Interface (API)   |
|  - Repositories: User, Dataset,    |   |  - Context Payload Builder     |
|    Settings, Conversation          |   +--------------------------------+
+------------------------------------+
                    |
                    v
+-------------------------------------------------------------------------+
|                  STORAGE (Local Filesystem & SQLite DB)                 |
|  - data/datamind.db                                                     |
|  - data/uploads/*.csv, *.xlsx                                           |
|  - exports/*.png, *.pdf                                                 |
+-------------------------------------------------------------------------+
```

## 2. Layer Descriptions

### 2.1 Presentation Layer (`ui/`)
- Built exclusively with **PySide6** (Qt for Python).
- Uses a `QStackedWidget` managed by `MainWindow` to seamlessly switch between pages without instantiating and destroying entire windows.
- Decoupled from direct SQL queries: all UI components invoke `core/` services or `database/` repositories.

### 2.2 Core Logic & Services (`core/`)
- **`validators.py`**: Pure utility functions verifying email formatting, non-empty fields, and password complexity.
- **`auth_service.py`**: Business logic for registering users, computing PBKDF2 hashes, authenticating logins, and dispatching session tokens.
- **`session.py`**: Singleton-style thread-safe user session maintaining the authenticated user's ID, name, email, and active dataset context.

### 2.3 Data Processing & Persistence (`database/`)
- Implements the Repository Pattern:
  - `user_repository.py`: CRUD operations for user accounts.
  - `settings_repository.py`: Retrieval and updating of theme and autonomy dial settings.
  - `dataset_repository.py`: Dataset metadata and file pointer management.
- Guarantees transactional consistency, parameter binding (`?`), and foreign key enforcement.

### 2.4 AI Orchestration (`ai/`)
- Formulates prompts tailored to the student's selected **Autonomy Dial** tier.
- Level 1 prompts: instruct the model to provide hints and guiding Socratic questions.
- Level 2 prompts: instruct the model to provide step-by-step conceptual hints.
- Level 3 prompts: instruct the model to provide detailed explanations and examples.
- Passes calculated deterministic summaries (Pandas) rather than raw arbitrary text to prevent hallucinated numbers.
