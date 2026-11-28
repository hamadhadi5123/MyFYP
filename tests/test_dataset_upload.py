"""
Unit and security tests for dataset loader, file upload validation, and user data isolation.
"""

import pytest
import io
import pandas as pd
from pathlib import Path

from data_engine.dataset_loader import (
    load_dataset,
    save_and_validate_upload,
    load_dataframe,
    ALLOWED_EXTENSIONS
)


class MockUploadedFile:
    def __init__(self, name: str, data: bytes):
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


def test_valid_csv_upload_and_isolation(tmp_path, monkeypatch):
    import config
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path / "uploads")

    csv_data = b"id,name,score\n1,Alice,85\n2,Bob,90\n3,Charlie,78\n"
    mock_file = MockUploadedFile("test_grades.csv", csv_data)

    user_id = 42
    ok, msg, meta = save_and_validate_upload(mock_file, user_id=user_id)

    assert ok is True
    assert "Successfully loaded" in msg
    assert meta["row_count"] == 3
    assert meta["column_count"] == 3
    assert meta["name"] == "test_grades.csv"
    assert f"user_{user_id}" in meta["stored_path"]

    # Verify loaded dataframe
    df = load_dataframe(meta["stored_path"])
    assert len(df) == 3
    assert list(df.columns) == ["id", "name", "score"]


def test_empty_dataset_rejection(tmp_path):
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="Dataset is empty"):
        load_dataset(empty_csv)


def test_unsupported_file_extension(tmp_path):
    mock_file = MockUploadedFile("malicious.exe", b"executable content")
    ok, msg, meta = save_and_validate_upload(mock_file, user_id=1)
    assert ok is False
    assert "Unsupported file type" in msg


def test_duplicate_column_deduplication(tmp_path):
    dup_csv = tmp_path / "duplicates.csv"
    dup_csv.write_text("age,score,age\n20,80,21\n22,85,23\n", encoding="utf-8")

    df = load_dataset(dup_csv)
    assert len(df.columns) == 3
    assert df.columns[0] == "age"
    assert df.columns[1] == "score"
    # Ensure columns are uniquely distinguished
    assert df.columns[2] in ("age.1", "age_1")
    assert len(set(df.columns)) == 3
