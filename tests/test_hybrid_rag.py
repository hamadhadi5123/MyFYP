"""
Comprehensive Tests for DataMind Complete Hybrid RAG Engine:
1. TextChunker recursive markdown splitting & overlap
2. MultilingualQueryExpander Roman Urdu & English expansion
3. SQLite persistent RAGKnowledgeStore (seeding, deduplication, delete)
4. Custom document ingestion (.md, .txt, .csv, inline notes) & PII redaction
5. Live DataFrame grounding chunks via ToolRegistry
6. Hybrid BM25 + Dense SVD/Char + RRF Retrieval & S1-S6 Benchmark (Hit@K, MRR)
7. End-to-end AppService RAG wiring + InstructorScreen Tab 5 UI diagnostics
"""

import os
import pandas as pd
import pytest

from ai.rag_engine import (
    HybridRAGEngine,
    TextChunker,
    MultilingualQueryExpander,
    BM25Index,
    DenseSemanticIndex,
)
from services.app_service import AppService


def test_text_chunker_markdown_sections_and_overlap():
    md = (
        "# Section One: Missing Values\n\n"
        + ("Median imputation resists outliers. " * 20)
        + "\n\n# Section Two: Deduplication\n\n"
        + ("Drop duplicate records carefully. " * 10)
    )
    chunks = TextChunker.chunk_text(md, doc_title="Guide", chunk_size=300, chunk_overlap=50)
    assert len(chunks) >= 3
    assert any("Section One" in c["title"] for c in chunks)
    assert any("Section Two" in c["title"] for c in chunks)
    assert all(len(c["content"]) <= 350 for c in chunks)


def test_multilingual_query_expansion():
    q_ru = MultilingualQueryExpander.expand("khalii values kaise fill karein?", skill_code="S1")
    assert "missing values" in q_ru
    assert "fillna" in q_ru
    assert "s1" in q_ru

    q_dup = MultilingualQueryExpander.expand("dobara rows hatao", skill_code="S2")
    assert "drop_duplicates" in q_dup


def test_hybrid_rag_seeding_and_benchmark():
    engine = HybridRAGEngine(db_path=":memory:")
    stats = engine.get_stats()
    assert stats["total_documents"] >= 3
    assert stats["total_chunks"] >= 30
    assert stats["vector_dimension"] >= 2

    bench = engine.evaluate_benchmark(top_k=3)
    assert bench["total_queries"] == 7
    assert bench["hit_rate_at_k"] >= 85.0
    assert bench["mrr"] >= 0.70
    assert bench["top1_skill_precision"] >= 85.0


def test_custom_doc_ingestion_csv_and_pii_redaction(tmp_path):
    svc = AppService(":memory:")
    svc.login_quick_demo(role="instructor")

    # 1. Ingest custom text note with an email secret to confirm PII redaction
    res_note = svc.ingest_rag_text(
        title="Department Grading Rubric S5",
        text="Students must use Tukey fence 1.5*IQR for anomaly filtering. Contact grader@uni.edu if needed.",
        skill_code="S5",
    )
    assert res_note["success"] is True
    assert res_note["chunk_count"] >= 1

    rag_res = svc.retrieve_rag_context("Tukey fence anomaly filtering policy", skill_code="S5", top_k=4)
    joined = "\n".join(c["content"] for c in rag_res.chunks)
    assert "1.5*IQR" in joined
    assert "grader@uni.edu" not in joined
    assert "[EMAIL REDACTED]" in joined

    # 2. Ingest CSV file
    csv_file = tmp_path / "sales_summary.csv"
    pd.DataFrame({"Region": ["North", "South"], "Revenue": [1200, 3400]}).to_csv(csv_file, index=False)
    res_csv = svc.ingest_rag_file(str(csv_file), skill_code="S4")
    assert res_csv["success"] is True

    # 3. Delete custom note
    deleted = svc.delete_rag_document(res_note["doc_id"])
    assert deleted is True
    svc.logout()


def test_app_service_rag_end_to_end_and_live_dataset():
    svc = AppService(":memory:")
    svc.login_quick_demo(role="instructor")
    svc.set_active_provider("offline")

    svc.ingest_rag_text(
        title="Custom S4 Policy",
        text="Always validate groupby keys against null category labels before taking segment averages.",
        skill_code="S4",
    )

    res = svc.ask_tutor(
        query="Why verify groupby keys before averaging?",
        skill_code="S4",
    )
    assert "rag_citations" in res
    assert len(res["rag_citations"]) >= 1
    assert res["rag_metrics"]["dataset_grounded"] is True
    assert "S4" in res["response"]
    svc.logout()


def test_role_split_course_material_and_admin_rag_ui():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    from ui.desktop.screens.instructor_screen import InstructorScreen
    from ui.desktop.screens.admin_study_screen import AdminStudyScreen

    app = QApplication.instance() or QApplication([])
    svc = AppService(":memory:")

    # 1. Faculty Portal focuses cleanly on 4 tabs (Cohort, Mastery, Questions, Course Material)
    svc.login_quick_demo(role="instructor")
    inst_scr = InstructorScreen(svc)
    inst_scr.show()
    app.processEvents()

    assert inst_scr.tabs.count() == 4
    assert not hasattr(inst_scr, "rag_bench_btn")
    assert "Document(s)" in inst_scr.mat_stats_lbl.text()

    inst_scr.mat_note_title.setText("UI Test Policy")
    inst_scr.mat_note_body.setText("Min-Max scaling requires checking max minus min != 0.")
    inst_scr.mat_skill_combo.setCurrentText("S6")
    inst_scr.handle_ingest_material_note()
    app.processEvents()
    assert "Added course note" in inst_scr.mat_status_lbl.text()

    # 2. Admin Portal hosts RAG System Diagnostics & Benchmarking (3 tabs: Users, Traces, RAG Diagnostics)
    svc.session.login({
        "id": 1,
        "full_name": "Muhammad Hamad Asghar",
        "email": "muhammadhamadasghar@gmail.com",
        "role": "admin",
        "study_arm": "treatment",
    })
    admin_scr = AdminStudyScreen(svc)
    admin_scr.show()
    app.processEvents()

    assert admin_scr.tabs.count() == 3
    assert "Chunks:" in admin_scr.rag_stats_lbl.text()

    admin_scr.rag_query_input.setText("min minus max zero")
    admin_scr.rag_test_skill.setCurrentText("S6")
    admin_scr.handle_test_rag_retrieval()
    app.processEvents()
    assert "Hybrid RAG Retrieval Results" in admin_scr.rag_output_view.toPlainText()

    admin_scr.handle_run_rag_benchmark()
    app.processEvents()
    assert "Hit Rate @ 3" in admin_scr.rag_output_view.toPlainText()
    svc.logout()


def test_rag_role_isolation_excludes_rubric_answers_for_students():
    """Students must never retrieve assessment rubric answer keys via HybridRAGEngine."""
    engine = HybridRAGEngine(db_path=":memory:")

    student_res = engine.retrieve(
        query="Verified Answer df.info() 1,000 entries Income 850 non-null",
        skill_code="S1",
        top_k=5,
        include_live_dataset=False,
        user_role="student",
    )
    assert all(ch.get("source_type") != "rubric" for ch in student_res.chunks)
    assert "Verified Answer:" not in student_res.context_text

    instructor_res = engine.retrieve(
        query="Verified Answer df.info() 1,000 entries Income 850 non-null",
        skill_code="S1",
        top_k=5,
        include_live_dataset=False,
        user_role="instructor",
    )
    assert any(ch.get("source_type") == "rubric" for ch in instructor_res.chunks)
