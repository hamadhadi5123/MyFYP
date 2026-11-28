# 📐 Adaptive Autonomy Architecture (Week 5)

## 1. System Overview
DataMind's Adaptive Intelligence Architecture (Approach A) integrates cognitive tracking, pedagogical scaffolding, and real-time execution validation into a closed-loop system:

```mermaid
flowchart TD
    User["Student Login & Workspace"] --> Dataset["Dataset Selection (CSV)"]
    Dataset --> SkillSelect["Select Analytical Skill (S1-S6)"]
    SkillSelect --> LM["Learner Model (Beta-Binomial State)"]
    LM --> Controller["Autonomy Controller"]
    Controller --> Policy["Assistance Policy (Levels 0-4)"]
    Policy --> CoPilot["AI Co-Pilot (Scaffolding Engine)"]

    CoPilot --> Prompt["Pedagogical Prompt / Dialogue"]
    User --> TaskSubmit["Verified Task Submission"]
    TaskSubmit --> Evaluator["Ground Truth Evaluator"]
    Evaluator --> StateUpdate["Beta-Binomial Update (α, β)"]
    StateUpdate --> TransCheck["Transition Engine (Hysteresis & Cooldown)"]
    TransCheck --> EventLog["Audit Log (autonomy_events)"]
    EventLog --> Dashboard["Learning Analytics Dashboard"]
```

## 2. Core Architectural Subsystems

### 2.1 The Learner Model Subsystem (`learner/`)
- **`learner_model.py`**: Facade interface providing unified query and update methods.
- **`probability.py`**: Conjugate Beta-Binomial point estimate $P(\text{Success}) = \frac{\alpha}{\alpha+\beta}$.
- **`skill_tracker.py`**: Maintains independent states and telemetry across S1–S6.
- **`performance_tracker.py`**: Computes velocity, task completion time, and competency trends.
- **`difficulty_estimator.py`**: Tracks difficulty tiers (1=Easy, 2=Medium, 3=Hard) in parallel.
- **`autonomy_controller.py`**: Manages level recommendations, evidence gating, and audit trails.
- **`level_transition.py`**: Enforces hysteresis, cooldown, and single-step transitions.
- **`progression_rules.py`**: Encapsulates minimum evidence and anti-flapping rules.
- **`autonomy_policy.py`**: Maps probabilities to 5 levels and behavioral definitions.
- **`prediction_error.py`**: Calculates Brier score and confidence calibration error.

### 2.2 The AI Assistance & Scaffolding Subsystem (`ai/`)
- **`planner.py`**: Directs student queries through response pipeline.
- **`response_builder.py`**: Executes the 7-stage prompt and response pipeline.
- **`scaffolding_engine.py`**: Generates grounded responses tailored to levels 0–4.
- **`fading_engine.py`**: Models multi-dimensional assistance reduction.
- **`assistance_policy.py`**: Defines strict constraints per level.
- **`response_validator.py`**: Enforces non-causation and blocks solution leakage at levels 2 and 4.
- **`executor.py`**: Executes deterministic pandas/numpy computations to anchor LLM in ground truth.

### 2.3 The Analytics Subsystem (`analytics/`)
- **`learning_metrics.py`**: Independent Success Rate (ISR), $\Delta S$.
- **`dependency_metrics.py`**: Assistance Dependency Rate (ADR), trajectory blocks.
- **`calibration_metrics.py`**: Brier score, reliability curve bins.
- **`autonomy_metrics.py`**: Autonomy distribution, progression series.
- **`progress_analyzer.py`**: Facade aggregating all metrics and generating Plotly dashboard visualizations.
