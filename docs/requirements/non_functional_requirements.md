# Non-Functional Requirements Specification (NFRS)

## 1. Security & Data Protection
- **NFR-SEC-01**: Passwords must be hashed using PBKDF2 with SHA-256, 600,000 iterations, and a unique 32-byte cryptographic salt generated via `secrets.token_bytes(32)`.
- **NFR-SEC-02**: Plaintext credentials must never be written to logs, disk, or terminal output.
- **NFR-SEC-03**: All database interactions must use parameterized SQL queries to eliminate SQL injection vulnerabilities.
- **NFR-SEC-04**: Foreign key constraints (`PRAGMA foreign_keys = ON;`) must be strictly enforced on SQLite connections.
- **NFR-SEC-05**: User data isolation must be enforced at the repository query level (`WHERE user_id = ?`).

## 2. Performance & Responsiveness
- **NFR-PERF-01**: Desktop interface launch time must remain under 3.0 seconds on standard modern hardware.
- **NFR-PERF-02**: Theme switching and page transitions within PySide6 must execute smoothly under 100 milliseconds without visual jitter.
- **NFR-PERF-03**: Dataset preview rendering for up to 10,000 rows must remain responsive via tabular sampling and pagination.
- **NFR-PERF-04**: Long-running computational tasks (such as large dataset processing or AI network requests) must be structured asynchronously using QThread or worker patterns to prevent freezing the GUI event loop.

## 3. Usability & Accessibility (UI/UX)
- **NFR-UI-01**: Adherence to modern UI design guidelines: 8px grid alignment, consistent typography hierarchy, rounded cards (8-12px border radius), and clear contrast ratios conforming to WCAG AA.
- **NFR-UI-02**: Distinct and harmonious color schemes for both Dark (#0F172A base) and Light (#F8FAFC base) modes.
- **NFR-UI-03**: Explicit empty states, informative loading indicators, and descriptive error banners across all pages.
- **NFR-UI-04**: No non-functional placeholder buttons. In-progress features must be explicitly marked with "Coming Soon" or descriptive tooltips.

## 4. Portability & Compatibility
- **NFR-PORT-01**: Fully compatible with Windows 10 (64-bit) and Windows 11 (64-bit) running Python 3.11.
- **NFR-PORT-02**: Zero dependency on external database servers; SQLite provides a zero-configuration local storage engine.
- **NFR-PORT-03**: Containerized testing environment compatible with Docker Desktop and Docker Compose on standard developer workstations.

## 5. Reliability & Maintainability
- **NFR-MAINT-01**: Strict separation of concerns (UI layer, Core service layer, Database repository layer, and AI adapter layer).
- **NFR-MAINT-02**: Comprehensive unit and integration test coverage across database queries, authentication services, input validators, and configuration loading.
- **NFR-MAINT-03**: Clean PEP 8 compliance, descriptive variable naming, and comprehensive type annotations.
