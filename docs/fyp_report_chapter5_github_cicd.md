# Riphah International University — Final Year Project Report Content
## Chapter 5: Technical Implementation & Development (Sections 5.4, 5.5, 5.8)

---

### 5.4. Git Repository Architecture & Folder Layout

The project repository is hosted on GitHub at:  
🔗 **Repository URL:** `https://github.com/hamadhadi5123/MyFYP`

The repository adheres strictly to a clean, decoupled, and modular architecture separating presentation (PySide6 Qt), business logic (AppService & Autonomy Controller), data persistence (SQLite), security sandbox (Python AST), and automated testing suites:

```text
DataMind/
├── .github/
│   └── workflows/
│       └── ci.yml                # Automated GitHub Actions CI/CD Pipeline
├── ai/
│   ├── llm_client.py            # Multi-provider client (Groq 120B, Gemini, Ollama, Keyring)
│   └── user_code_runner.py      # Isolated student code runner & evaluator
├── core/
│   ├── auth.py                  # Password hashing & session authentication
│   ├── caching.py               # Signature-based semantic caching
│   ├── google_auth.py           # RFC 8252 Desktop OAuth loopback handler
│   ├── sandbox.py               # Python AST security parser & anti-leak validator
│   └── security.py              # RBAC, Jailbreak classification, & PII redaction
├── database/
│   ├── connection.py            # SQLite connection pool & thread safety
│   ├── initialization.py        # Database bootstrapping
│   ├── migrate.py               # Automated database schema migration runner
│   └── migrations/              # SQL schema migration scripts (001–006)
├── learner/
│   ├── autonomy_controller.py   # Bayesian capability estimation & fading controller
│   ├── probability.py           # Beta-Binomial conjugate update mathematics
│   ├── probe_generator.py       # Dynamic analytical transfer task generator
│   └── scaffolding_prompts.py   # Level 0 to Level 4 pedagogical prompt templates
├── services/
│   ├── app_service.py           # Master facade service orchestrating business logic
│   ├── bandit_service.py        # Thompson Sampling multi-armed bandit algorithm
│   ├── stigmergy_service.py     # Collective intelligence pheromone tracker
│   └── trace.py                 # LLM observability & leak audit logger
├── ui/
│   ├── components/              # Reusable Qt widgets (Dial gauge, Worker threads)
│   ├── desktop/
│   │   ├── main_window.py       # Master PySide6 desktop window & navigation
│   │   ├── screens/             # 8 Core Application Screens
│   │   │   ├── dashboard_screen.py
│   │   │   ├── copilot_screen.py
│   │   │   ├── explanation_deck_screen.py
│   │   │   ├── datasets_screen.py
│   │   │   ├── assessments_screen.py
│   │   │   ├── progress_screen.py
│   │   │   ├── admin_study_screen.py
│   │   │   └── settings_screen.py
│   │   └── widgets/             # Animated dial gauge & custom QPainters
│   └── theme.py                 # High-contrast Dark & Slate Light QSS engine
├── tests/                       # Comprehensive unit and integration test suite
│   ├── test_desktop_ui.py       # PySide6 widget, navigation, and worker tests
│   ├── test_study_protocols.py  # 2-Arm RCT & Cohen's Kappa reliability tests
│   └── test_assessments.py      # Isomorphic 3-form testing battery tests
├── main.py                      # Primary desktop application launcher
├── main_desktop.py              # Native desktop initialization & crash hook
├── requirements.txt             # Production dependencies
└── README.md                    # Project documentation & manual
```

---

### 5.5. Cloud Staging & Deployment Environment Setup

#### Git Flow Branching Strategy
The project follows a standard Trunk-Based / Feature-Branch workflow:
* **`main` Branch:** Protected production-ready branch containing fully tested and release-tagged software.
* **Feature Branches (`feat/...`, `fix/...`):** Isolated development branches merged via Pull Requests after passing automated CI/CD verification tests.

#### Sensitive Data & `.gitignore` Protection
To satisfy university ethics, software security, and industry compliance standards:
1. **Zero Secret Leaks:** Real `.env` files, plaintext API keys, and sensitive tokens are strictly excluded from version control via `.gitignore`.
2. **Template Provisioning:** A sanitized `.env.example` template is provided for environment configuration.
3. **OS Keyring Integration:** Cloud API keys (Groq / Gemini) are stored directly inside the Windows Credential Manager vault via Python `keyring`, preventing plaintext persistence on disk.
4. **Binary Exclusions:** PyInstaller output directories (`dist/`, `build/`), temporary caches (`__pycache__/`, `.pytest_cache/`), and virtual environments (`.venv/`) are excluded.

---

### 5.8. Coding Standards, Version Control & CI/CD Pipeline

#### Conventional Commit Standards
All Git commits adhere to the **Conventional Commits 1.0.0** specification:
* `feat(component):` For new user-facing features or major architectural modules.
* `fix(component):` For bug fixes and regression remediation.
* `test(component):` For adding or updating unit and integration test suites.
* `docs(manual):` For updating architecture guides, manuals, and reports.

#### Automated GitHub Actions CI/CD Pipeline (`.github/workflows/ci.yml`)
An automated Continuous Integration (CI) pipeline is configured to trigger on every `push` and `pull_request` to the `main` branch.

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
          pytest -v --tb=short tests/test_desktop_ui.py tests/test_study_protocols.py tests/test_assessments.py
```

#### Pipeline Guarantees:
1. **Compilation Check:** Compiles all Python source files to ensure zero syntax errors.
2. **Automated Unit Testing:** Executes the desktop UI suite, verifying that threading workers, navigation stacks, and custom Qt widgets render cleanly without uncaught exceptions.
3. **Research Protocol Enforcement:** Executes 2-Arm RCT tests, confirming inter-rater reliability calculations ($\kappa \ge 0.80$) and zero-PII anonymized research exports.
