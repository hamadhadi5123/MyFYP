# Learner Model & Autonomy Policy Specification

## 1. Beta-Binomial Formulation
The probability of success $P(\text{success})$ for a specific learner on skill $s$ is modeled as a Beta distribution over Bernoulli trials:

$$\text{Prior: } \alpha = 2.0, \quad \beta = 2.0$$

$$P(\text{success}) = \frac{\alpha}{\alpha + \beta}$$

### Posterior Updating
Upon receiving verified task performance $y \in \{0, 1\}$:
- **Verified Success ($y = 1$):**
  $$\alpha' = \alpha + 1, \quad \beta' = \beta$$
- **Verified Failure / Rescue Required ($y = 0$):**
  $$\alpha' = \alpha, \quad \beta' = \beta + 1$$

## 2. Autonomy Dial Mapping (Levels 0 to 4)
| Estimated Probability | Recommended Autonomy Level | Level Name | Assistance Description |
| :---: | :---: | :--- | :--- |
| $P < 0.30$ | **Level 0** | Do it for me | Maximum AI help; executes full analysis directly |
| $0.30 \le P < 0.50$ | **Level 1** | Do + explain | High AI help; executes and explains methods/code |
| $0.50 \le P < 0.70$ | **Level 2** | Prompt me | Guided help; Socratic hints and next steps |
| $0.70 \le P < 0.85$ | **Level 3** | Check my work | Low AI help; student works, AI critiques code |
| $P \ge 0.85$ | **Level 4** | Hands-off | Learner independence; post-hoc assessment only |

## 3. Hysteresis & Evidence Requirements
To prevent level flapping and demoting a student based on a single weak attempt:
- **Promotion:** Requires $N \ge 2$ consecutive verified successful attempts.
- **Demotion:** Requires $N \ge 2$ consecutive verified unsuccessful attempts.
- **Decoupled Selection:** The learner or instructor may manually override the level; the system logs the recommendation alongside the selected level.

## 4. Model Calibration
Brier score is computed across repeated interaction trials:
$$E = (p - y)^2$$
$$\text{Brier Score} = \frac{1}{N} \sum_{i=1}^N (p_i - y_i)^2$$
