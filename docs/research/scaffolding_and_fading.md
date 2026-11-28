# 🏗️ Scaffolding and Fading Methodology (Approach A)

## 1. Introduction
DataMind is designed to combat **Deskilling by Generative AI**. Conventional AI tools act as automated problem-solvers, creating cognitive atrophy where users lose the ability to perform basic analytical tasks without machine intervention.

DataMind enforces an **Adaptive Autonomy Dial** where AI assistance is dynamic, contingent on competence, and progressively faded.

## 2. Five Autonomy Levels

| Level | Name | System Role | Student Role | Solution Visibility |
|:---:|:---|:---|:---|:---|
| **0** | **Do it for me** | Executes complete analysis, outputs final code and result | Observes initial workflow | Full solution visible |
| **1** | **Do + explain** | Performs analysis and provides step-by-step conceptual rationale | Understands methodology | Full annotated solution |
| **2** | **Prompt me** | Asks Socratic questions and gives conceptual hints | Writes and tests solution | Hints only; code hidden |
| **3** | **Check my work** | Evaluates student's code/output, spots bugs and edge cases | Diagnoses and fixes errors | Error localization only |
| **4** | **Hands-off** | Evaluates final submission against ground truth (Pass/Fail) | Executes independently | Completely hidden |

## 3. The 6 Dimensions of Fading
Fading is not merely reducing text length. DataMind operationalizes fading across six distinct pedagogical dimensions:

```mermaid
flowchart TD
    L0["Level 0: Maximum Support"] --> L1["Level 1: Illustrative Support"]
    L1 --> L2["Level 2: Guided Prompting"]
    L2 --> L3["Level 3: Evaluative Critique"]
    L3 --> L4["Level 4: Autonomous Mastery"]

    subgraph Dimensions["Fading Dimensions"]
        D1["1. Solution Visibility"]
        D2["2. Hint Detail"]
        D3["3. Step-by-Step Guidance"]
        D4["4. Code Completion"]
        D5["5. Explanation Detail"]
        D6["6. Direct Intervention"]
    end
```

1. **Solution Visibility:** Complete code (L0/L1) $\to$ Starter template (L2) $\to$ Error localization (L3) $\to$ Silent validation (L4).
2. **Hint Detail:** Exhaustive conceptual walk-through $\to$ High-level hints $\to$ Bug flags $\to$ None.
3. **Step-by-Step Guidance:** Full walkthrough $\to$ Conceptual outline $\to$ Verification rubric $\to$ Autonomous.
4. **Code Completion:** 100% AI generated $\to$ Skeleton signature $\to$ 100% Student authored.
5. **Explanation Detail:** Pedagogical reasoning $\to$ Conceptual prompts $\to$ Syntax critique $\to$ Verification only.
6. **Direct Intervention:** Proactive $\to$ Guiding $\to$ Reactive $\to$ Silent.

## 4. Anti-Flapping Hysteresis and Cooldown
To prevent the Autonomy Dial from fluctuating erratically based on a single lucky or unlucky attempt:
- **Promotion Rule:** Requires $P(\text{Success}) \ge \text{Threshold}$ AND at least 2 consecutive verified independent successes.
- **Demotion Rule:** Requires at least 2 consecutive unsuccessful attempts before increasing scaffolding (a single mistake never drops autonomy).
- **Single-Step Rule:** Level transitions are capped at $\pm 1$ level per transition event.
- **Cooldown Window:** A minimum of 2 task attempts must elapse between successive autonomous level shifts.
