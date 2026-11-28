"""
Explanation-Variety Engine for DataMind (Approach B).
The Swarm Repurposed: On confusion or demand, generates 5 parallel explanations
grounded in distinct cognitive mental models:
1. Procedural: Step-by-step algorithmic recipes
2. Formulaic: Mathematical equations and loss functions
3. Analogical: Real-world metaphors and intuitions
4. Visual: Spatial distributions, ASCII diagrams, and geometric shapes
5. Causal: First-principles reasoning and downstream statistical impacts

Integrates with Part A: Calibrated to active Autonomy Level (skeletons at Level 2, no leaks at Level 3/4).
"""

from typing import Dict, Any, List, Optional
import html

from learner.pheromone_scoreboard import MODALITIES, MODALITY_METADATA


CANONICAL_EXPLANATION_BANK: Dict[str, Dict[str, Dict[str, str]]] = {
    "S1": {
        "title": "Dataset Inspection & Schema Understanding",
        "procedural": {
            "summary": "Step-by-step diagnostic inspection pipeline",
            "content": """**Execution Workflow:**
1. Call `df.shape` to check dimension `(N_rows, N_cols)` before loading into memory.
2. Inspect column types with `df.dtypes` — look for numerical columns mistakenly parsed as `object` (string).
3. View boundary samples: `df.head(3)` for format and `df.tail(3)` for trailing footer corruption.
4. Check summary counts with `df.info(show_counts=True)` to spot unindexed sparse rows."""
        },
        "formulaic": {
            "summary": "Matrix dimensionality and column space representation",
            "content": """**Formal Definition:**
A dataset is a structured design matrix $\\mathbf{X} \\in \\mathbb{R}^{N \\times D}$ with row vectors $\\mathbf{x}_i \\in \\mathbb{R}^D$:
$$\\text{dim}(\\mathbf{X}) = (N, D), \\quad \\text{where } N = |\\text{samples}|, \\; D = |\\text{features}|$$
A feature $f_j$ has datatype domain $\\mathcal{D}_j$:
$$\\mathcal{D}_j \\in \\{\\mathbb{R}, \\; \\mathbb{Z}, \\; \\{0, 1\\}, \\; \\text{Categorical}\\}$$
Mismatched casting occurs when $\\exists x_{i,j} \\notin \\mathcal{D}_j$, causing vectorization degradation."""
        },
        "analogical": {
            "summary": "The Blueprint / Cargo Manifest Metaphor",
            "content": """**Think of a Shipping Cargo Manifest:**
Before unloading a cargo plane, a harbor master doesn't open every crate. They inspect the *manifest*: How many containers are there? Are the fragile items labeled correctly, or did customs mark a box of electronics as 'bananas'? 
Checking `shape` and `dtypes` is reading the manifest so you don't break fragile tools later."""
        },
        "visual": {
            "summary": "ASCII Grid Matrix Representation",
            "content": """**Data Layout Geometry:**
```text
           [Feature 1]   [Feature 2]  ...  [Feature D]
Row 1   -> |   34.2    |    'Yes'   |     |   1200.5  |
Row 2   -> |   19.0    |    'No'    |     |    850.0  |
...
Row N   -> |   52.8    |    'Yes'   |     |   3100.2  |
           --------------------------------------------
           Shape: (N rows × D columns)
           Memory Footprint = N × D × sizeof(dtype)
```"""
        },
        "causal": {
            "summary": "First-principles downstream impact",
            "content": """**Why this matters downstream:**
If a numerical column containing commas (e.g. `'1,200'`) is ingested as `object` (string):
1. **Mathematical operations fail:** Computing mean or correlation throws `TypeError`.
2. **Silent Model Bug:** High-cardinality strings passed into ML models cause massive memory blowups or get treated as categorical dummies, destroying statistical significance."""
        }
    },

    "S2": {
        "title": "Missing Values & Imputation Strategy",
        "procedural": {
            "summary": "Algorithmic decision tree for imputation",
            "content": """**Decision Pipeline:**
1. Calculate missingness fraction: `null_pct = df['col'].isnull().mean()`.
2. If `null_pct > 0.60`: Drop column (insufficient signal) or add binary missingness indicator.
3. Check skewness: `skew = df['col'].skew()`.
4. If `abs(skew) < 0.5` (symmetric / Gaussian): Impute with **Mean**.
5. If `abs(skew) >= 0.5` (skewed / long tail): Impute with **Median**."""
        },
        "formulaic": {
            "summary": "Loss function minimization under L1 vs L2 norm",
            "content": """**Mathematical Basis of Central Tendency Imputation:**
The optimal constant $c^*$ depends on the penalized loss metric:
- **Mean Imputation** minimizes the quadratic squared error ($L_2$ Loss):
  $$c^* = \\arg\\min_c \\sum_{i=1}^N (x_i - c)^2 \\implies c^* = \\bar{x} = \\frac{1}{N} \\sum_{i=1}^N x_i$$
- **Median Imputation** minimizes the absolute deviation ($L_1$ Loss):
  $$c^* = \\arg\\min_c \\sum_{i=1}^N |x_i - c| \\implies c^* = \\text{Median}(X)$$
Under heavy skewness or Cauchy-like tails, $L_2$ loss over-weights outliers quadratically ($O(e^2)$), biasing the mean."""
        },
        "analogical": {
            "summary": "The Bill Gates in a Bar Metaphor",
            "content": """**Bill Gates Walks Into a Bar:**
Imagine 9 ordinary people in a café earning $50,000 each. 
If Bill Gates walks in, the **average (mean)** income jumps to $100 Million! If you impute a missing customer's income using the mean, you assume they are a multi-millionaire!
The **median** ignores extreme outliers and stays at $50,000. Median is resilient to the billionaires in your data."""
        },
        "visual": {
            "summary": "Right-Skewed Tail Distortion Diagram",
            "content": """**Distribution Shift Under Skew:**
```text
Count
  ▲        Peak (Mode)
  │         │
  │        ┌┴┐        Median (50th percentile)
  │       ┌┘ └┐         │
  │      ┌┘   └┐        │       Mean (Pulled by Outliers!)
  │     ┌┘     └┐       ▼         ▼
  │   ┌─┘       └───────┼─────────┼───────────► Value
  └───┴─────────────────┴─────────┴─────────────
          Dense Bulk                 Extreme Tail
```
Notice how the long tail pulls the Mean far to the right, while the Median stays firmly inside the dense population bulk."""
        },
        "causal": {
            "summary": "First-principles downstream impact",
            "content": """**Downstream Causal Degradation:**
1. **Variance Shrinkage:** Mean imputation artificially reduces sample variance $\\sigma^2$, deflating standard errors and creating false statistical significance ($p$-hacking).
2. **Imbalance Masking:** If missingness is Not At Random (MNAR — e.g. sick patients skipping tests), naive imputation introduces severe structural selection bias."""
        }
    },

    "S3": {
        "title": "Duplicate Detection & Deduplication",
        "procedural": {
            "summary": "Deduplication verification workflow",
            "content": """**Verification Pipeline:**
1. Count exact duplicate rows: `n_dups = df.duplicated().sum()`.
2. Check business key duplicates (e.g. `['user_id', 'timestamp']`): `df.duplicated(subset=...).sum()`.
3. Verify impact before dropping: compare dataset length and metric distributions.
4. Remove duplicates cleanly: `df_clean = df.drop_duplicates(keep='first')`."""
        },
        "formulaic": {
            "summary": "Set cardinality and probability mass inflation",
            "content": """**Formal Formulation:**
Let dataset $\\mathcal{D}$ be a multiset of tuples $\\{\\mathbf{x}_1, \\dots, \\mathbf{x}_N\\}$.
A row $\\mathbf{x}_i$ is an exact duplicate if:
$$\\exists j \\neq i \\text{ such that } \\mathbf{x}_i = \\mathbf{x}_j$$
If duplicate multiplicity is $k_i > 1$, empirical probability mass is inflated:
$$\\hat{P}(\\mathbf{x}_i) = \\frac{k_i}{N} > P(\\mathbf{x}_i)$$
This distorts maximum likelihood estimates and artificially narrows confidence intervals by factor $\\sqrt{k_i}$."""
        },
        "analogical": {
            "summary": "The Double-Voter Ballot Box Metaphor",
            "content": """**Ballot Stuffing in an Election:**
Imagine an election where 20 voters accidentally submit their identical ballot twice. If you tally the votes without deduplicating, their preferences are counted with double weight!
Duplicate rows in data are accidental ballot-stuffing that rigs your statistics."""
        },
        "visual": {
            "summary": "Multiset Venn Deduplication",
            "content": """**Data Overlap Geometry:**
```text
   Raw Dataset [N = 10,000]
   ┌────────────────────────────────┐
   │ Unique Observations (9,200)    │
   │                                │
   │   ┌────────────────────────┐   │
   │   │ Repeated Rows (800) ◄──┼───┼── Spurious Mass!
   │   └────────────────────────┘   │
   └────────────────────────────────┘
   After .drop_duplicates():
   Cardinality restored: |D| = 9,200 unique rows
```"""
        },
        "causal": {
            "summary": "Data leakage and cross-validation contamination",
            "content": """**Downstream ML Catastrophe (Data Leakage):**
If duplicate records exist before performing train/test split:
Identical twins of test-set rows will land in the training set!
The model will memorize training rows and achieve 99% test accuracy, but fail completely when deployed in the real world."""
        }
    },

    "S4": {
        "title": "Descriptive Statistics & Central Tendency",
        "procedural": {
            "summary": "Comprehensive statistical summary sequence",
            "content": """**Summary Sequence:**
1. Generate five-number summary: `df.describe().T`.
2. Compute interquartile range: `IQR = df['col'].quantile(0.75) - df['col'].quantile(0.25)`.
3. Check coefficient of variation: $CV = \\frac{\\sigma}{\\mu}$ to compare variability across different scales.
4. Calculate skewness and kurtosis: `df['col'].skew()` and `df['col'].kurtosis()`."""
        },
        "formulaic": {
            "summary": "Statistical moments of continuous distributions",
            "content": """**Higher-Order Moment Equations:**
- **1st Moment (Mean):** $\\mu = \\mathbb{E}[X]$
- **2nd Central Moment (Variance):** $\\sigma^2 = \\mathbb{E}[(X - \\mu)^2]$
- **3rd Standardized Moment (Skewness):**
  $$\\tilde{\\mu}_3 = \\mathbb{E}\\left[\\left(\\frac{X - \\mu}{\\sigma}\\right)^3\\right]$$
  $\\tilde{\\mu}_3 > 0 \\implies$ right/positive tail; $\\tilde{\\mu}_3 < 0 \\implies$ left/negative tail.
- **4th Standardized Moment (Kurtosis):**
  $$\\tilde{\\mu}_4 = \\mathbb{E}\\left[\\left(\\frac{X - \\mu}{\\sigma}\\right)^4\\right]$$"""
        },
        "analogical": {
            "summary": "The Seesaw Center-of-Mass Metaphor",
            "content": """**The Children's Seesaw:**
Think of a seesaw on a playground:
- The **Mean** is the fulcrum balance point. If a heavy adult sits at the far end, the fulcrum must move a lot to balance the board.
- The **Median** is simply the middle kid in line, regardless of how much anyone weighs.
- The **Standard Deviation** is how widely scattered the children are along the seesaw board."""
        },
        "visual": {
            "summary": "Boxplot Five-Number Summary Anatomy",
            "content": """**Boxplot Anatomy:**
```text
               Q1 - 1.5*IQR          Q1        Median      Q3          Q3 + 1.5*IQR
Outlier           Whisker       25th Pct     50th Pct   75th Pct         Whisker        Outlier
   *          ├────────────────────┬───────────┼──────────┬─────────────────┤          *
                                   │  ◄───────IQR───────► │
                                   └──────────────────────┘
```"""
        },
        "causal": {
            "summary": "Why parametric assumptions break pipelines",
            "content": """**Why parametric assumptions fail:**
Using Mean and Standard Deviation assumes underlying normality. If the distribution is power-law (e.g. website traffic or incomes), $95\\%$ of observations do NOT fall within $\\mu \\pm 2\\sigma$. Relying on standard deviation leads to gross underestimation of catastrophic risk."""
        }
    },

    "S5": {
        "title": "Data Visualization & Distribution Mapping",
        "procedural": {
            "summary": "Chart selection decision tree",
            "content": """**Chart Mapping Rules:**
1. Single Continuous Variable $\\to$ **Histogram with KDE** or **Box Plot**.
2. Continuous vs Categorical $\\to$ **Violin Plot** or **Grouped Box Plot**.
3. Continuous vs Continuous $\\to$ **Scatter Plot** with trendline.
4. Categorical Count $\\to$ **Bar Chart** (Never use 3D pie charts)."""
        },
        "formulaic": {
            "summary": "Kernel density estimation and bandwidth optimization",
            "content": """**Kernel Density Estimation (KDE):**
$$\\hat{f}_h(x) = \\frac{1}{Nh} \\sum_{i=1}^N K\\left(\\frac{x - x_i}{h}\\right)$$
Where $K(\\cdot)$ is standard Gaussian kernel:
$$K(u) = \\frac{1}{\\sqrt{2\\pi}} e^{-\\frac{1}{2}u^2}$$
Bandwidth $h$ governs the bias-variance tradeoff: small $h$ causes high variance (overfitting spikes); large $h$ causes high bias (oversmoothed density)."""
        },
        "analogical": {
            "summary": "The Topographic Mountain Map Metaphor",
            "content": """**Looking at Mountains from Above:**
A single summary number (like 'average elevation = 500m') tells you nothing about whether you're standing on a flat plateau or surrounded by deadly cliffs!
A visualization (KDE / Histogram) is a topographic map that reveals the peaks, valleys, and chasms that summary numbers hide."""
        },
        "visual": {
            "summary": "Bimodal vs Unimodal Density Geometry",
            "content": """**Anscombe's Warning: Same Mean, Completely Different Reality!**
```text
Density                Density
  ▲                      ▲
  │        ┌───┐         │      ┌─┐       ┌─┐
  │       ┌┘   └┐        │     ┌┘ └┐     ┌┘ └┐
  │     ┌─┘     └─┐      │   ┌─┘   └─────┘   └─┐
  └───┴─────────────►    └───┴─────────────────►
      Unimodal (Mean=50)       Bimodal (Mean=50, but nobody is at 50!)
```"""
        },
        "causal": {
            "summary": "Cognitive visual bandwidth and hallucination prevention",
            "content": """**Preventing Analytical Blindness:**
Anscombe's Quartet proved that datasets with identical mean, variance, correlation, and regression lines can have completely different structures (curves, clusters, single outliers). Plotting data before modeling is your only safeguard against deceptive aggregate metrics."""
        }
    },

    "S6": {
        "title": "Correlation vs Causation & Fallacy Detection",
        "procedural": {
            "summary": "Spurious correlation audit procedure",
            "content": """**Causal Audit Procedure:**
1. Compute correlation matrix: `df.corr(method='pearson')`.
2. Flag high associations ($|r| > 0.70$).
3. Identify lurking confounders: Is there an unmeasured shared driver (e.g. time, population, seasonality)?
4. Test for reverse causality: Does $Y$ precede $X$ in chronological time?
5. Formulate disclaimer: Never claim $X$ causes $Y$ from cross-sectional observational data alone."""
        },
        "formulaic": {
            "summary": "Pearson coefficient and Pearl's do-calculus",
            "content": """**Pearson Linear Correlation vs Causal Intervention:**
$$\\rho_{X,Y} = \\frac{\\text{Cov}(X, Y)}{\\sigma_X \\sigma_Y} = \\frac{\\mathbb{E}[(X - \\mu_X)(Y - \\mu_Y)]}{\\sqrt{\\mathbb{E}[(X - \\mu_X)^2] \\mathbb{E}[(Y - \\mu_Y)^2]}}$$
Under Judea Pearl's Causal Framework:
$$\\text{Correlation: } P(Y \\mid X = x) \\neq \\text{Causation: } P(Y \\mid \\text{do}(X = x))$$
If a lurking confounder $Z$ exists ($X \\leftarrow Z \\to Y$), the observational association $\\rho_{X,Y} \\neq 0$ even though the true causal effect $\\frac{\\partial \\mathbb{E}[Y \\mid \\text{do}(X)]}{\\partial X} = 0$."""
        },
        "analogical": {
            "summary": "Ice Cream Sales and Drowning Incidents",
            "content": """**The Ice Cream and Shark Attacks Metaphor:**
In summer, ice cream sales and drowning incidents correlate at $r = 0.89$!
Does eating ice cream cause swimmers to drown? Does drowning make surviving friends buy ice cream?
Neither! The lurking variable is **Hot Summer Weather**. Heat causes more people to buy ice cream AND causes more people to swim."""
        },
        "visual": {
            "summary": "Confounder Fork Directed Acyclic Graph (DAG)",
            "content": """**Causal Fork Structure:**
```text
             [Confounder Z: Summer Heat]
                     ┌────────┴────────┐
                     ▼                 ▼
          [X: Ice Cream Sales]    [Y: Drowning Incidents]
                     :                 :
                     · · · · · · · · · ·
                     Spurious Correlation (r = 0.89)
                     Zero Causal Connection!
```"""
        },
        "causal": {
            "summary": "Enterprise decision disaster prevention",
            "content": """**The Business Disaster of Confusing Correlation with Causation:**
If an enterprise sees a correlation between app notifications and churn, and concludes notifications cause churn, they might disable alerts. In reality, frustrated users open settings and see notifications right before leaving. Disabling alerts destroys user retention without addressing the root problem."""
        }
    }
}


class ExplanationVarietyEngine:
    """Coordinates generation and delivery of parallel multi-agent explanations."""

    def __init__(self):
        self.bank = CANONICAL_EXPLANATION_BANK

    def generate_parallel_explanations(
        self,
        skill_code: str,
        autonomy_level: int = 1,
        query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate all 5 parallel explanations for the requested skill.
        Enforces Autonomy Dial constraints (Level 2 receives scaffolded versions).
        """
        skill_data = self.bank.get(skill_code, self.bank["S2"])
        title = skill_data.get("title", f"Analytical Guidance for {skill_code}")

        explanations = {}
        for mod in MODALITIES:
            mod_data = skill_data.get(mod, {
                "summary": f"{MODALITY_METADATA[mod]['name']} perspective",
                "content": "Explanation being calibrated for active dataset context."
            })

            content = mod_data["content"]
            # Scaffolding Adaptation for Level 2 (Prompt Me):
            # If procedural explanation contains full code, mask it with scaffolding holes
            if autonomy_level == 2 and mod == "procedural":
                content = (
                    "**Scaffolded Task Skeleton (Complete the missing components):**\n"
                    + content.replace("df.describe().T", "df.describe().___()")
                             .replace("df.drop_duplicates(keep='first')", "df.drop_duplicates(subset=___, keep=___)")
                             .replace(".fillna(df['col'].median())", ".fillna(df['col'].___())")
                )
            elif autonomy_level in (3, 4) and mod == "procedural":
                # At Level 3 and 4, procedural shows only conceptual steps without runnable code
                content = "**Verification Checklist:**\n- Verify variable types\n- Apply domain bounds\n- Test edge cases before committing"

            explanations[mod] = {
                "modality": mod,
                "name": MODALITY_METADATA[mod]["name"],
                "icon": MODALITY_METADATA[mod]["icon"],
                "badge_color": MODALITY_METADATA[mod]["badge_color"],
                "learning_style": MODALITY_METADATA[mod]["learning_style"],
                "summary": mod_data.get("summary", ""),
                "content": content
            }

        return {
            "skill_code": skill_code,
            "title": title,
            "autonomy_level": autonomy_level,
            "modalities": explanations
        }
