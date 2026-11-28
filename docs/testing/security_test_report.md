# 🛡️ DataMind Security & Sandbox Testing Report

**Testing Date:** Week 5 Master Milestone  
**Environment:** Docker Sandbox / Python 3.11.5 / Windows Host  
**Test Categories:** Input Validation, File Safety, Code Injection, Resource Quotas, Model Fallbacks  

---

## 1. Security Test Matrix

| Test ID | Vulnerability Category | Attack Vector / Scenario | System Defense / Mitigation | Result |
|:---|:---|:---|:---|:---:|
| **SEC-01** | Path Traversal | Attempted upload/access via `../../etc/passwd` or `..\system32` | Path normalized using `Path.resolve()` and confined to `UPLOADS_DIR` | 🛡️ BLOCKED |
| **SEC-02** | Malformed CSV | Uploading truncated CSV, null-byte headers, corrupted UTF-8 | Exception caught in `dataset_loader.py` with sanitized user feedback | 🛡️ HANDLED |
| **SEC-03** | Oversized File | Uploading payload exceeding 25MB limit | File size validated prior to processing, rejected with HTTP 413 error | 🛡️ REJECTED |
| **SEC-04** | Arbitrary Code Injection | Submitting `__import__('os').system('rm -rf')` in code check | Docker sandbox with disabled host calls, AST execution checks | 🛡️ NEUTRALIZED |
| **SEC-05** | Infinite Loop / Timeout | Student submitting recursive while-true loop | Execution timeout enforced at 10.0 seconds | 🛡️ TERMINATED |
| **SEC-06** | Database SQL Injection | Submitting `' OR '1'='1` in email/password login and search | Parameterized queries used across all repositories (`?` binding) | 🛡️ IMMUNE |
| **SEC-07** | Credential Cracking | Password storage vulnerability | PBKDF2-HMAC-SHA256 with 600,000 iterations and unique 32-byte salts | 🛡️ SECURE |
| **SEC-08** | Solution Leakage | Prompts attempting to extract direct code in Level 4 | `ResponseValidator` regex intercepts and sanitizes leaked code blocks | 🛡️ ENFORCED |
| **SEC-09** | LLM API Timeout | Cloud provider unreachable or network failure | Graceful fallback to deterministic Scaffolding Engine | 🛡️ OPERATIONAL |

---

## 2. Docker Sandbox Configuration
- **Network Isolation:** Disabled by default in worker containers (`network_mode: none`).
- **Resource Constraints:**
  - Memory Limit: 512MB RAM
  - CPU Limit: 1.0 vCPU
- **Filesystem Permissions:** Base filesystem mounted read-only (`read_only: true`); temporary workspace in volatile memory (`tmpfs`).
- **Host Secrets:** No `.env` credentials mounted inside student execution container.
