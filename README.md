# DataMind — Capability-Preserving AI Co-Pilot for Educational Data Science

[![CI/CD Pipeline](https://github.com/hamadhadi5123/MyFYP/actions/workflows/ci.yml/badge.svg)](https://github.com/hamadhadi5123/MyFYP/actions/workflows/ci.yml)
[![Python Version](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![UI Framework](https://img.shields.io/badge/GUI-PySide6%20%2F%20Qt-41CD52?logo=qt&logoColor=white)](https://wiki.qt.io/Qt_for_Python)
[![Database](https://img.shields.io/badge/Database-SQLite3-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Offline Capable](https://img.shields.io/badge/Offline-100%25%20Ready-success)](#)

> **Riphah International University Lahore, Pakistan**  
> **Faculty:** Riphah School of Computing & Innovation  
> **Final Year Project (FYP) — Academic Session 2026**  
> **Lead Developer:** Muhammad Hamad Asghar (`hamadhadi514@gmail.com`)  
> **System Release:** Version 1.0 (Official Native Desktop Edition)

---

## 📌 Executive Summary

Modern AI programming assistants (e.g., ChatGPT, GitHub Copilot) promote **"AI Deskilling"** and an **"Illusion of Competence"**—learners offload their analytical reasoning to AI models without internalizing problem-solving mechanics. 

**DataMind** is a research-grounded, enterprise-grade desktop co-pilot engineered to resolve this paradigm. Rooted in **Wood, Bruner & Ross (1976) Scaffolding Theory**, DataMind enforces an automated, capability-preserving **Fading Dial** ($L_0$ to $L_4$):

* **Level 0 (Do It For Me):** Complete verified syntax and guidance for initial comprehension.
* **Level 1 (Subgoal Plan):** Strategic computational milestones without direct syntax.
* **Level 2 (Socratic Prompt):** Conceptual inquiry prompting active recall.
* **Level 3 (Metacognitive Validation):** Self-verification strategy without solution hints.
* **Level 4 (Full Autonomy):** Independent coding challenge with zero AI intervention.

---

## 🏗️ System Architecture & 8-Layer Enterprise Guardrails

DataMind isolates student code and AI reasoning inside an 8-layer defense pipeline:

```mermaid
flowchart TD
    User["Learner / Student"] --> UI["PySide6 Desktop Application (QThreadPool)"]
    UI --> Dial["Bayesian Autonomy Dial (Levels 0-4)"]
    UI --> CodeSpace["Python Workspace & Metacognitive Slider"]
    
    CodeSpace --> Sandbox["AST Execution Sandbox & Ground Truth Engine"]
    Sandbox --> State["Beta-Binomial Updater & SQLite Database"]
    State --> Dial
    
    Dial --> Guardrails["8-Layer Guardrail Pipeline (Injection, PII, Anti-Leak)"]
    Guardrails --> Router["Model Router (Groq 120B / Gemini / Ollama / Fallback)"]
    Router --> Cache["Semantic Signature Cache"]
    Cache --> UI
    
    UI --> Deck["Adaptive Explanation Deck (5 Modalities)"]
    Deck --> Bandit["Thompson Sampling & Stigmergic Pheromones"]
```

### Core Architectural Pillars:
1. **Dynamic Bayesian Learner Model:** Models student capability using a Beta-Binomial conjugate prior ($P(\text{Success}) = \frac{\alpha + \text{Successes}}{\alpha + \beta + \text{Attempts}}$).
2. **Adaptive Explanation Deck:** 5 cognitive modalities (Procedural, Formulaic, Analogical, Visual, Causal) dynamically recommended via **Thompson Sampling** multi-armed bandit and **Stigmergic Pheromones** (Grassé, 1959).
3. **AST Execution Sandbox:** Python Abstract Syntax Tree parser that prevents malicious code execution (`os`, `sys`, `subprocess`) and dynamically redacts code blocks if the AI model attempts to leak solutions at higher autonomy levels.
4. **Mathematical Ground Truth Engine:** Evaluates dataset mutations against strict analytical criteria rather than relying on error-prone LLM self-evaluation.
5. **Metacognitive Self-Calibration:** 1–5 confidence slider recording cognitive calibration (overconfidence vs. underconfidence) based on Flavell (1979).
6. **2-Arm Randomized Controlled Trial (RCT):** Built-in researcher protocol measuring retention differences between Adaptive Fading (Treatment) and Fixed L1 Assistance (Control).

---

## 🛠️ Multi-Tier Technology Stack

| Layer / Component | Technology | Version | Purpose & Selection Rationale |
| :--- | :--- | :--- | :--- |
| **Presentation Tier** | **PySide6 (Qt for Python)** | `6.12.0` | Native C++ rendering, sub-millisecond response, zero web-browser latency. |
| **Styling & Theming** | **Custom QSS & DWM API** | Windows 10/11 | Dual-mode high-contrast Dark & Slate Light styling with native dark title bar. |
| **Execution Sandbox** | **Python AST (ast module)** | 3.11+ | Strict syntax tree validation, token boundary control, and malicious import blocking. |
| **Data Engine** | **Pandas, NumPy, SciPy** | Latest | In-memory vectorized DataFrame transformations and ground-truth validation. |
| **Local Persistence** | **SQLite3 (ACID)** | 3.x | Zero-configuration, local-first database ensuring 100% offline functionality. |
| **Credential Security** | **OS Keyring Vault** | `25.7.0` | Zero plaintext API keys in `.env` or Git; hardware-backed OS credential vault. |
| **AI Cloud Router** | **Groq Cloud / Google Gemini** | Llama 3.3 / Flash | Ultra-low latency (<1000ms) cloud reasoning with deterministic offline fallback. |
| **Testing & CI/CD** | **Pytest & GitHub Actions** | `9.2.0` | Automated regression testing, inter-rater reliability, and build pipelines. |

---

## 📂 Repository Directory Layout

```text
DataMind/
├── .github/
│   └── workflows/
│       └── ci.yml                # Automated GitHub Actions CI/CD Pipeline
├── ai/
│   ├── llm_client.py            # Multi-provider client (Groq, Gemini, Ollama, Keyring)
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
│   └── migrations/              # SQL schema migration scripts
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
│   ├── components/              # Reusable Qt widgets (Dial, Worker threads)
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

## 🚀 Quickstart & Installation Guide

### Prerequisites
* **Operating System:** Windows 10/11, macOS, or Ubuntu Linux
* **Python Runtime:** Python `3.10` or `3.11` recommended

### 1. Clone the Repository
```bash
git clone https://github.com/hamadhadi5123/MyFYP.git
cd MyFYP
```

### 2. Setup Virtual Environment
```bash
python -m venv .venv

# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# On Linux/macOS:
source .venv/bin/activate
```

### 3. Install Required Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional)
```bash
cp .env.example .env
```
*(Note: Cloud API keys for Groq or Gemini can be entered directly and securely inside the Desktop Settings screen via OS Keyring).*

### 5. Launch Application
```bash
python main.py
```
*In VS Code: Press `Ctrl + Shift + D` and hit **Run & Debug** to launch in developer mode.*

---

## 🧪 Testing & Empirical Validation

Run the complete automated test battery via `pytest`:

```bash
# Execute desktop UI, study protocols, and assessment tests
pytest -v --tb=short
```

### Verified Test Suites:
* **`tests/test_desktop_ui.py`:** Tests worker thread execution, QTableView rendering, and theme hot-reloading.
* **`tests/test_study_protocols.py`:** Verifies 2-Arm RCT enforcement, Cohen's Kappa inter-rater reliability ($\kappa \ge 0.80$), and zero-PII data export.
* **`tests/test_assessments.py`:** Validates isomorphic Form A, Form B, and 2-week Delayed Retention Form C balance.

---

## 🔬 Research Study Protocol (2-Arm RCT)

DataMind includes an automated experimental pipeline for empirical learning evaluation:
1. **Between-Subject Assignment:** Users are automatically balanced into **Treatment** (Adaptive Fading) vs. **Control** (Fixed L1 Assistant).
2. **IRB-Compliant De-Identified Export:** Anonymized participant records (`datamind_rct_study_export.csv`) can be exported with a single click from the **Research Study Panel** for ANCOVA, Cohen's d effect size, and statistical significance analysis.

---

## 📜 Academic Integrity & Citation

This project is submitted in partial fulfillment of the requirements for the degree of **Bachelor of Science in Computer Science / Software Engineering** at **Riphah International University, Lahore**.

```bibtex
@misc{asghar2026datamind,
  author = {Muhammad Hamad Asghar},
  title = {DataMind: Capability-Preserving AI Co-Pilot for Educational Data Science},
  year = {2026},
  school = {Riphah International University Lahore},
  url = {https://github.com/hamadhadi5123/MyFYP}
}
```

---
*Developed with ❤️ by Muhammad Hamad Asghar | Supervised by Faculty of Computing & Innovation, Riphah International University.*
