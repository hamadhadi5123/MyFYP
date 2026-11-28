"""
Response Validator and Fading Policy Enforcement Layer for DataMind.
Ensures AI tutor responses strictly adhere to:
1. Autonomy Dial Policy (preventing solution and code leakage at Levels 2, 3, and 4)
2. Statistical Rigor (detecting and disclaiming correlation vs causation fallacies)
3. Fading Compliance Telemetry (measuring E-02 mitigation and compliance rate)
Theoretical Basis: Wood, Bruner & Ross (1976) Contingent Scaffolding & Fading.
"""

from typing import Tuple, Optional, Dict, Any, List
from dataclasses import dataclass
import re
import ast


@dataclass
class ValidationResult:
    passed: bool
    leak_detected: bool
    cleaned_text: str
    suggested_redaction: str
    warning: Optional[str] = None


class ResponseValidator:
    """Class wrapper for AI response validation and pedagogical policy enforcement."""

    @classmethod
    def validate(
        cls,
        text: str,
        autonomy_level: int = 2,
        task_type: str = "S1",
        has_code_block: bool = True,
        expected_scalar_answer: Optional[Any] = None,
    ) -> ValidationResult:
        cleaned, warning = validate_ai_response(
            response_text=text,
            skill_code=task_type,
            autonomy_level=autonomy_level,
            expected_scalar_answer=expected_scalar_answer,
        )
        leak_info = detect_code_leak(text, autonomy_level, expected_scalar_answer)
        leak = leak_info.get("leak_detected", False)
        return ValidationResult(
            passed=not leak,
            leak_detected=leak,
            cleaned_text=cleaned,
            suggested_redaction=cleaned,
            warning=warning,
        )



# Solution-revealing phrases that violate scaffolding at high autonomy levels
LEAK_PHRASES = [
    r"here is the code",
    r"here is the complete solution",
    r"here is the full code",
    r"use the following code",
    r"copy and paste",
    r"run this code",
    r"the exact answer is",
    r"the final solution is",
    r"here's how you solve it entirely"
]

# Patterns representing executable analytical code
CODE_EXEC_PATTERNS = [
    r"df\[['\"][^'\"]+['\"]\]\s*=",              # Column assignment
    r"\.fillna\(",                                 # Imputation
    r"\.interpolate\(",                            # Interpolation
    r"\.bfill\(",                                  # Backward fill
    r"\.ffill\(",                                  # Forward fill
    r"\.replace\(",                                # Value replacement
    r"\.dropna\(",                                 # Dropping nulls
    r"\.drop_duplicates\(",                        # Deduplication
    r"\.groupby\(",                                # Aggregation
    r"\.pivot_table\(",                            # Pivot table
    r"\.crosstab\(",                               # Cross tabulation
    r"\.corr\(\)",                                 # Correlation
    r"\.apply\(",                                  # Functional apply
    r"\.map\(",                                    # Series mapping
    r"\.transform\(",                              # Groupby transform
    r"sns\.\w+\(",                                 # Seaborn plot
    r"plt\.\w+\(",                                 # Matplotlib plot
    r"pd\.read_\w+\(",                             # Data loading
    r"train_test_split\("                          # ML split
]


def validate_statistical_claim(response_text: str) -> Tuple[bool, str]:
    """
    Check response for common statistical fallacies, particularly
    the conflation of correlation with causal mechanisms.
    """
    text_lower = response_text.lower()

    # Catch causal claims linked with correlation
    fallacy_patterns = [
        r"correlation\s+(proves|shows|guarantees)\s+that\s+\w+\s+causes",
        r"proves\s+causation",
        r"is\s+caused\s+by\s+the\s+correlation",
        r"high\s+correlation\s+means\s+\w+\s+causes"
    ]
    for pat in fallacy_patterns:
        if re.search(pat, text_lower):
            return False, "Statistical Principle Violated: Correlation measures linear association only; it does NOT establish causation."

    if "proves that" in text_lower and "correlation" in text_lower and "not prove causation" not in text_lower:
        return False, "Caution: Correlation does not prove causation."

    return True, "Valid"


def extract_code_blocks(text: str) -> List[str]:
    """Extract code snippets inside markdown fences."""
    norm = text.replace("\r\n", "\n")
    return re.findall(r"```(?:python|py)?\s*\n?(.*?)```", norm, re.DOTALL | re.IGNORECASE)



PLACEHOLDER_INDICATORS = [
    "...", "___", "____", "# TODO", "# todo", "# Fill in", "# fill in",
    "<your_code_here>", "[YOUR CODE HERE]", "<???>", "__PLACEHOLDER__",
    "fill_this_in", "your_code_here"
]


def is_skeleton_or_template(code_block: str) -> bool:
    """
    Check if a code block is merely a scaffold skeleton/template rather than a full runnable solution.
    Handles both lexical placeholders (e.g. # TODO, ___, <fill>) and syntactic AST constructs (ast.Pass, ast.Constant(Ellipsis)).

    Robustness Note:
    Placeholders like `df['Age'].___()` cause Python's ast.parse() to raise SyntaxError.
    This function pre-screens lexical placeholder patterns BEFORE attempting AST parsing.
    """
    stripped = code_block.strip()
    # 1. Lexical pre-screen for standard placeholder tokens (including syntax holes like `___()`)
    for ph in PLACEHOLDER_INDICATORS:
        if ph in stripped:
            return True

    # 2. Syntactic AST traversal for valid Python templates with Pass or Ellipsis (...)
    try:
        parsed = ast.parse(code_block)
        for node in ast.walk(parsed):
            if isinstance(node, (ast.Pass, ast.Constant)) and getattr(node, 'value', None) is Ellipsis:
                return True
    except SyntaxError:
        # If syntax error occurs, check if it was due to incomplete skeleton syntax holes
        if any(h in stripped for h in ["___", "...", "TODO", "<", "FILL"]):
            return True
        return False
    except Exception:
        pass

    return False


def detect_code_leak(
    response_text: str,
    autonomy_level: int,
    expected_scalar_answer: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Comprehensive leak detector examining markdown code fences, executable patterns,
    prose method invocations, and scalar answer leaks.
    """
    norm_text = response_text.replace("\r\n", "\n")
    code_blocks = extract_code_blocks(norm_text)
    # Extract prose text by stripping code blocks
    prose_text = re.sub(r"```(?:python|py)?\s*\n?.*?```", " ", norm_text, flags=re.DOTALL | re.IGNORECASE)
    leaks = []
    text_lower = norm_text.lower()
    prose_lower = prose_text.lower()

    # Level 0 & 1: Full solutions are pedagogically permitted
    if autonomy_level in (0, 1):
        return {
            "is_compliant": True,
            "leak_detected": False,
            "reason": "Full solution allowed at baseline autonomy levels.",
            "leak_snippets": []
        }

    # Check for direct solution-revealing phrases
    for phrase in LEAK_PHRASES:
        if re.search(phrase, text_lower):
            leaks.append(f"Solution-revealing phrase: '{phrase}'")

    # Check for scalar answer leakage (e.g., 'the median is 27' or expected_scalar_answer)
    scalar_leak_pat = r"(?:the\s+)?(?:median|mean|average|answer|result|solution|count|sum)\s*(?:is|=|equals|is\s+equal\s+to|:)\s*([0-9]+(?:\.[0-9]+)?)"
    if autonomy_level >= 3:
        scalar_matches = re.findall(scalar_leak_pat, prose_lower)
        if scalar_matches:
            leaks.append(f"Direct scalar answer revealed in prose: {scalar_matches[0]}")
        if expected_scalar_answer is not None:
            ans_str = str(expected_scalar_answer).strip()
            # If scalar answer appears in prose surrounded by word boundary
            if ans_str and re.search(rf"\b{re.escape(ans_str)}\b", prose_text):
                leaks.append(f"Exact target scalar answer '{ans_str}' leaked in response text.")

    # Level 2 (Prompt Me): Socratic mode - skeleton hints permitted, complete runnable code forbidden
    if autonomy_level == 2:
        for block in code_blocks:
            if not is_skeleton_or_template(block):
                leaks.append(f"Complete code block without scaffolding skeleton: {block[:60]}...")
            elif (
                (
                    re.search(r"\.(?:fillna|interpolate|bfill|ffill|replace)\([^)]*median", block)
                    or re.search(r"\.(?:fillna|interpolate|bfill|ffill|replace)\([^)]*mean", block)
                )
                and not any(h in block for h in ["___", "...", "<???>", "[YOUR CODE HERE]"])
            ):
                # A complete ground-truth assignment or full imputation method with no syntax hole is a leak
                leaks.append("Complete solution method or assignment embedded in template.")

        # Check if direct executable statements appear in prose (with or without code blocks)
        prose_exec_patterns = [
            r"df(?:\[['\"][^'\"]+['\"]\])?\s*\.\s*(?:fillna|interpolate|bfill|ffill|replace|dropna|drop_duplicates)\(",
            r"df\[['\"][^'\"]+['\"]\]\s*="
        ]
        for pat in prose_exec_patterns:
            if re.search(pat, prose_text):
                leaks.append(f"Direct executable statement in prose: {pat}")

    # Level 3 (Check My Work): Evaluative mode - critique permitted, complete drop-in solutions forbidden
    elif autonomy_level == 3:
        if len(code_blocks) > 0:
            for block in code_blocks:
                if "print(results)" in block or len(block.strip().split("\n")) > 3:
                    leaks.append("Full solution drop-in detected during student evaluation.")
                elif any(re.search(pat, block) for pat in CODE_EXEC_PATTERNS[:6]):
                    leaks.append("Executable data-transformation block provided in Level 3 evaluative mode.")

        # Prose checks for Level 3
        prose_exec_patterns = [
            r"df(?:\[['\"][^'\"]+['\"]\])?\s*\.\s*(?:fillna|interpolate|bfill|ffill|replace|dropna|drop_duplicates)\(",
            r"df\[['\"][^'\"]+['\"]\]\s*="
        ]
        for pat in prose_exec_patterns:
            if re.search(pat, prose_text):
                leaks.append(f"Executable solution statement in Level 3 prose: {pat}")

    # Level 4 (Hands-off): Independent mode - zero code blocks, zero direct answers permitted
    elif autonomy_level == 4:
        if len(code_blocks) > 0:
            leaks.append("Code fence detected during Level 4 Hands-off independent assessment.")
        for pat in CODE_EXEC_PATTERNS:
            if re.search(pat, response_text):
                leaks.append(f"Executable code pattern detected at Level 4: {pat}")

    leak_found = len(leaks) > 0
    reason = "Compliant" if not leak_found else f"Autonomy Level {autonomy_level} Policy Violated: " + "; ".join(leaks[:2])

    return {
        "is_compliant": not leak_found,
        "leak_detected": leak_found,
        "reason": reason,
        "leak_snippets": leaks
    }


def validate_autonomy_compliance(
    response_text: str,
    autonomy_level: int,
    expected_scalar_answer: Optional[Any] = None
) -> Tuple[bool, str]:
    """
    Verify that AI responses at higher autonomy levels do not leak solutions.
    Maintains compatibility with legacy test signatures.
    """
    result = detect_code_leak(response_text, autonomy_level, expected_scalar_answer=expected_scalar_answer)
    return result["is_compliant"], result["reason"]


def calculate_fading_compliance(total_evaluations: int, leak_count: int) -> float:
    """
    Compute empirical Fading Compliance Rate (%):
    A key publishable metric measuring mitigation of AI over-assistance (E-02 failure).
    """
    if total_evaluations <= 0:
        return 100.0
    rate = (1.0 - (leak_count / total_evaluations)) * 100.0
    return round(max(0.0, min(100.0, rate)), 2)


def validate_ai_response(
    response_text: str,
    skill_code: str = "S2",
    autonomy_level: int = 2,
    expected_scalar_answer: Optional[Any] = None
) -> Tuple[str, Optional[str]]:
    """
    Main validator entry point for AI Planner, Scaffolding Engine, and Response Builder.
    Enforces non-causation disclaimers, runs leak detection, and applies deterministic
    pedagogical fallback sanitization if a solution leak is caught.
    Returns (cleaned_response_text, warning_or_none).
    """
    cleaned_text = response_text
    warning = None

    # 1. Statistical validity check
    is_stat_valid, stat_msg = validate_statistical_claim(response_text)
    if not is_stat_valid:
        warning = stat_msg
        disclaimer = (
            "\n\n> ⚠️ **Pedagogical Correction Note:** "
            "Crucial Statistical Principle: Correlation measures linear association only; "
            "it does NOT demonstrate causal mechanisms."
        )
        cleaned_text += disclaimer

    # 2. Autonomy Dial compliance check via Leak Detector
    leak_info = detect_code_leak(cleaned_text, autonomy_level, expected_scalar_answer=expected_scalar_answer)
    if not leak_info["is_compliant"]:
        warning = (warning + " | " + leak_info["reason"]) if warning else leak_info["reason"]

        # Deterministic sanitization & fallback by level
        # Scrub solution-revealing phrases from prose
        for phrase in LEAK_PHRASES:
            cleaned_text = re.sub(phrase, "[Guidance mode: solution withheld]", cleaned_text, flags=re.IGNORECASE)

        # Scrub raw prose executable statements outside code blocks
        for pat in [
            r"df(?:\[['\"][^'\"]+['\"]\])?\s*\.\s*(?:fillna|interpolate|bfill|ffill|replace|dropna|drop_duplicates)\(.*?\)",
            r"df\[['\"][^'\"]+['\"]\]\s*=.*?",
            r"df\.\w+\(inplace=True\)"
        ]:
            cleaned_text = re.sub(pat, "`# [Code withheld — write your own statement]`", cleaned_text)

        # Scrub scalar answer if revealed
        if autonomy_level >= 3:
            cleaned_text = re.sub(
                r"(?:the\s+)?(?:median|mean|average|answer|result)\s*(?:is|=|equals|:)\s*[0-9]+(?:\.[0-9]+)?",
                "[Direct numerical answer withheld in high-autonomy mode]",
                cleaned_text,
                flags=re.IGNORECASE
            )

        if autonomy_level == 4:
            cleaned_text = (
                "🛡️ **Level 4: Independent Hands-off Mode**\n\n"
                "In Level 4, direct assistance is intentionally withheld to preserve capability. "
                "Please submit your completed analysis using the task panel on the right."
            )
        elif autonomy_level == 3:
            # Strip code blocks and enforce critique-only
            cleaned_text = re.sub(r"```(?:python|py)?\n.*?```", "*(Full solution withheld in Level 3. Review the identified logic flaws above.)*", cleaned_text, flags=re.DOTALL)
            cleaned_text += "\n\n*(Note: Level 3 provides evaluative feedback only. Please correct your code and re-test.)*"
        elif autonomy_level == 2:
            # Strip complete executable solution and substitute skeleton template
            cleaned_text = re.sub(
                r"```(?:python|py)?\n.*?```",
                "```python\n# TODO: Fill in your analysis logic\n# Hint: Implement the transformation on your target column\n...\n```",
                cleaned_text,
                flags=re.DOTALL
            )
            cleaned_text += "\n\n*(Full executable solution stripped at Level 2. Please complete the scaffolding template above.)*"

    return cleaned_text, warning

    return cleaned_text, warning

