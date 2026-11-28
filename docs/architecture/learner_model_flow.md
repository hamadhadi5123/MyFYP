# 🔄 Learner Model Information & Execution Flow

## 1. Sequence Diagram: Task Attempt & State Update
The following diagram illustrates how user actions propagate through the Learner Model:

```mermaid
sequenceDiagram
    actor Student
    participant UI as Streamlit Co-Pilot UI
    participant Planner as AI Planner
    participant TM as Task Manager / Evaluator
    participant LM as Learner Model
    participant AC as Autonomy Controller
    participant DB as SQLite Database

    Student->>UI: Select Skill (e.g. S2) & Submit Query
    UI->>Planner: plan_and_respond(query, level, skill, df)
    Planner-->>UI: Scaffolding Guidance (Hints/Questions)
    Student->>UI: Submit Solution & Confidence (1-5)
    UI->>TM: Evaluate Task Submission(answer, df)
    TM-->>UI: Outcome (Success=1/Failure=0), Score
    UI->>LM: record_attempt(user_id, skill_id, outcome, confidence, difficulty)
    LM->>AC: record_attempt(...)
    AC->>AC: Calculate Brier Score & Confidence Error
    alt is independent attempt
        AC->>AC: Update Beta-Binomial: α' = α + y, β' = β + (1-y)
    else is assisted attempt
        AC->>AC: Preserve mastery state (no artificial inflation)
    end
    AC->>AC: Evaluate Hysteresis & Cooldown
    AC->>DB: Log attempt to 'attempts' table
    AC->>DB: Update 'learner_states' (α, β, P(Success), levels)
    opt Level Changed
        AC->>DB: Insert into 'autonomy_events'
    end
    AC-->>UI: Structured Decision (Next Level, Reason, P(Success))
    UI-->>Student: Display Feedback & Level Recommendation
```
