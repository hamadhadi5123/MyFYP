"""
Dataset Management & Preview Page for DataMind.
Supports validated CSV and XLSX upload, sample dataset loading, and preview.
"""

import streamlit as st
import pandas as pd
from pathlib import Path

from database.connection import get_db_connection
from database.repositories import DatasetRepository
from data_engine.dataset_loader import save_and_validate_upload, load_dataframe
from core.session import set_active_dataset
import config


def render_datasets():
    user_id = st.session_state.get("user_id")

    st.markdown("## 📁 Dataset Management & Preview")
    st.write("Upload your analytical datasets (CSV or Excel) or load curated benchmark sample data.")

    conn = get_db_connection()
    try:
        repo = DatasetRepository(conn)

        # Upload Card
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        st.markdown("### 📤 Upload New Dataset")

        up_col1, up_col2 = st.columns([2.5, 1])

        with up_col1:
            uploaded = st.file_uploader(
                "Choose a CSV or XLSX file",
                type=["csv", "xlsx", "xls"],
                help=f"Max file size: {config.MAX_UPLOAD_SIZE_BYTES / (1024*1024):.0f} MB."
            )
            if uploaded is not None:
                if st.button("Save & Process Upload", type="primary"):
                    ok, msg, meta = save_and_validate_upload(uploaded, user_id)
                    if ok:
                        ds_id = repo.create(
                            user_id=user_id,
                            filename=meta["filename"],
                            stored_path=meta["stored_path"],
                            file_type=meta["file_type"],
                            file_size=meta["file_size"],
                            row_count=meta["row_count"],
                            column_count=meta["column_count"]
                        )
                        set_active_dataset(ds_id, meta["filename"], meta["stored_path"])
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

        with up_col2:
            st.markdown("#### ⚡ Quick Sample Data")
            st.caption("Load built-in educational benchmark data:")
            if st.button("Load 'student_data.csv'", use_container_width=True):
                sample_path = config.DATA_DIR / "sample" / "student_data.csv"
                if sample_path.exists():
                    df = pd.read_csv(sample_path)
                    ds_id = repo.create(
                        user_id=user_id,
                        filename="student_data.csv",
                        stored_path=str(sample_path),
                        file_type="csv",
                        file_size=sample_path.stat().st_size,
                        row_count=len(df),
                        column_count=len(df.columns)
                    )
                    set_active_dataset(ds_id, "student_data.csv", str(sample_path))
                    st.success("Loaded sample `student_data.csv`!")
                    st.rerun()

            if st.button("Load 'salary_data.csv'", use_container_width=True):
                sample_path = config.DATA_DIR / "sample" / "salary_data.csv"
                if sample_path.exists():
                    df = pd.read_csv(sample_path)
                    ds_id = repo.create(
                        user_id=user_id,
                        filename="salary_data.csv",
                        stored_path=str(sample_path),
                        file_type="csv",
                        file_size=sample_path.stat().st_size,
                        row_count=len(df),
                        column_count=len(df.columns)
                    )
                    set_active_dataset(ds_id, "salary_data.csv", str(sample_path))
                    st.success("Loaded sample `salary_data.csv`!")
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        # Datasets Table & Selection
        datasets = repo.get_for_user(user_id)
        if not datasets:
            st.info("No datasets available yet. Please upload a dataset or load a sample.")
            return

        st.markdown("### 📋 Your Uploaded Datasets")

        for ds in datasets:
            is_active = (st.session_state.get("active_dataset_id") == ds["id"])
            border_color = "#2563EB" if is_active else "#1E293B"

            st.markdown(
                f"""
                <div style="background:#172438; border:1px solid {border_color}; border-radius:10px; padding:14px 18px; margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <span style="font-weight:700; font-size:15px; color:#F8FAFC;">📄 {ds['filename']}</span>
                            {" <span class='dm-badge dm-badge-level-4'>ACTIVE WORKSPACE</span>" if is_active else ""}
                            <div style="font-size:12px; color:#94A3B8; margin-top:4px;">
                                {ds['row_count']:,} rows &bull; {ds['column_count']} columns &bull; {ds['file_type'].upper()} &bull; {ds['file_size']/1024:.1f} KB &bull; Uploaded: {str(ds['created_at'])[:16]}
                            </div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            col_a, col_b, _ = st.columns([1.5, 1, 4])
            with col_a:
                if not is_active:
                    if st.button("Select for Analysis", key=f"sel_{ds['id']}", use_container_width=True):
                        set_active_dataset(ds["id"], ds["filename"], ds["stored_path"])
                        st.rerun()
            with col_b:
                if st.button("Delete", key=f"del_{ds['id']}", use_container_width=True):
                    repo.delete(ds["id"], user_id)
                    if is_active:
                        st.session_state["active_dataset_id"] = None
                        st.session_state["active_dataset_name"] = None
                    st.rerun()

        # Dataset Preview Section for the Active Dataset
        active_path = st.session_state.get("active_dataset_path")
        active_name = st.session_state.get("active_dataset_name")

        if active_path and Path(active_path).exists():
            st.markdown("---")
            st.markdown(f"### 🔍 Live Preview: `{active_name}`")
            try:
                df = load_dataframe(active_path)
                p1, p2, p3 = st.columns(3)
                p1.metric("Total Rows", f"{len(df):,}")
                p2.metric("Total Columns", len(df.columns))
                p3.metric("Missing Cells", int(df.isnull().sum().sum()))

                st.dataframe(df.head(25), use_container_width=True)
            except Exception as ex:
                st.error(f"Error loading preview: {str(ex)}")

    finally:
        conn.close()
