# Quality Assurance & Testing Plan

## 1. Scope & Strategy
The DataMind testing strategy guarantees robust operation across the SQLite database, security & cryptographic hashing algorithms, business validators, user session management, PySide6 GUI stability, and Docker-based containerized test execution.

---

## 2. Test Suites

### 2.1 Database Tests (`tests/test_database.py`)
- **Schema Initialization**: Verify all 6 tables (`users`, `datasets`, `conversations`, `messages`, `learning_progress`, `user_settings`) are created with proper column constraints.
- **Foreign Key Enforcement**: Verify inserting orphaned child records raises an integrity error.
- **Unique Email Constraint**: Verify duplicate email registrations raise an integrity error.
- **User Repository CRUD**: Create, retrieve, and update operations.
- **Settings Repository Persistence**: Save and reload theme and autonomy level settings.
- **Dataset Repository Isolation**: Verify user isolation so that queries for User A do not expose datasets of User B.

### 2.2 Authentication & Security Tests (`tests/test_auth.py`)
- **Valid Registration**: Verify new account creation produces random 32-byte salt and 64-char hex hash.
- **Password Strength**: Verify weak passwords (< 8 characters, missing digits, missing uppercase) are rejected.
- **Duplicate Registration**: Ensure friendly error handling without system failure.
- **Login Verification**: Accurate validation on correct credentials; rejection on wrong password.
- **Session Lifecycle**: Login populates user session; logout completely purges session state.

### 2.3 Validator Tests (`tests/test_validators.py`)
- **Email Syntax**: RFC-compliant regex checks for valid and invalid email addresses.
- **Name Sanitization**: Validating non-empty and reasonably sized student names.
- **Password Match**: Verifying password and confirmation equality.

### 2.4 GUI & Application Integration Tests (`tests/test_ui.py`)
- **PySide6 Application Launch**: Instantiation of `QApplication` and `MainWindow` in offscreen/headless mode.
- **Theme Dynamic Switching**: Applying dark and light stylesheets cleanly without stylesheet parsing crashes.
- **Sidebar Page Navigation**: Confirming page transitions across all 7 views.

---

## 3. Containerized Docker Testing
To guarantee host-independent verification, tests are automated in Docker:
```bash
docker build -t datamind-backend:1.0 .
docker run --rm datamind-backend:1.0
docker compose build
docker compose run --rm backend-tests
```
All Docker tests operate on an in-memory or temporary SQLite database (`:memory:`) to guarantee zero interference with the host production database.
