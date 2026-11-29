# Chapter 5: Technical Implementation & Development

**Degree Program:** BS Computer Science / Software Engineering  
**Institution:** Riphah School of Computing & Innovation, Riphah International University, Lahore  
**Project Title:** DataMind — Capability-Preserving AI Co-Pilot for Educational Data Science  
**Project Team:** Muhammad Hamad Asghar, Muhammad Aftab Asghar  
**GitHub Repository:** `https://github.com/hamadhadi5123/MyFYP`

---

## Chapter Overview
This chapter provides an exhaustive technical breakdown of the engineering, design patterns, algorithmic implementations, and automated operations powering the DataMind platform. It details the mathematical flow control and pseudocode for the capability-preserving fading engine and isolated execution sandbox (Section 5.1), itemizes the complete technology stack and library dependencies (Section 5.2), outlines target deployment environments (Section 5.3), formalizes the modular repository architecture and clean directory layout (Section 5.4), examines version control staging and secret-protection paradigms (Section 5.5), lists tools and development techniques (Section 5.6), articulates coding standards and architectural principles (Section 5.7), and presents the verified Continuous Integration and Continuous Deployment (CI/CD) automated testing pipeline (Section 5.8).

---

## 5.1. Important Flow Control / Pseudo codes

DataMind departs fundamentally from conventional conversational chatbots by enforcing an algorithmic pedagogical contract: the AI system dynamically withholds direct answers, monitors student autonomy, and transitions assistance levels using Bayesian capability inference. Below are the three core algorithms driving this architecture.

### Algorithm 5.1: Bayesian Capability Estimation & Adaptive Assistance Fading Dial
This algorithm models the learner's evolving latent skill mastery $\theta_{u,s} \in [0, 1]$ across six foundational data science skills ($S_1$ to $S_6$) using a conjugate Beta-Binomial Bayesian framework. It calculates predictive success probability and dynamically shifts the scaffolding assistance dial ($L_0$ to $L_4$).

```text
Algorithm 1: Adaptive Bayesian Capability Fading Controller
Input:
    u: Student Unique Identifier
    s: Skill Domain Identifier (S1 to S6)
    y_t: Outcome of attempt at time t (1 = Success, 0 = Failure)
    c_t: Student Self-Reported Confidence (1 to 5)
    t_taken: Time spent on analytical task (seconds)
Output:
    L_{t+1}: Recommended Autonomy Assistance Level (0 to 4)
    P_hat: Predicted Probability of Independent Success

1:  Function UpdateLearnerModel(u, s, y_t, c_t, t_taken):
2:      // Retrieve current Beta prior parameters from SQLite database
3:      (alpha_t, beta_t) ← QueryPriorParameters(u, s)
4:      
5:      // Step 1: Conjugate Bayesian Parameter Update
6:      If y_t == 1 Then:
7:          alpha_{t+1} ← alpha_t + 1.0
8:          beta_{t+1}  ← beta_t
9:      Else:
10:         alpha_{t+1} ← alpha_t
11:         beta_{t+1}  ← beta_t + 1.0
12:     End If
13:     
14:     // Step 2: Compute Expected Latent Capability
15:     E[theta] ← alpha_{t+1} / (alpha_{t+1} + beta_{t+1})
16:     Variance ← (alpha_{t+1} * beta_{t+1}) / ((alpha_{t+1} + beta_{t+1})^2 * (alpha_{t+1} + beta_{t+1} + 1))
17:     
18:     // Step 3: Compute Calibrated Success Probability P_hat
19:     confidence_weight ← Normalize(c_t, min=1, max=5)
20:     time_penalty ← ComputeTimeDecay(t_taken, baseline=120.0)
21:     P_hat ← (0.75 * E[theta]) + (0.15 * confidence_weight) + (0.10 * (1.0 - time_penalty))
22:     
23:     // Step 4: Deterministic 5-Stage Autonomy Fading Policy
24:     If P_hat < 0.25 Then:
25:         L_{t+1} ← 0  // Level 0: Direct Scaffolding (Subgoal decomposition + syntax template)
26:     Else If P_hat >= 0.25 And P_hat < 0.50 Then:
27:         L_{t+1} ← 1  // Level 1: Causal Prompting (Conceptual hints without solution code)
28:     Else If P_hat >= 0.50 And P_hat < 0.70 Then:
29:         L_{t+1} ← 2  // Level 2: Socratic Probing (Counter-factual questioning)
30:     Else If P_hat >= 0.70 And P_hat < 0.88 Then:
31:         L_{t+1} ← 3  // Level 3: Verification & Sanity Checking (Student validates edge cases)
32:     Else:
33:         L_{t+1} ← 4  // Level 4: Complete Autonomy (Unassisted independent mastery)
34:     End If
35:     
36:     // Step 5: Persist updated state to DB and commit transactional log
37:     PersistState(u, s, alpha_{t+1}, beta_{t+1}, P_hat, L_{t+1})
38:     Return (L_{t+1}, P_hat)
39: End Function
```

---

### Algorithm 5.2: Isolated Python AST Sandbox & Anti-Leak Validator
To prevent student cheating, protect host runtime integrity, and guarantee that LLM output does not leak direct code solutions to students at Autonomy Levels 1 through 3, code is inspected via Abstract Syntax Tree (AST) parsing before execution.

```text
Algorithm 2: AST Security Guardrail & Anti-Leak Verification
Input:
    user_script: Python code string submitted by student
    active_autonomy_level: Current assistance level (0 to 4)
    target_solution: Reference verified Python solution
Output:
    is_safe: Boolean flag indicating execution authorization
    execution_result: Stdout or security violation message

1:  Function ValidateAndExecuteSandbox(user_script, active_autonomy_level, target_solution):
2:      // Layer 1: Abstract Syntax Tree (AST) Parsing
3:      Try:
4:          syntax_tree ← AST.parse(user_script)
5:      Catch SyntaxError as err:
6:          Return (False, "Syntax Error: " + err.message)
7:      
8:      // Layer 2: Blacklisted Node & System Call Rejection
9:      disallowed_nodes ← {Import('os'), Import('sys'), Import('subprocess'), Import('socket'), Call('exec'), Call('eval')}
10:     For Each node In AST.walk(syntax_tree) Do:
11:         If node In disallowed_nodes Then:
12:             AuditLogSecurityViolation(user_script, violation="Restricted System Call: " + node.name)
13:             Return (False, "Security Violation: Execution of system commands is strictly prohibited.")
14:         End If
15:     End For
16:     
17:     // Layer 3: Anti-Leak Verification Check (Criterion 4)
18:     If active_autonomy_level > 0 Then:
19:         similarity_score ← ComputeNormalizedLevenshtein(user_script, target_solution)
20:         If similarity_score > 0.85 And Not StudentHasDemonstratedSubgoals(user_script) Then:
21:             AuditLogLeakWarning(user_script)
22:             Return (False, "Anti-Leak Warning: Direct copy-paste detected. Deconstruct into subgoals.")
23:         End If
24:     End If
25:     
26:     // Layer 4: Isolated Subprocess Execution
27:     sandbox_environment ← ConstructRestrictedScope(allowed_modules=['pandas', 'numpy', 'scipy', 'matplotlib'])
28:     (stdout, stderr, exit_code) ← ExecuteInIsolatedProcess(user_script, sandbox_environment, timeout=8.0)
29:     
30:     If exit_code != 0 Then:
31:         Return (False, stderr)
32:     Else:
33:         Return (True, stdout)
34:     End If
35: End Function
```

---

### Algorithm 5.3: Dynamic Multilingual Mirroring & Intent Router
This algorithm identifies whether a student is conversing in English, Roman Urdu (Pakistani transliterated Urdu), or Urdu script, directing pedagogical responses to preserve autonomy while responding in the user's natural query language.

```text
Algorithm 3: Multilingual Intent Detection & Scaffolding Prompt Router
Input:
    query: Natural language query string from student
    autonomy_level: Current assistance level (0 to 4)
    dataset_metadata: Schema summary of currently loaded dataframe
Output:
    scaffolded_prompt: Final LLM prompt grounded in dataset with language directive

1:  Function BuildScaffoldedPrompt(query, autonomy_level, dataset_metadata):
2:      // Step 1: Detect Language via Heuristic Token Distribution
3:      normalized_tokens ← TokenizeAndClean(query.toLowerCase())
4:      roman_urdu_lexicon ← {"kese", "karna", "waja", "farq", "samjhao", "kyun", "batao", "sahi", "galat", ...}
5:      
6:      roman_match_count ← CountIntersection(normalized_tokens, roman_urdu_lexicon)
7:      If ContainsArabicScript(query) Then:
8:          detected_lang ← "Urdu_Script"
9:      Else If roman_match_count >= 2 Or ContainsKeyPhrases(query, ["kese karein", "samjh nahi"]) Then:
10:         detected_lang ← "Roman_Urdu"
11:     Else:
12:         detected_lang ← "English"
13:     End If
14:     
15:     // Step 2: Select Autonomy Directive Template
16:     base_directive ← GetAutonomyDirective(autonomy_level)
17:     
18:     // Step 3: Inject Strict Pedagogical & Language Directives
19:     If detected_lang == "Roman_Urdu" Then:
20:         language_directive ← "CRITICAL: The student asked in Roman Urdu. You MUST reply in natural, conversational Roman Urdu. Explain data science logic in Roman Urdu while preserving standard code backticks."
21:     Else:
22:         language_directive ← "Respond clearly in standard technical English."
23:     End If
24:     
25:     // Step 4: Ground prompt in Dataset Context
26:     grounding_context ← "Dataset Active Columns: " + dataset_metadata.columns + " | Summary: " + dataset_metadata.stats
27:     
28:     final_prompt ← Concatenate(base_directive, language_directive, grounding_context, "Student Query: " + query)
29:     Return final_prompt
30: End Function
```

---

## 5.2. Tech Stack, Components, Libraries & Frameworks

The system is constructed using modern Python 3.11 with explicit type hinting, decoupling the desktop user interface from core business logic, statistical evaluation engines, and data persistence.

### Table 5.1: Technical Stack Specifications & Architectural Role

| Layer / Component | Technology / Framework | Version | Role & Selection Justification |
| :--- | :--- | :--- | :--- |
| **Desktop Presentation** | PySide6 (Official Qt for Python) | `>= 6.6.0` | Native 60 FPS desktop rendering, cross-platform hardware acceleration, and memory-safe threading via `QThreadPool` and `QRunnable`. |
| **Styling & Theming Engine** | Qt Style Sheets (QSS) | Custom | High-contrast dual theme engine (Deep Slate Navy Dark Theme & Clean Slate Light Theme) adhering to WCAG 2.1 AA accessibility. |
| **Statistical Visualizations** | PyQtGraph & Matplotlib | `0.14.0` / `3.8.0` | Real-time 60 FPS telemetry rendering for Autonomy Dial animations, Fading Curves, and Brier Score probability calibration plots. |
| **AI Foundation Engine** | Groq Llama 3.3 70B & Google Gemini 1.5 Pro | REST API | High-throughput sub-400ms causal reasoning and subgoal prompt generation with multi-provider failover. |
| **Data Engine & Computing** | Pandas, NumPy, SciPy | `2.1.0` / `1.26.0` / `1.11.0` | High-performance tabular data wrangling, missing-value imputation, skewness checks, and Cohen's Kappa inter-rater reliability. |
| **Bayesian Learner Engine** | Custom Conjugate Beta-Binomial | `2.0.0` | Transparent, interpretable closed-form Bayesian probability updating without heavy deep-learning dependencies. |
| **Local Database Persistence**| SQLite 3 | `3.42+` | Embedded, zero-configuration ACID relational persistence for user accounts, dials, telemetry traces, and question banks. |
| **Security & AST Sandbox** | Python `ast` & `sys` | Standard Lib | Static syntax tree inspection blocking dangerous system calls, network sockets, and unauthorized OS commands. |
| **OS Secret Vault** | Keyring (Windows Credential Manager) | `>= 24.3.0` | Cryptographic hardware storage for LLM API keys and OAuth tokens, ensuring zero plaintext secrets on disk. |
| **Email Delivery (SMTP)** | Python `smtplib` + MIME | Standard Lib | RFC 5321 compliant email dispatch for 6-digit registration OTP verification via Google Mail infrastructure. |
| **Automated Test Battery** | Pytest | `>= 8.0.0` | High-throughput automated regression verification with headless offscreen Qt platform testing. |

---

## 5.3. Deployment Environment

DataMind is architected as an **Offline-First Native Desktop Application** designed to function reliably in institutional computer laboratories, lecture halls, and students' personal workstations.

### Target Deployment Specifications
* **Operating Systems:** Microsoft Windows 10 (Build 19041+) and Windows 11 (x64 Architecture).
* **Processor (CPU):** Minimum Intel Core i3 / AMD Ryzen 3 (Dual-core 2.0 GHz or higher). Recommended quad-core 2.5 GHz.
* **System Memory (RAM):** 4 GB RAM minimum; 8 GB RAM recommended for multi-megabyte dataset manipulation.
* **Disk Space:** 500 MB free storage for application runtime, local SQLite database, and PyInstaller bundled binaries.
* **Network Connectivity:** 
  * *Online Mode:* Requires standard internet connection (HTTPS port 443) for Groq/Gemini cloud LLM completion and SMTP port 587 for registration email dispatch.
  * *Offline Fallback Mode:* If offline, the platform seamlessly switches to local rule-based pedagogical fallbacks, persists attempt metrics locally in SQLite, and logs OTP codes directly to `logs/otp.log`.

---

## 5.4. Git Repository Architecture & Folder Layout

The official codebase is hosted publicly on GitHub at:  
🔗 **Repository URL:** `https://github.com/hamadhadi5123/MyFYP`

The repository adheres strictly to a clean, decoupled, and modular architecture separating presentation (`ui/`), business orchestration (`services/`), persistence (`database/`), pedagogical reasoning (`learner/`), AI router (`ai/`), and unit tests (`tests/`).

```text
DataMind/
├── .github/
│   └── workflows/
│       └── ci.yml                # Automated GitHub Actions CI/CD Pipeline
├── ai/
│   ├── cache.py                 # Query-sensitive semantic cache with hash matching
│   ├── language_detector.py     # Multilingual detector (Roman Urdu, Urdu, English)
│   ├── llm_client.py            # Keyring-authenticated client for Groq and Gemini
│   ├── prompts.py               # 5-level autonomy scaffolding prompt templates
│   ├── router.py                # Causal reasoning & multilingual keyword routing
│   └── user_code_runner.py      # Subprocess execution sandbox for student code
├── assets/                      # Application icons, logos, and UI hero artwork
├── core/
│   ├── google_auth.py           # RFC 8252 Desktop OAuth loopback authentication
│   ├── otp_service.py           # RFC 5321 SMTP email & Twilio SMS OTP dispatch
│   └── sandbox.py               # Python AST security parser & anti-leak validator
├── data/                        # Active SQLite database file (datamind.db)
├── database/
│   ├── connection.py            # SQLite connection pool & thread safety
│   ├── initialization.py        # Database bootstrapping & table provisioning
│   ├── migrate.py               # Column migrations & schema upgrades
│   └── user_repository.py       # RBAC, Superadmin immunity, and user credentials
├── docs/                        # Complete technical guides, reports, & manuals
│   ├── chapter_5_technical_implementation_complete.md
│   └── fyp_report_chapter5_github_cicd.md
├── learner/
│   ├── autonomy_controller.py   # Bayesian Beta-Binomial capability & fading engine
│   └── question_bank.py         # Isomorphic 3-Form diagnostic questions (S1–S6)
├── logs/                        # Local developer log directory (otp.log)
├── services/
│   ├── app_service.py           # Master facade coordinating Qt UI with backend
│   ├── policy.py                # Strict Single-Superadmin & RBAC access policy
│   └── trace.py                 # Telemetry trace logger for LLM calls
├── tests/                       # Automated Pytest suite
│   ├── test_assessments.py      # Isomorphic 3-form testing battery tests
│   ├── test_desktop_ui.py       # PySide6 widget, navigation, and worker tests
│   ├── test_otp_service.py      # 6-digit OTP generation, expiry, & RFC parsing
│   ├── test_role_management.py  # Superadmin single-admin RBAC policy tests
│   └── test_study_protocols.py  # 2-Arm RCT & Cohen's Kappa reliability tests
├── ui/
│   ├── components/              # Custom widgets (AutonomyDialWidget, Worker thread)
│   ├── desktop/
│   │   ├── main_window.py       # Master PySide6 desktop window & navigation
│   │   └── screens/             # 9 Core Application Screens
│   │       ├── admin_study_screen.py
│   │       ├── assessments_screen.py
│   │       ├── copilot_screen.py
│   │       ├── dashboard_screen.py
│   │       ├── datasets_screen.py
│   │       ├── explanation_deck_screen.py
│   │       ├── login_screen.py
│   │       ├── progress_screen.py
│   │       └── settings_screen.py
│   └── theme.py                 # High-contrast Dark & Light Theme QSS Engine
├── config.py                    # Centralized settings & platform path resolver
├── main.py                      # Application bootstrap launcher
├── pytest.ini                   # Pytest testpath & discovery configuration
└── requirements.txt             # Production dependencies
```

---

## 5.5. Cloud Staging & Deployment Environment Setup

### 1. Git Flow Branching Strategy
The project follows a standard **Trunk-Based / Feature-Branch** Git model:
* **`main` Branch:** Protected production branch containing release-grade software. All code merged into `main` must pass the automated GitHub Actions CI/CD pipeline with 100% test success.
* **Feature Branches (`feat/...`, `fix/...`):** Individual branches used to isolate development of features (e.g., `feat/role-management`, `feat/multilingual-copilot`, `fix/otp-envelope`).

### 2. Sensitive Data & Secret Protection Paradigm
To satisfy institutional academic integrity and prevent security breaches:
* **Zero Secret Leaks:** Real `.env` files, plaintext passwords, Google Client Secrets, and database files are strictly ignored via `.gitignore`:
  ```gitignore
  .env
  .env.local
  data/*.db
  data/*.sqlite3
  logs/*.log
  ```
* **Hardware Keyring Storage:** Live LLM API keys for Groq and Gemini are stored directly inside the operating system's native secure credential manager (Windows Credential Manager / DPAPI) via the Python `keyring` module. Plaintext API keys are never stored in git or plain files.
* **Single Superadmin Policy:** The database seed locks administrative capabilities exclusively to institutional administrator `muhammadhamadasghar@gmail.com`. Even if new users register via the UI, they default strictly to the `student` role.

### 3. Verification of Team Contribution Logs
Git commit logs provide irrefutable proof of active, continuous development by project team members:
* **Muhammad Hamad Asghar (`hamadhadi5123`):** Authored core architecture, PySide6 desktop screens, Bayesian fading dial controller, Single-Superadmin RBAC engine, multilingual Roman Urdu Co-Pilot, and GitHub Actions CI/CD workflows.
* **Muhammad Aftab Asghar:** Authored data cleaning benchmark tasks, question bank isomorphism verification, Cohen's Kappa evaluation, and 2-week delayed retention rubrics.

---

## 5.6. Tools and Techniques

The development methodology leveraged modern software engineering tools to maintain high quality, rapid iteration, and deterministic reproducibility:

1. **Integrated Development Environment (IDE):** Visual Studio Code and JetBrains PyCharm with Python 3.11 interpreters, Pylance type-checking, and GitLens version-control tracking.
2. **Virtual Environment Isolation (`.venv`):** Python virtual environments isolating package dependencies to prevent host contamination.
3. **SQLite Database Browser & CLI:** SQLiteStudio and `sqlite3` command-line shell used to inspect relational schemas, audit indexes, and verify foreign key constraints.
4. **Pytest Automated Framework:** Test runner executing parameterized test fixtures, in-memory `:memory:` databases, and headless Qt platform runs.
5. **PyInstaller Binary Packaging:** Standalone deployment utility compiling Python source files, PySide6 Qt libraries, and SQLite schemas into a single standalone Windows executable (`DataMind.exe`).

---

## 5.7. Best Practices / Coding Standards

The codebase adheres strictly to industry and academic software engineering standards:

1. **PEP 8 Python Style Guidelines:** Uniform code formatting with 4-space indentation, descriptive snake_case function names, PascalCase class definitions, and uppercase constants.
2. **Type Annotations & Static Signatures:** Strict typing throughout service methods using Python's `typing` module (`Tuple`, `Dict`, `Optional`, `Union`, `List`).
3. **Decoupled Facade Pattern (`AppService`):** Desktop Qt screens never execute raw SQL queries or direct network requests. All operations pass through `AppService`, which orchestrates authentication, controllers, telemetry logging, and database transactions.
4. **Asynchronous Non-Blocking Workers (`Worker`, `QThreadPool`):** Heavy operations (such as calling the Groq/Gemini LLM APIs or sending SMTP emails) execute inside background worker threads, preventing GUI freeze and maintaining a responsive 60 FPS user interface.
5. **Defensive Error Handling:** Comprehensive `try...finally` resource management ensuring that SQLite database connections, network sockets, and file handles are safely closed even during unhandled exceptions.

---

## 5.8. Coding Standards, Version Control & CI/CD Pipeline

### Conventional Commit Standards
All Git commits adhere to the **Conventional Commits 1.0.0** standard to maintain an auditable release trail:
* `feat:` Major functional feature additions (e.g., `feat: multilingual AI Co-Pilot with Roman Urdu mirroring`).
* `fix:` Bug fixes and security patches (e.g., `fix(ui): eliminate white-on-white text clipping on dialog buttons`).
* `test:` Unit and integration test suite additions (e.g., `test: add 6-digit OTP verification and expiry tests`).
* `docs:` Comprehensive project documentation, thesis chapters, and diagrams.

---

### Automated GitHub Actions CI/CD Workflow (`.github/workflows/ci.yml`)
To guarantee that every modification is verified before merging, an automated CI/CD pipeline triggers on every `push` and `pull_request` to the `main` branch.

```yaml
name: DataMind CI/CD Pipeline

on:
  push:
    branches: [ main, master ]
  pull_request:
    branches: [ main, master ]

jobs:
  test-and-verify:
    name: Build & Test Verification
    runs-on: windows-latest
    env:
      QT_QPA_PLATFORM: offscreen

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install Dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Verify Code Compilation
        run: |
          python -m compileall -q ai core database learner services ui tests

      - name: Run Test Battery (Pytest)
        run: |
          pytest -v --tb=short tests/test_desktop_ui.py tests/test_study_protocols.py tests/test_assessments.py tests/test_role_management.py tests/test_otp_service.py
```

---

### Automated CI/CD Pipeline Guarantees:
1. **Compilation Verification (`compileall`):** Compiles all Python source files to ensure zero syntax errors, broken imports, or missing files.
2. **Headless Desktop UI Tests (`test_desktop_ui.py`):** Runs headless Qt tests in `offscreen` mode, validating that the 9 application screens, navigation stack, theme hot-reloader, and custom gauge painters execute without uncaught exceptions.
3. **Research Protocol & 2-Arm RCT Verification (`test_study_protocols.py`):** Enforces randomized controlled trial arm assignments (Treatment vs Control), evaluates Cohen's Kappa inter-rater reliability scores ($\kappa \ge 0.80$), and confirms that anonymized research CSV exports contain zero Personally Identifiable Information (PII).
4. **Assessment Bank Completeness (`test_assessments.py`):** Verifies that all 6 Core Skills ($S_1$ to $S_6$) have isomorphic Form A, Form B, and Form C questions with verified rationales and causal explainability rubrics.
5. **Single-Superadmin RBAC Enforcement (`test_role_management.py`):** Confirms that only `muhammadhamadasghar@gmail.com` can access research study panels and manage roles, while all other accounts are demoted and prevented from unauthorized elevation.
6. **Email OTP Verification Integrity (`test_otp_service.py`):** Validates 6-digit OTP generation, 10-minute expiry enforcement, one-time-use invalidation, RFC 5321 envelope parsing, and local fallback logging.

### Pipeline Execution Status:
* **Latest GitHub Workflow Runs:** Run ID `46158695513`, `46159362626`, `46159652277`
* **Status:** `Completed`
* **Conclusion:** `Success` (100% Green ✅)
