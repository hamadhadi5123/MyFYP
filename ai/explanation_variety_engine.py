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
        "title": "Missing Values Identification & Imputation",
        "procedural": {
            "summary": "Algorithmic decision tree for missing values and imputation",
            "content": """**Decision Pipeline:**
1. Calculate missingness fraction: `null_pct = df['col'].isnull().mean()`.
2. Check skewness: `skew = df['col'].skew()`.
3. If `abs(skew) < 0.5` (symmetric / Gaussian): Impute with **Mean**: `df['col'] = df['col'].fillna(df['col'].mean())`.
4. If `abs(skew) >= 0.5` (skewed / long tail): Impute with **Median**: `df['col'] = df['col'].fillna(df['col'].median())`.
5. Verify post-condition: `assert df['col'].isnull().sum() == 0`."""
        },
        "formulaic": {
            "summary": "Loss function minimization under L1 vs L2 norm",
            "content": """**Mathematical Basis of Central Tendency Imputation:**
The optimal constant $c^*$ depends on the penalized loss metric:
- **Mean Imputation** minimizes the quadratic squared error ($L_2$ Loss):
  $$c^* = \\arg\\min_c \\sum_{i=1}^N (x_i - c)^2 \\implies c^* = \\bar{x} = \\frac{1}{N} \\sum_{i=1}^N x_i$$
- **Median Imputation** minimizes the absolute deviation ($L_1$ Loss):
  $$c^* = \\arg\\min_c \\sum_{i=1}^N |x_i - c| \\implies c^* = \\text{Median}(X)$$
Under heavy skewness or Cauchy-like tails, $L_2$ loss over-weights outliers quadratically ($O(e^2)$), dragging the mean away from the true population bulk."""
        },
        "analogical": {
            "summary": "The Bill Gates in a Café Metaphor",
            "content": """**Bill Gates Walks Into a Café:**
Imagine 9 ordinary people in a café earning $50,000 each. 
If Bill Gates walks in, the **average (mean)** income jumps to $100 Million! If you impute a missing customer's income using the mean, you assume they are a multi-millionaire!
The **median** ignores extreme outliers and stays at $50,000. Median is resilient to the billionaires in your data."""
        },
        "visual": {
            "summary": "Distribution Shift Under Skew & State Transition",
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
**Tabular State Transition:**
```text
Before: [22,  NaN,  28,  30,  NaN]  -> Median = 28
After:  [22,  28*,  28,  30,  28*]  (* Imputed values)
```"""
        },
        "causal": {
            "summary": "First-principles downstream impact and variance shrinkage",
            "content": """**Downstream Causal Degradation:**
1. **Variance Shrinkage:** Mean imputation artificially reduces sample variance $\\sigma^2$, deflating standard errors and creating false statistical significance ($p$-hacking).
2. **Imbalance Masking:** If missingness is Not At Random (MNAR — e.g. sick patients skipping tests), naive imputation introduces severe structural selection bias."""
        }
    },

    "S2": {
        "title": "Duplicate Detection & Deduplication",
        "procedural": {
            "summary": "Deduplication verification workflow",
            "content": """**Verification Pipeline:**
1. Count exact duplicate rows: `n_dups = df.duplicated().sum()`.
2. Check business key duplicates (e.g. `['Name']`): `df.duplicated(subset=['Name']).sum()`.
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
   │   │ Repeated Rows (800) ◄──┼───┼── Spurious Probability Mass!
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

    "S3": {
        "title": "Datatype Conversion & String Cleaning",
        "procedural": {
            "summary": "String cleaning and numeric casting pipeline",
            "content": """**Cleaning Sequence:**
1. Inspect current column types: `df.dtypes` to confirm `object` / string representation.
2. Strip currency or non-numeric symbols: `df['Price'] = df['Price'].str.replace('$', '', regex=False)`.
3. Clean whitespace and delimiters: `df['Price'] = df['Price'].str.strip()`.
4. Cast to numeric float domain: `df['Price'] = df['Price'].astype(float)`.
5. Aggregate clean numerical values: `result = round(df['Price'].sum(), 2)`."""
        },
        "formulaic": {
            "summary": "Type domain mapping and algebraic closure",
            "content": """**Formal Type Coercion Mapping:**
Let raw column be a sequence of strings $\\mathbf{s} \\in \\Sigma^*$ over alphabet $\\Sigma$.
The cleansing transformation $f: \\Sigma^* \\to \\mathbb{R}$ maps strings to the real field:
$$f(s) = \\text{float}(\\text{regex\\_sub}(s, \\text{pattern}, \\text{""}))$$
Algebraic Closure: In $\\Sigma^*$, the operator $+$ represents string concatenation (`'$10' + '$20' = '$10$20'`). 
In target field $\\mathbb{R}$, $+$ represents field addition ($10.0 + 20.0 = 30.0$). Casting restores valid mathematical operators."""
        },
        "analogical": {
            "summary": "The Price Tag on Foreign Currency Metaphor",
            "content": """**Removing the Price Tags Before the Register:**
Imagine trying to deposit paper money into a banking ATM, but each dollar bill has a retail label taped across it. The ATM's optical scanner rejects every bill as invalid paper!
Stripping the `$` symbol and casting string to float is peeling off the non-numeric sticker so the arithmetic engine can recognize real money."""
        },
        "visual": {
            "summary": "Type Transition and Arithmetic Enabling",
            "content": """**Tabular Transformation Pipeline:**
```text
Raw Series:     ['$42.50',  '$18.00',  '$99.99']  (dtype: object / string)
                       │
   .str.replace('$', '')
                       ▼
Stripped Text:  ['42.50',   '18.00',   '99.99']   (dtype: object / string)
                       │
   .astype(float)      ▼
Numeric Tensor: [ 42.50,     18.00,     99.99]    (dtype: float64)
                       │
   .sum()              ▼
Calculated Result: 160.49                         (Math enabled!)
```"""
        },
        "causal": {
            "summary": "Downstream ML failure and dummy explosion",
            "content": """**Why uncleaned strings destroy downstream systems:**
1. **Silent Math Failures:** Computing mean, median, or correlation throws `TypeError: unsupported operand type`.
2. **Catastrophic Dummy Explosion:** If passed into automated ML encoders (e.g. OneHotEncoder), continuous numbers stored as strings are treated as distinct categories, generating thousands of sparse columns and causing out-of-memory crashes."""
        }
    },

    "S4": {
        "title": "GroupBy & Aggregation",
        "procedural": {
            "summary": "Split-apply-combine segment aggregation",
            "content": """**Execution Sequence:**
1. Identify segment key: categorical grouping column `df['Category']`.
2. Identify target metric: continuous value column `df['Amount']`.
3. Apply aggregation function: `grouped = df.groupby('Category')['Amount'].mean()`.
4. Query target group value: `result = round(grouped['Electronics'], 2)`."""
        },
        "formulaic": {
            "summary": "Partition conditional expectation and Law of Total Variance",
            "content": """**Mathematical Formulation:**
Let dataset $\\mathcal{D} = \\bigcup_{k=1}^K \\mathcal{G}_k$ be partitioned into $K$ mutually disjoint subsets by category $C$:
$$\\hat{\\mu}_k = \\mathbb{E}[Y \\mid C = k] = \\frac{1}{|\\mathcal{G}_k|} \\sum_{i \\in \\mathcal{G}_k} y_i$$
Law of Total Variance Decomposition:
$$\\text{Var}(Y) = \\mathbb{E}[\\text{Var}(Y \\mid C)] + \\text{Var}(\\mathbb{E}[Y \\mid C])$$
GroupBy isolates within-group variance from between-group variance."""
        },
        "analogical": {
            "summary": "Sorting Mail by Zip Code Metaphor",
            "content": """**Sorting Packages into Post Office Bins:**
If you want to know how fast mail gets delivered, calculating a single national average gives a distorted picture: fast urban deliveries mask slow rural routes.
GroupBy is like sorting mail into postal bins first, then calculating the delivery speed of each bin separately to see the true reality."""
        },
        "visual": {
            "summary": "Split-Apply-Combine Architecture",
            "content": """**Split-Apply-Combine Workflow:**
```text
Dataset:
[Cat: A, Val: 10]
[Cat: B, Val: 40]  ──►  SPLIT BY CATEGORY
[Cat: A, Val: 30]
[Cat: B, Val: 60]
                          ┌── Group A: [10, 30] ──► APPLY .mean() ──► [20.0]
                          │
                          └── Group B: [40, 60] ──► APPLY .mean() ──► [50.0]
                                                        │
                                                 COMBINE ──► Series(A: 20.0, B: 50.0)
```"""
        },
        "causal": {
            "summary": "Simpson's Paradox and confounder resolution",
            "content": """**Preventing Simpson's Paradox:**
A treatment may appear ineffective when looking at the whole population, but when you group by age (e.g. young vs elderly), it is highly effective in both groups!
Lumping all records together creates confounding bias. GroupBy reveals true conditional effects that population aggregates hide or invert."""
        }
    },

    "S5": {
        "title": "Outlier Detection & Filtering",
        "procedural": {
            "summary": "Interquartile Range (IQR) and threshold filtering",
            "content": """**Filtering Workflow:**
1. Compute first and third quartiles: `q25 = df['Value'].quantile(0.25)`, `q75 = df['Value'].quantile(0.75)`.
2. Compute IQR spread: `iqr = q75 - q25`.
3. Define Tukey fence thresholds: `lower = q25 - 1.5 * iqr`, `upper = q75 + 1.5 * iqr`.
4. Filter anomalous observations: `clean_df = df[(df['Value'] >= lower) & (df['Value'] <= upper)]` or `df[df['Value'] <= 100]`."""
        },
        "formulaic": {
            "summary": "Tukey's Fences vs Z-Score Breakdown Point",
            "content": """**Mathematical Formulation:**
$$\\text{IQR} = Q_3 - Q_1$$
$$\\text{Inner Fences: } [Q_1 - 1.5 \\cdot \\text{IQR}, \\; Q_3 + 1.5 \\cdot \\text{IQR}]$$
$$\\text{Outer Fences: } [Q_1 - 3.0 \\cdot \\text{IQR}, \\; Q_3 + 3.0 \\cdot \\text{IQR}]$$
Breakdown Point Comparison:
- Sample Mean $\\bar{x}$ and Std Dev $\\sigma$ have a breakdown point of $\\frac{1}{N} \\to 0\\%$ (a single infinite outlier corrupts both).
- Quartiles $Q_1, Q_3$ have a high breakdown point of $25\\%$, making Tukey fences robust against heavy-tailed contamination."""
        },
        "analogical": {
            "summary": "The Stadium Decibel Meter Metaphor",
            "content": """**The Air Horn Next to the Sound Meter:**
If 50,000 sports fans are cheering at a steady 85 dB, and one fan right next to the decibel microphone blows a 250 dB air horn, reporting the average volume as 150 dB is absurd!
Outlier filtering recognizes that the single 250 dB reading is an anomalous sensor glitch and removes it so the real crowd volume can be heard."""
        },
        "visual": {
            "summary": "Boxplot Anatomy and Tukey Fences",
            "content": """**Boxplot Five-Number Summary Anatomy:**
```text
               Q1 - 1.5*IQR          Q1        Median      Q3          Q3 + 1.5*IQR
Outlier           Whisker       25th Pct     50th Pct   75th Pct         Whisker        Outlier
   *          ├────────────────────┬───────────┼──────────┬─────────────────┤          *
                                   │  ◄───────IQR───────► │
                                   └──────────────────────┘
Data points falling outside the whiskers are flagged as anomalous and filtered.
```"""
        },
        "causal": {
            "summary": "Ordinary Least Squares (OLS) quadratic tilt",
            "content": """**Downstream Catastrophe on Machine Learning:**
Ordinary Least Squares (OLS) regression minimizes squared errors $\\sum (y_i - \\hat{y}_i)^2$.
Because errors are squared ($O(e^2)$), a single outlier with an error of 100 exerts 10,000 times more influence on the line than a point with an error of 1! The regression line tilts violently toward the outlier, destroying predictive accuracy for 99.9% of normal observations."""
        }
    },

    "S6": {
        "title": "Feature Scaling & Normalization",
        "procedural": {
            "summary": "Min-Max scaling and bound verification",
            "content": """**Scaling Sequence:**
1. Extract feature extrema: `v_min = df['Feature'].min()`, `v_max = df['Feature'].max()`.
2. Calculate range denominator: `range_val = v_max - v_min`.
3. Apply Min-Max transformation: `df['Feature'] = (df['Feature'] - v_min) / range_val`.
4. Verify post-condition bounds: `assert df['Feature'].min() == 0.0 and df['Feature'].max() == 1.0`."""
        },
        "formulaic": {
            "summary": "Min-Max domain mapping and Euclidean distance invariance",
            "content": """**Mathematical Formulation:**
Min-Max Normalization maps arbitrary feature domain $\\mathcal{X} \\subset \\mathbb{R}$ onto unit interval $[0, 1]$:
$$x' = \\frac{x - x_{\\min}}{x_{\\max} - x_{\\min}} \\in [0, 1]$$
Euclidean Metric Distortion:
$$d(\\mathbf{u}, \\mathbf{v}) = \\sqrt{\\sum_{j=1}^D (u_j - v_j)^2}$$
If feature $j$ is measured in thousands (Salary: $50,000 \\to 120,000$) and feature $k$ in single digits (Experience: $1 \\to 10$), the squared differences of feature $j$ dominate the metric ($10^8 \\gg 10^2$), making feature $k$ mathematically invisible to clustering (K-Means) and KNN algorithms."""
        },
        "analogical": {
            "summary": "Comparing House Square Footage vs Bedrooms Metaphor",
            "content": """**Measuring Distance in Miles vs Millimeters:**
Imagine an algorithm evaluating houses based on two numbers: Square Footage (2,000 sq ft) and Number of Bedrooms (4).
If unscaled, a difference of 200 sq ft will seem 200 times more important than having 2 extra bedrooms!
Normalizing both numbers between 0 and 1 scales them onto an equal playing field so the algorithm can evaluate bedrooms and square feet fairly."""
        },
        "visual": {
            "summary": "State Transformation and Gradient Descent Geometry",
            "content": """**Gradient Descent Optimization Surface:**
```text
Raw Feature:     [ 10.0,    25.0,    50.0,    100.0 ]   (Min = 10.0, Max = 100.0)
                        │
   x_norm = (x - 10.0) / 90.0
                        ▼
Scaled Domain:   [ 0.00,    0.167,   0.444,   1.000 ]   (Strictly inside [0.0, 1.0])

Loss Surface Topography:
Unscaled: Highly elongated ellipse -> Gradient oscillates violently back and forth
Scaled:   Symmetric circular bowl  -> Gradient marches directly to minimum in few steps
```"""
        },
        "causal": {
            "summary": "Gradient descent oscillation and numerical instability",
            "content": """**Why unscaled data breaks gradient descent:**
Features with large scales create steep cliffs in the loss surface, while features with small scales create nearly flat plateaus (ill-conditioned Hessian matrix).
The optimizer oscillates erratically across the steep dimension while barely moving along the flat one, requiring tiny learning rates and 100x more epochs, or suffering gradient explosion."""
        }
    },

    "DATASET_INSPECTION": {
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

    "CORRELATION_CAUSATION": {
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
