"""
Beta-Binomial Bayesian Learner Model for DataMind.
Calculates point estimates of success probability and conjugate posterior updates
from verified student problem-solving attempts.

Academic Note:
DataMind implements a Beta-Binomial conjugate model rather than standard 4-parameter
Hidden Markov Bayesian Knowledge Tracing (BKT: p_transit, p_guess, p_slip, p_init).
This guarantees deterministic parameter updates, explicit prior weighting (alpha=2, beta=2),
and interpretable posterior estimation P(Success) = alpha / (alpha + beta).
"""

from typing import Tuple, Optional


DEFAULT_PRIOR_ALPHA = 2.0
DEFAULT_PRIOR_BETA = 2.0
DEFAULT_DECAY_LAMBDA = 0.92  # Recency weighting: discounts historical evidence by 8% per attempt

# Asymmetric Task Difficulty Multipliers:
# - Succeeding on a Hard task (Tier 3) provides strong positive evidence (+1.30 alpha).
# - Failing a Hard task (Tier 3) is expected/common, so it incurs mild penalty (+0.85 beta).
# - Failing an Easy task (Tier 1) provides strong diagnostic signal of deficit (+1.30 beta).
# - Succeeding on an Easy task (Tier 1) provides only mild confirmation (+0.85 alpha).
DIFFICULTY_SUCCESS_WEIGHTS = {
    1: 0.85,  # Tier 1 (Easy / Foundational)
    2: 1.00,  # Tier 2 (Medium / Standard)
    3: 1.30   # Tier 3 (Hard / Advanced reasoning)
}

DIFFICULTY_FAILURE_WEIGHTS = {
    1: 1.30,  # Tier 1 (Easy failure is highly informative of knowledge gaps)
    2: 1.00,  # Tier 2 (Medium)
    3: 0.85   # Tier 3 (Hard failure is expected)
}

# Legacy mapping for backwards compatibility
DIFFICULTY_WEIGHTS = DIFFICULTY_SUCCESS_WEIGHTS


def calculate_probability(alpha: float, beta: float) -> float:
    """
    Calculate point estimate of success probability under Beta distribution:
    P(Success) = alpha / (alpha + beta)
    """
    total = alpha + beta
    if total <= 0:
        return 0.50
    return round(alpha / total, 4)


def update_beta_binomial(
    alpha: float,
    beta: float,
    success: bool,
    weight: Optional[float] = None,
    task_difficulty: int = 2,
    decay_lambda: float = DEFAULT_DECAY_LAMBDA,
    prior_alpha: float = DEFAULT_PRIOR_ALPHA,
    prior_beta: float = DEFAULT_PRIOR_BETA
) -> Tuple[float, float, float]:
    """
    Update Beta parameters via Bayesian-inspired weighted evidence accumulation:
    1. Recency Exponential Decay (λ): Discounts past evidence towards baseline prior.
    2. Asymmetric Difficulty Weighting (w):
       - Tier 1: Succ=+0.85, Fail=+1.30
       - Tier 2: Succ=+1.00, Fail=+1.00
       - Tier 3: Succ=+1.30, Fail=+0.85

    Equations:
      α_decayed = α0 + λ * (α - α0)
      β_decayed = β0 + λ * (β - β0)
      α' = α_decayed + (w_succ if success else 0)
      β' = β_decayed + (0 if success else w_fail)

    Returns:
      (new_alpha, new_beta, new_probability)
    """
    # 1. Apply exponential recency decay towards baseline prior
    clamped_decay = max(0.5, min(1.0, decay_lambda))
    alpha_excess = max(0.0, alpha - prior_alpha)
    beta_excess = max(0.0, beta - prior_beta)

    decayed_alpha = prior_alpha + (clamped_decay * alpha_excess)
    decayed_beta = prior_beta + (clamped_decay * beta_excess)

    # 2. Determine asymmetric evidence weight
    if weight is not None:
        eff_weight = max(0.1, float(weight))
    else:
        if success:
            eff_weight = DIFFICULTY_SUCCESS_WEIGHTS.get(task_difficulty, 1.0)
        else:
            eff_weight = DIFFICULTY_FAILURE_WEIGHTS.get(task_difficulty, 1.0)

    if success:
        new_alpha = round(decayed_alpha + eff_weight, 4)
        new_beta = round(decayed_beta, 4)
    else:
        new_alpha = round(decayed_alpha, 4)
        new_beta = round(decayed_beta + eff_weight, 4)

    prob = calculate_probability(new_alpha, new_beta)
    return new_alpha, new_beta, prob

