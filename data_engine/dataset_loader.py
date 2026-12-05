"""
Dataset loading and validation module for DataMind.
Handles CSV and XLSX upload validation, unique file persistence, user data isolation,
and rigorous dimension and format checks.
"""

from pathlib import Path
import uuid
import pandas as pd
from typing import Tuple, Dict, Any, Union

import config


ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def load_dataset(file_path: Union[str, Path]) -> pd.DataFrame:
    """
    Load dataset from disk path with format detection and error handling.
    Supports CSV and Excel files.
    """
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found at: {path}")

    ext = path.suffix.lower()
    if ext == ".csv":
        df = None
        last_unicode_err = None
        for enc in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
            try:
                df = pd.read_csv(path, encoding=enc, low_memory=False)
                break
            except pd.errors.EmptyDataError:
                raise ValueError("Dataset is empty. File contains 0 rows.")
            except UnicodeDecodeError as uerr:
                last_unicode_err = uerr
        if df is None:
            raise ValueError(f"Could not decode CSV file with supported encodings: {last_unicode_err}")
    elif ext in (".xlsx", ".xls"):
        try:
            df = pd.read_excel(path, engine="openpyxl")
        except (pd.errors.EmptyDataError, ValueError) as ex:
            raise ValueError(f"Dataset is empty or invalid: {str(ex)}")
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Must be .csv, .xlsx, or .xls")

    if df.empty:
        raise ValueError("Dataset is empty. File contains 0 rows.")
    if len(df.columns) == 0:
        raise ValueError("No columns found in dataset.")

    # Deduplicate column names if necessary
    seen = {}
    new_cols = []
    for col in df.columns:
        c_str = str(col).strip()
        if c_str in seen:
            seen[c_str] += 1
            new_cols.append(f"{c_str}_{seen[c_str]}")
        else:
            seen[c_str] = 0
            new_cols.append(c_str)
    df.columns = new_cols

    return df


def save_and_validate_upload(uploaded_file, user_id: int) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate uploaded file, save to isolated user folder (data/uploads/user_<id>/)
    with unique filename, and return dimension metadata.
    """
    if uploaded_file is None:
        return False, "No file uploaded.", {}

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Please upload a CSV or Excel (.xlsx) file.", {}

    file_bytes = uploaded_file.getvalue()
    file_size = len(file_bytes)
    if file_size > config.MAX_UPLOAD_SIZE_BYTES:
        return False, f"File size ({file_size / (1024*1024):.1f} MB) exceeds maximum allowed {config.MAX_UPLOAD_SIZE_BYTES / (1024*1024):.0f} MB.", {}

    # User isolation directory: data/uploads/user_<user_id>/
    user_upload_dir = config.UPLOADS_DIR / f"user_{user_id}"
    user_upload_dir.mkdir(parents=True, exist_ok=True)

    # Generate secure unique stored filename
    safe_name = f"ds_{uuid.uuid4().hex[:12]}{ext}"
    stored_path = user_upload_dir / safe_name

    with open(stored_path, "wb") as f:
        f.write(file_bytes)

    # Read and validate with pandas
    try:
        df = load_dataset(stored_path)
    except Exception as ex:
        if stored_path.exists():
            stored_path.unlink()
        return False, f"Could not parse data file: {str(ex)}", {}

    rows, cols = df.shape
    meta = {
        "name": uploaded_file.name,
        "original_filename": uploaded_file.name,
        "filename": uploaded_file.name,
        "stored_path": str(stored_path),
        "file_type": ext.lstrip("."),
        "file_size": file_size,
        "row_count": rows,
        "column_count": cols
    }
    return True, f"Successfully loaded {uploaded_file.name} ({rows:,} rows, {cols} columns).", meta


def load_dataframe(stored_path: str) -> pd.DataFrame:
    """Safely load dataframe from disk path, strictly preventing path traversal attacks."""
    path = Path(stored_path).resolve()
    base_dir = config.BASE_DIR.resolve()
    uploads_dir = config.UPLOADS_DIR.resolve()
    is_under_base = str(path).startswith(str(base_dir))
    is_under_uploads = str(path).startswith(str(uploads_dir))
    if not (is_under_base or is_under_uploads):
        raise PermissionError(f"Access denied: file path outside approved directory ({stored_path})")
    return load_dataset(path)
