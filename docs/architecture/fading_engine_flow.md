# 📉 Scaffolding & Fading Engine Architecture & Response Pipeline

## 1. The 7-Stage Response Pipeline
Every student query submitted to DataMind Co-Pilot traverses seven sequential pedagogical checks before any response is displayed:

```mermaid
flowchart TD
    S1["1. Student Query Received"] --> S2["2. Analytical Skill Identified (S1–S6)"]
    S2 --> S3["3. Read Learner State (α, β, P(Success))"]
    S3 --> S4["4. Read Active Autonomy Dial Level (0–4)"]
    S4 --> S5["5. Apply Assistance Policy & Fading Profile"]
    S5 --> S6["6. Generate Grounded AI Response (Offline/LLM)"]
    S6 --> S7["7. Validate Response (Non-causation & Anti-leakage)"]
    S7 --> Display["Display Scaffolded Response to Student"]
```

## 2. Policy Enforcement & Anti-Leakage Constraints
1. **Level 0 (Do it for me):**
   - Direct execution allowed.
   - Ground truth Pandas calculation output presented.
2. **Level 1 (Do + Explain):**
   - Full solution provided with mandatory pedagogical step-by-step annotation.
3. **Level 2 (Prompt me):**
   - System prompts student with Socratic questions.
   - `ResponseValidator` automatically intercepts and sanitizes any full drop-in code implementations.
4. **Level 3 (Check my work):**
   - AI evaluates student code, pinpoints bugs, and checks edge cases without providing rewritten solution code.
5. **Level 4 (Hands-off):**
   - All code generation and hints are strictly prohibited.
   - Response validator suppresses any leaked code blocks, enforcing pure independent student problem-solving.

## 3. Grounding in Deterministic Calculations
To ensure zero AI hallucination of numerical metrics:
- Every prompt incorporates exact output from the verified `PandasExecutor`.
- The AI Co-Pilot is instructed that it must strictly cite verified computations and never fabricate numbers.
- Any correlation query automatically triggers a non-causation check, appending a pedagogical disclaimer if causal claims are detected.
