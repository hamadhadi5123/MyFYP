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


def test_utf8_bom_and_cp1252_csv_loading(tmp_path):
    bom_csv = tmp_path / "bom_excel.csv"
    bom_csv.write_bytes("\ufeffRevenue,Region\n100,North\n200,South\n".encode("utf-8"))
    df_bom = load_dataset(bom_csv)
    assert list(df_bom.columns) == ["Revenue", "Region"]
    assert df_bom.shape == (2, 2)

    cp_csv = tmp_path / "win_cp1252.csv"
    cp_csv.write_bytes("City,Note\nZurich,Café\nParis,Résumé\n".encode("cp1252"))
    df_cp = load_dataset(cp_csv)
    assert list(df_cp.columns) == ["City", "Note"]
    assert df_cp.shape == (2, 2)


def test_assisted_correct_rotates_uploaded_dataset_question_while_wrong_keeps_it():
    import pandas as pd
    from services.app_service import AppService

    svc = AppService(":memory:")
    df = pd.DataFrame(
        {
            "Department": ["Sales", "Tech", "Sales", "Tech"],
            "Salary": [100.0, None, 300.0, 400.0],
        }
    )
    svc._uploaded_dataframe = df.copy()
    svc._uploaded_dataset_meta = {"id": 999, "name": "salary_demo.csv"}
    svc._uploaded_df_revision = 1

    # Wrong attempt keeps the exact same question
    first_task = svc.get_current_task("S1")
    wrong_res = svc.submit_task_attempt("S1", "result = 999999", assisted=True)
    assert wrong_res["is_correct"] is False
    assert wrong_res["task_rotated"] is False
    assert svc.get_current_task("S1")["title"] == first_task["title"]

    # Subsequent Co-Pilot-assisted correct attempts keep dial level flat AND change question every time
    seen_titles = [first_task["title"]]
    for sk in ("S1", "S2", "S3", "S4", "S5", "S6"):
        prev_title = svc.get_current_task(sk)["title"]
        for _ in range(3):
            t = svc.get_current_task(sk)
            res = svc.submit_task_attempt(sk, t["reference_solution"], assisted=True)
            assert res["is_correct"] is True
            assert res["task_rotated"] is True
            assert res["new_dial"]["level"] == 0
            nxt = svc.get_current_task(sk)
            assert nxt["title"] != t["title"]
            seen_titles.append(nxt["title"])
        assert prev_title != seen_titles[-1]
