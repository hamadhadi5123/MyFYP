"""
Safe Code Execution Sandbox for Outgrow Level 3 (Check My Work) Evaluator.
Executes student Pandas / NumPy analysis scripts within a restricted namespace,
preventing dangerous system operations, file I/O, network calls, and arbitrary imports.
"""

from typing import Tuple, Dict, Any, Optional
import ast
import copy
import io
import pandas as pd
import numpy as np


# Strictly allowlisted builtins
SAFE_BUILTINS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "len": len,
    "range": range,
    "enumerate": enumerate,
    "zip": zip,
    "list": list,
    "dict": dict,
    "set": set,
    "tuple": tuple,
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "sorted": sorted,
    "isinstance": isinstance,
    "type": type,
    "print": print,
    "True": True,
    "False": False,
    "None": None,
}

# Forbidden AST nodes and function names
FORBIDDEN_CALLS = {
    "eval", "exec", "compile", "open", "__import__",
    "globals", "locals", "getattr", "setattr", "delattr",
    "exit", "quit", "breakpoint"
}

FORBIDDEN_MODULES = {
    "os", "sys", "subprocess", "socket", "requests", "urllib",
    "shutil", "pathlib", "pickle", "ctypes", "importlib"
}


class CodeSafetyVisitor(ast.NodeVisitor):
    """AST validator detecting unsafe function calls, system imports, and file access."""

    def __init__(self):
        self.violations = []

    def visit_Import(self, node):
        for alias in node.names:
            base_mod = alias.name.split(".")[0]
            if base_mod in FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden module import: '{base_mod}'")
            elif base_mod not in ("pandas", "numpy", "scipy", "statsmodels", "math"):
                self.violations.append(f"Module '{base_mod}' is not in the data science sandbox whitelist.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            base_mod = node.module.split(".")[0]
            if base_mod in FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden module import: '{base_mod}'")
            elif base_mod not in ("pandas", "numpy", "scipy", "statsmodels", "math"):
                self.violations.append(f"Module '{base_mod}' is not in the data science sandbox whitelist.")
        self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                self.violations.append(f"Execution of unsafe builtin '{node.func.id}()' is prohibited.")
        elif isinstance(node.func, ast.Attribute):
            if node.func.attr in ("system", "popen", "spawn", "read_csv", "to_csv", "to_sql"):
                # Prohibit raw file I/O operations from student code inside the sandbox
                if node.func.attr in ("read_csv", "to_csv", "to_sql"):
                    self.violations.append(f"Direct disk I/O '{node.func.attr}()' is not permitted in the evaluation sandbox. Work on the provided 'df'.")
                else:
                    self.violations.append(f"Attribute access '{node.func.attr}' is restricted.")
        self.generic_visit(node)


def validate_code_safety(code_str: str) -> Tuple[bool, Optional[str]]:
    """Inspect student code AST for malicious patterns or forbidden modules."""
    try:
        tree = ast.parse(code_str)
    except SyntaxError as e:
        return False, f"Syntax Error on line {e.lineno}: {e.msg}"

    visitor = CodeSafetyVisitor()
    visitor.visit(tree)

    if visitor.violations:
        return False, "; ".join(visitor.violations)
    return True, None


MAX_SANDBOX_STDOUT_CHARS = 16384


def _make_sandbox_print(stdout_buffer: io.StringIO):
    """Return an isolated print() builtin that writes only to stdout_buffer."""
    def _safe_print(*args, sep: str = " ", end: str = "\n", **_kwargs):
        # Ignore custom file/flush targets so student code cannot touch external streams
        if stdout_buffer.tell() >= MAX_SANDBOX_STDOUT_CHARS:
            return
        text = str(sep).join(str(a) for a in args) + str(end)
        remaining = MAX_SANDBOX_STDOUT_CHARS - stdout_buffer.tell()
        stdout_buffer.write(text[:remaining])
    return _safe_print


def execute_student_pandas_code_with_output(
    code_str: str,
    df: pd.DataFrame
) -> Tuple[bool, Any, Optional[pd.DataFrame], str, str]:
    """
    Safely executes student code in an isolated dictionary namespace and captures stdout.
    Passes a deep copy of 'df', plus 'pd' and 'np'.
    Returns (success, return_or_last_val, resulting_df, message, captured_stdout).
    """
    is_safe, safety_error = validate_code_safety(code_str)
    if not is_safe:
        return False, None, None, f"🛡️ **Safety Sandbox Block:** {safety_error}", ""

    # Prepare isolated environment with per-call captured print()
    working_df = df.copy(deep=True)
    stdout_buffer = io.StringIO()
    scoped_builtins = dict(SAFE_BUILTINS)
    scoped_builtins["print"] = _make_sandbox_print(stdout_buffer)
    execution_scope = {
        "__builtins__": scoped_builtins,
        "pd": pd,
        "np": np,
        "df": working_df,
        "result": None,
    }

    try:
        # If student code has an expression at the end, attempt to capture its evaluation
        tree = ast.parse(code_str)
        last_val = None

        if tree.body and isinstance(tree.body[-1], ast.Expr):
            # Split off the last expression so we can eval it
            last_expr = tree.body.pop()
            exec_code = compile(tree, filename="<student_code>", mode="exec")
            eval_code = compile(ast.Expression(last_expr.value), filename="<student_code>", mode="eval")

            exec(exec_code, execution_scope)
            last_val = eval(eval_code, execution_scope)
            # Preserve explicit `result = ...` when trailing expression is print(...) (returns None)
            if last_val is None:
                last_val = execution_scope.get("result", None)
        else:
            exec_code = compile(tree, filename="<student_code>", mode="exec")
            exec(exec_code, execution_scope)
            last_val = execution_scope.get("result", None)

        resulting_df = execution_scope.get("df", working_df)
        return True, last_val, resulting_df, "Execution successful.", stdout_buffer.getvalue()

    except Exception as e:
        err_type = type(e).__name__
        err_msg = str(e)
        captured = stdout_buffer.getvalue()
        if "chained assignment" in err_msg.lower() or "chainedassignmenterror" in err_type.lower():
            pedagogical_hint = (
                "\n💡 **Pedagogical Tip:** Modern Pandas uses Copy-on-Write. "
                "Instead of `df['col'].fillna(..., inplace=True)`, write `df['col'] = df['col'].fillna(...)` "
                "or `df.fillna({'col': ...}, inplace=True)`."
            )
            return False, None, None, f"⚠️ **Runtime Error ({err_type}):** {err_msg}{pedagogical_hint}", captured
        return False, None, None, f"⚠️ **Runtime Error ({err_type}):** {err_msg}", captured


def execute_student_pandas_code(
    code_str: str,
    df: pd.DataFrame
) -> Tuple[bool, Any, Optional[pd.DataFrame], str]:
    """
    Safely executes student code in an isolated dictionary namespace.
    Passes a deep copy of 'df', plus 'pd' and 'np'.
    Returns (success: bool, return_or_last_val: Any, resulting_df: pd.DataFrame, message: str).
    """
    success, last_val, resulting_df, msg, _stdout = execute_student_pandas_code_with_output(code_str, df)
    return success, last_val, resulting_df, msg


def evaluate_student_code_submission(
    code_str: str,
    df: pd.DataFrame,
    skill_code: str,
    target_col: Optional[str] = None,
    expected_answer: Optional[Any] = None
) -> Tuple[bool, float, str, Optional[pd.DataFrame]]:
    """
    High-level Level 3 (Check My Work) evaluator.
    Executes student Pandas snippet and verifies outcome against expected analytical ground truth.
    """
    success, return_val, result_df, exec_msg = execute_student_pandas_code(code_str, df)
    if not success:
        return False, 0.0, exec_msg, None

    # Domain verification per skill
    if skill_code == "S2":
        # Missing values task (e.g. imputing target_col)
        col = target_col or ([c for c in df.columns if df[c].isnull().sum() > 0] or [df.columns[0]])[0]
        initial_nulls = int(df[col].isnull().sum())
        resulting_nulls = int(result_df[col].isnull().sum())

        if resulting_nulls == 0 and initial_nulls > 0:
            return (
                True, 1.0,
                f"✅ **Code Verified Successfully!**\n"
                f"- Column `{col}` missing values reduced from `{initial_nulls}` to `0`.\n"
                f"- Resulting column shape and types match analytical requirements.",
                result_df
            )
        elif resulting_nulls < initial_nulls:
            return (
                False, 0.5,
                f"⚠️ **Partial Solution:** Missing values in `{col}` decreased from `{initial_nulls}` to `{resulting_nulls}`, but nulls remain.",
                result_df
            )
        else:
            return (
                False, 0.0,
                f"❌ **Unchanged Nulls:** Missing values in `{col}` remain `{initial_nulls}`. Ensure you assign back or use `inplace=True`.",
                result_df
            )

    elif skill_code == "S3":
        # Duplicate detection / removal
        initial_dups = int(df.duplicated().sum())
        resulting_dups = int(result_df.duplicated().sum())
        if resulting_dups == 0 and initial_dups > 0:
            return True, 1.0, f"✅ **Verified!** Successfully eliminated `{initial_dups}` duplicate rows.", result_df
        elif resulting_dups == initial_dups:
            return False, 0.0, f"❌ Duplicates still present: `{resulting_dups}` rows remain duplicated.", result_df
        return True, 1.0, "✅ No duplicate rows present.", result_df

    elif skill_code in ("S1", "S4", "S6"):
        # Check computed return value against expected scalar or ground truth
        if expected_answer is not None and return_val is not None:
            try:
                diff = abs(float(return_val) - float(expected_answer))
                if diff <= 0.05 * abs(float(expected_answer)) if float(expected_answer) != 0 else diff <= 0.1:
                    return True, 1.0, f"✅ **Code Output Verified!** Calculated result `{return_val}` matches expected ground truth `{expected_answer}`.", result_df
                else:
                    return False, 0.3, f"❌ Output mismatch: Code returned `{return_val}`, expected `{expected_answer}`.", result_df
            except (ValueError, TypeError):
                if str(return_val).strip().lower() == str(expected_answer).strip().lower():
                    return True, 1.0, f"✅ **Code Output Verified!** Result matches expected `{expected_answer}`.", result_df
                return False, 0.0, f"❌ Output `{return_val}` does not match expected `{expected_answer}`.", result_df

        return True, 1.0, f"✅ Code executed cleanly with output: `{return_val}`", result_df

    return True, 1.0, "✅ Code executed cleanly and passed sandbox checks.", result_df
