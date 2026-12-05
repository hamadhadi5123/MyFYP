"""
Complete Hybrid Retrieval-Augmented Generation (RAG) Engine for DataMind.
Implements an end-to-end, persistent, anti-hallucination RAG architecture:
1. Structure-Aware Recursive Chunking (TextChunker)
2. Bilingual Query Expansion (English + Roman Urdu + Urdu statistical terms)
3. Dual Representation Indexing:
   - Sparse Okapi BM25 Lexical Retriever (code & identifier precision)
   - Dense TF-IDF + TruncatedSVD (LSA) Semantic Embeddings + Char N-Gram Cosine
4. Persistent SQLite Knowledge Store (rag_documents, rag_chunks) with hash deduplication
5. Live Empirical Dataset Grounding (ToolRegistry stats converted into live chunks)
6. Reciprocal Rank Fusion (RRF) + Skill-Scope Affinity + Diversity Reranking
7. Grounded Context Assembly, Citation Extraction, and Retrieval Evaluation (MRR / Hit@K)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import Normalizer

import config
from ai.guardrails import GuardrailPipeline
from ai.tools import ToolRegistry


CORPUS_VERSION = "datamind_rag_v2_s1_s6"


def tokenize_code_aware(text: str) -> List[str]:
    """Tokenize text while preserving Python/Pandas identifiers and skill codes."""
    if not text:
        return []
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


class MultilingualQueryExpander:
    """Expands Roman Urdu / Urdu / informal queries with canonical Data Science terms."""

    EXPANSION_RULES: List[Tuple[Tuple[str, ...], str]] = [
        (("khalii", "khali", "missing", "null", "nan", "isna", "fillna", "impute", "imputation", "mitti"),
         "missing values imputation fillna isna median mean skewness"),
        (("duplicate", "duplicates", "dobara", "bar", "same", "repeat", "dedup", "drop_duplicates"),
         "duplicate detection deduplication drop_duplicates duplicated subset data leakage"),
        (("currency", "dollar", "paisa", "string", "object", "float", "cast", "convert", "astype", "dtype"),
         "datatype conversion string cleaning str replace astype float numeric"),
        (("group", "groupby", "category", "alag", "hisab", "segment", "aggregate", "mean"),
         "groupby aggregation split apply combine category mean segment"),
        (("outlier", "outliers", "ajeeb", "bohat", "iqr", "tukey", "filter", "fence", "extreme"),
         "outlier detection filtering iqr quantile boolean mask tukey fences"),
        (("scale", "scaling", "normalize", "normalization", "minmax", "min-max", "range"),
         "feature scaling normalization min-max min max gradient descent"),
        (("mean", "median", "average", "ausat", "skew", "skewed", "variance"),
         "median mean central tendency l1 l2 loss skewness outlier robustness"),
        (("correlation", "causation", "talluq", "wajah", "confounder", "pearson"),
         "correlation causation pearson linear association confounder"),
    ]

    @classmethod
    def expand(cls, query: str, skill_code: str = "") -> str:
        """Return expanded search query preserving original query tokens."""
        base = (query or "").strip()
        tokens = set(tokenize_code_aware(base))
        additions: List[str] = []

        for triggers, expansion in cls.EXPANSION_RULES:
            if any(t in tokens for t in triggers):
                additions.append(expansion)

        clean_skill = (skill_code or "").split(":")[0].strip().upper()
        if clean_skill in ("S1", "S2", "S3", "S4", "S5", "S6"):
            additions.append(clean_skill.lower())

        if not additions:
            return base
        return f"{base} {' '.join(additions)}"


class TextChunker:
    """Structure-aware recursive text chunker preserving Markdown section context."""

    @classmethod
    def chunk_text(
        cls,
        text: str,
        doc_title: str = "Document",
        chunk_size: int = 550,
        chunk_overlap: int = 90,
    ) -> List[Dict[str, str]]:
        """Split markdown/plain text into semantically coherent overlapping chunks."""
        if not text or not text.strip():
            return []

        norm = text.replace("\r\n", "\n").strip()
        # Split on markdown headings while keeping headings attached to sections
        sections = re.split(r"(?=^#{1,4}\s+.+$)", norm, flags=re.MULTILINE)
        raw_blocks: List[Tuple[str, str]] = []

        for sec in sections:
            sec = sec.strip()
            if not sec:
                continue
            lines = sec.splitlines()
            heading = doc_title
            if lines and re.match(r"^#{1,4}\s+", lines[0]):
                heading = lines[0].lstrip("#").strip()
            paragraphs = [p.strip() for p in re.split(r"\n{2,}", sec) if p.strip()]
            for para in paragraphs:
                raw_blocks.append((heading, para))

        chunks: List[Dict[str, str]] = []
        current_heading = doc_title
        current_buf = ""

        def _flush(buf: str, heading: str) -> None:
            cleaned = buf.strip()
            if cleaned:
                chunks.append({"title": heading, "content": cleaned})

        for heading, para in raw_blocks:
            if len(para) > chunk_size:
                if current_buf:
                    _flush(current_buf, current_heading)
                    current_buf = ""
                # Recursive sentence / line windowing for oversized blocks
                start = 0
                step = max(120, chunk_size - chunk_overlap)
                while start < len(para):
                    end = min(len(para), start + chunk_size)
                    piece = para[start:end].strip()
                    if piece:
                        _flush(piece, heading)
                    if end >= len(para):
                        break
                    start += step
                current_heading = heading
                continue

            candidate = f"{current_buf}\n\n{para}".strip() if current_buf else para
            if len(candidate) <= chunk_size and heading == current_heading:
                current_buf = candidate
            else:
                if current_buf:
                    _flush(current_buf, current_heading)
                    tail = current_buf[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                    if heading == current_heading and tail and len(tail) + len(para) + 2 <= chunk_size:
                        current_buf = f"{tail}\n{para}"
                    else:
                        current_buf = para
                else:
                    current_buf = para
                current_heading = heading

        if current_buf:
            _flush(current_buf, current_heading)

        return chunks


class BM25Index:
    """Okapi BM25 sparse lexical scoring over tokenized chunks."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_tokens: List[List[str]] = []
        self.doc_freqs: Dict[str, int] = {}
        self.doc_lens: List[int] = []
        self.avg_dl: float = 1.0
        self.n_docs: int = 0

    def fit(self, corpus_texts: List[str]) -> None:
        self.doc_tokens = [tokenize_code_aware(t) for t in corpus_texts]
        self.n_docs = len(self.doc_tokens)
        self.doc_lens = [len(toks) for toks in self.doc_tokens]
        self.avg_dl = (sum(self.doc_lens) / self.n_docs) if self.n_docs > 0 else 1.0
        self.avg_dl = max(self.avg_dl, 1.0)

        self.doc_freqs = {}
        for toks in self.doc_tokens:
            for term in set(toks):
                self.doc_freqs[term] = self.doc_freqs.get(term, 0) + 1

    def score_all(self, query: str) -> np.ndarray:
        if self.n_docs == 0:
            return np.zeros(0, dtype=float)
        q_tokens = tokenize_code_aware(query)
        scores = np.zeros(self.n_docs, dtype=float)
        if not q_tokens:
            return scores

        for term in q_tokens:
            df = self.doc_freqs.get(term, 0)
            if df == 0:
                continue
            idf = math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)
            for idx, toks in enumerate(self.doc_tokens):
                tf = toks.count(term)
                if tf == 0:
                    continue
                dl = self.doc_lens[idx]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
                scores[idx] += idf * ((tf * (self.k1 + 1.0)) / max(denom, 1e-9))

        return scores


class DenseSemanticIndex:
    """Dense LSA (TF-IDF + TruncatedSVD) + Character N-Gram Semantic Index."""

    def __init__(self, max_components: int = 64):
        self.max_components = max_components
        self.word_vec: Optional[TfidfVectorizer] = None
        self.char_vec: Optional[TfidfVectorizer] = None
        self.svd: Optional[TruncatedSVD] = None
        self.normalizer = Normalizer(copy=False)
        self.dense_matrix: Optional[np.ndarray] = None
        self.char_matrix: Optional[Any] = None
        self.n_docs: int = 0

    def fit(self, corpus_texts: List[str]) -> None:
        self.n_docs = len(corpus_texts)
        if self.n_docs == 0:
            self.dense_matrix = np.zeros((0, 1))
            self.char_matrix = None
            return

        self.word_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b[a-zA-Z0-9_]{1,}\b",
            max_features=5000,
        )
        word_tfidf = self.word_vec.fit_transform(corpus_texts)

        n_samples, n_features = word_tfidf.shape
        if n_samples >= 4 and n_features >= 4:
            n_comp = min(self.max_components, n_samples - 1, n_features - 1)
            self.svd = TruncatedSVD(n_components=max(2, n_comp), random_state=42)
            reduced = self.svd.fit_transform(word_tfidf)
            self.dense_matrix = self.normalizer.fit_transform(reduced)
        else:
            self.svd = None
            self.dense_matrix = self.normalizer.fit_transform(word_tfidf.toarray())

        self.char_vec = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            max_features=4000,
        )
        self.char_matrix = self.char_vec.fit_transform(corpus_texts)

    @property
    def vector_dim(self) -> int:
        if self.dense_matrix is None or self.dense_matrix.size == 0:
            return 0
        return int(self.dense_matrix.shape[1])

    def score_all(self, query: str) -> np.ndarray:
        if self.n_docs == 0 or self.word_vec is None or self.dense_matrix is None:
            return np.zeros(0, dtype=float)

        q_word = self.word_vec.transform([query])
        if self.svd is not None:
            q_dense = self.normalizer.transform(self.svd.transform(q_word))
        else:
            q_dense = self.normalizer.transform(q_word.toarray())

        dense_sim = cosine_similarity(q_dense, self.dense_matrix)[0]

        if self.char_vec is not None and self.char_matrix is not None:
            q_char = self.char_vec.transform([query])
            char_sim = cosine_similarity(q_char, self.char_matrix)[0]
            return 0.72 * dense_sim + 0.28 * char_sim

        return dense_sim


@dataclass
class RAGResult:
    query: str
    expanded_query: str
    skill_code: str
    chunks: List[Dict[str, Any]] = field(default_factory=list)
    context_text: str = ""
    citations: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


class RAGKnowledgeStore:
    """SQLite-backed document & chunk store for DataMind RAG."""

    def __init__(
        self,
        conn: Optional[sqlite3.Connection] = None,
        db_path: Optional[Union[str, Path]] = None,
    ):
        self._shared_conn = conn
        self.db_path = db_path or config.DATABASE_PATH
        if self._shared_conn is None and str(self.db_path) == ":memory:":
            self._shared_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._shared_conn.row_factory = sqlite3.Row
        self._ensure_tables()

    def _get_conn(self) -> Tuple[sqlite3.Connection, bool]:
        if self._shared_conn is not None:
            self._shared_conn.row_factory = sqlite3.Row
            return self._shared_conn, False
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn, True

    def _ensure_tables(self) -> None:
        conn, should_close = self._get_conn()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rag_documents (
                        doc_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        source_type TEXT NOT NULL,
                        skill_code TEXT NOT NULL DEFAULT 'GENERAL',
                        file_path TEXT DEFAULT '',
                        chunk_count INTEGER DEFAULT 0,
                        content_hash TEXT NOT NULL,
                        created_at REAL NOT NULL
                    );
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rag_chunks (
                        chunk_id TEXT PRIMARY KEY,
                        doc_id TEXT NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        skill_code TEXT NOT NULL DEFAULT 'GENERAL',
                        modality TEXT DEFAULT '',
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        metadata_json TEXT DEFAULT '{}',
                        token_count INTEGER DEFAULT 0,
                        created_at REAL NOT NULL,
                        FOREIGN KEY (doc_id) REFERENCES rag_documents(doc_id) ON DELETE CASCADE
                    );
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_rag_chunks_skill ON rag_chunks(skill_code);"
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_rag_chunks_doc ON rag_chunks(doc_id);"
                )
        finally:
            if should_close:
                conn.close()

    def upsert_document(
        self,
        doc_id: str,
        title: str,
        source_type: str,
        skill_code: str,
        chunks: List[Dict[str, Any]],
        file_path: str = "",
        content_hash: Optional[str] = None,
    ) -> int:
        """Insert or replace a document and its chunk records."""
        now = time.time()
        clean_skill = (skill_code or "GENERAL").split(":")[0].strip().upper()
        joined = "\n".join(c.get("content", "") for c in chunks)
        doc_hash = content_hash or hashlib.sha256(joined.encode("utf-8")).hexdigest()

        conn, should_close = self._get_conn()
        try:
            # Skip redundant rewrite if exact content_hash already stored for doc_id
            cur = conn.cursor()
            cur.execute("SELECT content_hash FROM rag_documents WHERE doc_id = ?;", (doc_id,))
            existing = cur.fetchone()
            if existing and existing["content_hash"] == doc_hash:
                return len(chunks)

            with conn:
                conn.execute("DELETE FROM rag_chunks WHERE doc_id = ?;", (doc_id,))
                conn.execute(
                    """
                    INSERT INTO rag_documents (
                        doc_id, title, source_type, skill_code, file_path, chunk_count, content_hash, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(doc_id) DO UPDATE SET
                        title = excluded.title,
                        source_type = excluded.source_type,
                        skill_code = excluded.skill_code,
                        file_path = excluded.file_path,
                        chunk_count = excluded.chunk_count,
                        content_hash = excluded.content_hash,
                        created_at = excluded.created_at;
                    """,
                    (doc_id, title, source_type, clean_skill, file_path, len(chunks), doc_hash, now),
                )

                for idx, ch in enumerate(chunks):
                    chunk_id = ch.get("chunk_id") or f"{doc_id}::c{idx:03d}"
                    c_skill = (ch.get("skill_code") or clean_skill).upper()
                    c_mod = ch.get("modality", "")
                    c_title = ch.get("title") or title
                    c_text = ch.get("content", "").strip()
                    if not c_text:
                        continue
                    meta = ch.get("metadata") or {"source_type": source_type, "doc_title": title}
                    tok_cnt = len(tokenize_code_aware(c_text))
                    conn.execute(
                        """
                        INSERT INTO rag_chunks (
                            chunk_id, doc_id, chunk_index, skill_code, modality, title, content, metadata_json, token_count, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (chunk_id, doc_id, idx, c_skill, c_mod, c_title, c_text, json.dumps(meta), tok_cnt, now),
                    )
            return len(chunks)
        finally:
            if should_close:
                conn.close()

    def load_all_chunks(self) -> List[Dict[str, Any]]:
        conn, should_close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT c.chunk_id, c.doc_id, c.chunk_index, c.skill_code, c.modality,
                       c.title, c.content, c.metadata_json, c.token_count,
                       d.source_type, d.title AS doc_title
                FROM rag_chunks c
                JOIN rag_documents d ON c.doc_id = d.doc_id
                ORDER BY c.doc_id, c.chunk_index;
                """
            )
            rows = cur.fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                try:
                    meta = json.loads(r["metadata_json"] or "{}")
                except Exception:
                    meta = {}
                out.append({
                    "chunk_id": r["chunk_id"],
                    "doc_id": r["doc_id"],
                    "chunk_index": r["chunk_index"],
                    "skill_code": r["skill_code"],
                    "modality": r["modality"],
                    "title": r["title"],
                    "doc_title": r["doc_title"],
                    "source_type": r["source_type"],
                    "content": r["content"],
                    "metadata": meta,
                    "token_count": r["token_count"],
                })
            return out
        finally:
            if should_close:
                conn.close()

    def list_documents(self) -> List[Dict[str, Any]]:
        conn, should_close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT doc_id, title, source_type, skill_code, file_path, chunk_count, created_at
                FROM rag_documents
                ORDER BY created_at DESC, title ASC;
                """
            )
            return [dict(r) for r in cur.fetchall()]
        finally:
            if should_close:
                conn.close()

    def delete_document(self, doc_id: str) -> bool:
        conn, should_close = self._get_conn()
        try:
            with conn:
                conn.execute("DELETE FROM rag_chunks WHERE doc_id = ?;", (doc_id,))
                cur = conn.execute("DELETE FROM rag_documents WHERE doc_id = ?;", (doc_id,))
                return cur.rowcount > 0
        finally:
            if should_close:
                conn.close()


class HybridRAGEngine:
    """
    Production Hybrid RAG Engine uniting:
    - Seeded canonical S1-S6 curriculum, 5-modality deck, rubrics, and pitfall rules
    - User/Teacher ingested files & notes (.md, .txt, .csv, .json)
    - Dynamic live DataFrame schema & statistical grounding chunks
    - Dual retrieval (BM25 + LSA Dense SVD + Char N-Grams) with Reciprocal Rank Fusion
    """

    def __init__(
        self,
        conn: Optional[sqlite3.Connection] = None,
        db_path: Optional[Union[str, Path]] = None,
    ):
        self.store = RAGKnowledgeStore(conn=conn, db_path=db_path)
        self.bm25 = BM25Index()
        self.dense = DenseSemanticIndex()
        self._cached_chunks: List[Dict[str, Any]] = []
        self._index_dirty = True
        self.ensure_core_knowledge_indexed()

    def ensure_core_knowledge_indexed(self) -> None:
        """Seed and verify canonical S1-S6 curriculum, rubrics, and guardrails corpus."""
        from ai.explanation_variety_engine import CANONICAL_EXPLANATION_BANK
        from ai.prompts import CANONICAL_SKILL_META

        # 1. Curriculum & 5 Cognitive Modalities (S1-S6)
        curriculum_chunks: List[Dict[str, Any]] = []
        for skill_code in ("S1", "S2", "S3", "S4", "S5", "S6"):
            bank_entry = CANONICAL_EXPLANATION_BANK.get(skill_code, {})
            meta_entry = CANONICAL_SKILL_META.get(skill_code, {})
            skill_title = bank_entry.get("title") or meta_entry.get("name", skill_code)
            focus = meta_entry.get("focus", "")

            if focus:
                curriculum_chunks.append({
                    "chunk_id": f"curr_{skill_code}_overview",
                    "skill_code": skill_code,
                    "modality": "overview",
                    "title": f"{skill_code}: {skill_title} — Core Scope",
                    "content": (
                        f"Canonical Curriculum Skill {skill_code}: {skill_title}. "
                        f"Focus: {focus} Category: {meta_entry.get('category', 'Data Science')}."
                    ),
                })

            for mod in ("procedural", "formulaic", "analogical", "visual", "causal"):
                mod_data = bank_entry.get(mod)
                if isinstance(mod_data, dict):
                    summary = mod_data.get("summary", "")
                    body = mod_data.get("content", "")
                    curriculum_chunks.append({
                        "chunk_id": f"curr_{skill_code}_{mod}",
                        "skill_code": skill_code,
                        "modality": mod,
                        "title": f"{skill_code} ({mod.title()}): {summary or skill_title}",
                        "content": f"[{skill_code} - {skill_title} | {mod.title()}] {summary}\n{body}".strip(),
                    })

        self.store.upsert_document(
            doc_id=f"{CORPUS_VERSION}_curriculum",
            title="DataMind Canonical Curriculum (S1–S6 Multi-Modal Knowledge)",
            source_type="curriculum",
            skill_code="GENERAL",
            chunks=curriculum_chunks,
        )

        # 2. Verified Pandas Rules, Pitfalls & Scaffolding Guardrails (S1-S6 + Pedagogical Policies)
        pitfall_chunks: List[Dict[str, Any]] = [
            {
                "chunk_id": "rule_S1_imputation_guard",
                "skill_code": "S1",
                "modality": "causal",
                "title": "S1 Missing Value Imputation Protocol (Skewness & Reassignment)",
                "content": (
                    "S1 Rule: Before imputing missing values (`NaN`), inspect `df[col].isna().sum()` and `df[col].skew()`. "
                    "When data is skewed or has outliers (`|skew| >= 0.5`), use Median imputation (`df[col].fillna(df[col].median())`) "
                    "because median minimizes L1 absolute deviation loss and resists outlier distortion. Avoid mean imputation on skewed "
                    "features like Income or ExamScore. Always assign back `df[col] = ...` instead of discarding the result."
                ),
            },
            {
                "chunk_id": "rule_S2_dedup_guard",
                "skill_code": "S2",
                "modality": "procedural",
                "title": "S2 Deduplication & Data Leakage Prevention",
                "content": (
                    "S2 Rule: Exact or business-key duplicate rows inflate sample count N, underestimate standard error by sqrt(k), "
                    "and cause train/test data leakage. Inspect with `df.duplicated(subset=[col]).sum()` and clean with "
                    "`df = df.drop_duplicates(subset=[col], keep='first')` so the first occurrence is retained."
                ),
            },
            {
                "chunk_id": "rule_S3_dtype_guard",
                "skill_code": "S3",
                "modality": "procedural",
                "title": "S3 Currency String Cleaning & Float Casting",
                "content": (
                    "S3 Rule: Currency symbols like '$' or commas force numerical columns into `object` (string) dtype, causing string "
                    "concatenation instead of addition or `TypeError` on aggregations. Always pass `regex=False` when replacing literal "
                    "`'$'`: `df[col] = df[col].str.replace('$', '', regex=False).astype(float)`."
                ),
            },
            {
                "chunk_id": "rule_S4_groupby_guard",
                "skill_code": "S4",
                "modality": "formulaic",
                "title": "S4 GroupBy Split-Apply-Combine & Simpson's Paradox",
                "content": (
                    "S4 Rule: Use `df.groupby('Category')[col].mean()` to compute conditional expectations `E[Y | C=k]` per segment. "
                    "Segmenting prevents Simpson's Paradox where pooled global averages mask opposite trends within subgroups."
                ),
            },
            {
                "chunk_id": "rule_S5_outlier_guard",
                "skill_code": "S5",
                "modality": "formulaic",
                "title": "S5 Outlier Detection via Tukey IQR Fences & Threshold Filtering",
                "content": (
                    "S5 Rule: Outliers distort L2 losses (mean, variance, OLS regression slopes) quadratically. Compute IQR = Q3 - Q1 "
                    "using `.quantile(0.75) - .quantile(0.25)`, with Tukey fences `[Q1 - 1.5*IQR, Q3 + 1.5*IQR]`, or apply domain "
                    "threshold filtering via boolean indexing `df = df[df[col] <= threshold]`."
                ),
            },
            {
                "chunk_id": "rule_S6_scaling_guard",
                "skill_code": "S6",
                "modality": "formulaic",
                "title": "S6 Min-Max Normalization & Zero-Range Edge Case",
                "content": (
                    "S6 Rule: Min-Max scaling maps values onto `[0, 1]` via `(x - x.min()) / (x.max() - x.min())`. This prevents high-scale "
                    "features (e.g. Salary) from dominating Euclidean distance metrics (KNN, K-Means) and stabilizes Gradient Descent. "
                    "Always verify `max - min != 0` to prevent division by zero."
                ),
            },
            {
                "chunk_id": "rule_pedagogy_autonomy",
                "skill_code": "GENERAL",
                "modality": "pedagogy",
                "title": "Wood, Bruner & Ross (1976) Capability-Preserving Scaffolding Policy",
                "content": (
                    "DataMind Pedagogy: Autonomy Dial spans 5 levels: Level 0 (Do it for me: full worked demo), Level 1 (Do + Explain: "
                    "subgoals and rationale), Level 2 (Prompt Me: faded syntax skeleton with `___` blanks, no complete line leak), "
                    "Level 3 (Check My Work: critique bugs without giving final code), Level 4 (Hands-off: independent assessment). "
                    "Instructors operate in Reference/Faculty Mode with unrestricted curriculum visibility."
                ),
            },
            {
                "chunk_id": "rule_stat_correlation_causation",
                "skill_code": "GENERAL",
                "modality": "causal",
                "title": "Fundamental Causal Principle: Correlation Does Not Imply Causation",
                "content": (
                    "Statistical Rigor Rule: Pearson correlation coefficient `r` measures linear association only, and Spearman `rho` "
                    "measures monotonic rank association. Even high correlation (`r = 0.89`) never proves causation from observational "
                    "data because of lurking confounders (fork `X <- Z -> Y`) or reverse causality."
                ),
            },
        ]

        self.store.upsert_document(
            doc_id=f"{CORPUS_VERSION}_rules",
            title="DataMind Verified Pandas Rules & Pedagogical Guardrails",
            source_type="rules",
            skill_code="GENERAL",
            chunks=pitfall_chunks,
        )

        # 3. Diagnostic Rubric & Misconception Bank
        rubric_chunks: List[Dict[str, Any]] = []
        try:
            from ui.pages.assessments import QUESTION_BANK

            for qb_skill, items in QUESTION_BANK.items():
                for item in items:
                    q_id = item.get("id", "Q")
                    q_txt = item.get("question") or item.get("scenario") or ""
                    opts = item.get("options", [])
                    c_idx = item.get("correct_index", 0)
                    correct_opt = opts[c_idx] if 0 <= c_idx < len(opts) else ""
                    rationale = item.get("rationale", "")
                    q_lower = q_txt.lower()
                    # Map diagnostic item to canonical SKILL_MAP code cleanly
                    mapped_skill = qb_skill
                    if any(k in q_lower for k in ("missing", "impute", "imputation", "dropna", "non-null")):
                        mapped_skill = "S1"
                    elif any(k in q_lower for k in ("duplicate", "deduplicat")):
                        mapped_skill = "S2"
                    elif any(k in q_lower for k in ("outlier", "box plot", "iqr", "extreme")):
                        mapped_skill = "S5"

                    rubric_chunks.append({
                        "chunk_id": f"rubric_{q_id}",
                        "skill_code": mapped_skill,
                        "modality": "rubric",
                        "title": f"Diagnostic Rubric {q_id} ({item.get('skill_name', mapped_skill)})",
                        "content": (
                            f"[Rubric {q_id} | Skill {mapped_skill}] Question: {q_txt}\n"
                            f"Verified Answer: {correct_opt}\n"
                            f"Pedagogical Rationale: {rationale}"
                        ),
                    })
        except Exception:
            pass

        if rubric_chunks:
            self.store.upsert_document(
                doc_id=f"{CORPUS_VERSION}_rubrics",
                title="DataMind Assessment Rubrics & Misconception Rationales",
                source_type="rubric",
                skill_code="GENERAL",
                chunks=rubric_chunks,
            )

        self._index_dirty = True

    def _rebuild_index_if_needed(self) -> None:
        if not self._index_dirty and self._cached_chunks:
            return
        self._cached_chunks = self.store.load_all_chunks()
        corpus_texts = [f"{c.get('title', '')}\n{c.get('content', '')}" for c in self._cached_chunks]
        self.bm25.fit(corpus_texts)
        self.dense.fit(corpus_texts)
        self._index_dirty = False

    def ingest_text(
        self,
        title: str,
        text: str,
        skill_code: str = "GENERAL",
        source_type: str = "teacher_doc",
        doc_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Chunk, sanitize, and index custom text/markdown notes into SQLite RAG store."""
        _, clean_text, _ = GuardrailPipeline.redact_output(text)
        raw_chunks = TextChunker.chunk_text(clean_text, doc_title=title)
        if not raw_chunks:
            return {"success": False, "doc_id": None, "chunk_count": 0, "error": "Empty document content."}

        clean_skill = (skill_code or "GENERAL").split(":")[0].strip().upper()
        digest = hashlib.sha256(f"{title}:{clean_text}".encode("utf-8")).hexdigest()[:12]
        final_doc_id = doc_id or f"custom_{clean_skill}_{digest}"

        structured_chunks = [
            {
                "chunk_id": f"{final_doc_id}::c{idx:03d}",
                "skill_code": clean_skill,
                "modality": "document",
                "title": ch["title"],
                "content": ch["content"],
                "metadata": {"source_type": source_type, "doc_title": title},
            }
            for idx, ch in enumerate(raw_chunks)
        ]

        cnt = self.store.upsert_document(
            doc_id=final_doc_id,
            title=title,
            source_type=source_type,
            skill_code=clean_skill,
            chunks=structured_chunks,
            content_hash=digest,
        )
        self._index_dirty = True
        self._rebuild_index_if_needed()
        return {"success": True, "doc_id": final_doc_id, "chunk_count": cnt, "title": title}

    def ingest_file(
        self,
        file_path: Union[str, Path],
        skill_code: str = "GENERAL",
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Ingest .md, .txt, .csv, or .json files into persistent RAG index."""
        p = Path(file_path)
        if not p.exists():
            return {"success": False, "doc_id": None, "chunk_count": 0, "error": f"File not found: {file_path}"}

        doc_title = title or p.stem
        ext = p.suffix.lower()
        clean_skill = (skill_code or "GENERAL").split(":")[0].strip().upper()

        try:
            if ext == ".csv":
                df = pd.read_csv(p)
                text_parts = [f"# CSV Dataset Summary: {p.name}", f"Dimensions: {df.shape[0]} rows x {df.shape[1]} columns"]
                for col in df.columns:
                    col_sum = ToolRegistry.get_column_summary(df, str(col))
                    text_parts.append(f"Column `{col}`: {json.dumps(col_sum)}")
                text_content = "\n\n".join(text_parts)
                src_type = "dataset_doc"
            elif ext == ".json":
                raw = json.loads(p.read_text(encoding="utf-8"))
                text_content = f"# JSON Knowledge Document: {p.name}\n\n{json.dumps(raw, indent=2)}"
                src_type = "teacher_doc"
            else:
                text_content = p.read_text(encoding="utf-8", errors="ignore")
                src_type = "teacher_doc"
        except Exception as ex:
            return {"success": False, "doc_id": None, "chunk_count": 0, "error": f"Failed reading file: {ex}"}

        res = self.ingest_text(
            title=doc_title,
            text=text_content,
            skill_code=clean_skill,
            source_type=src_type,
        )
        return res

    @staticmethod
    def build_live_dataset_chunks(
        df: Optional[pd.DataFrame],
        skill_code: str = "S1",
        task_context: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Convert active DataFrame + ToolRegistry metrics into verifiable ephemeral RAG chunks."""
        if df is None or df.empty:
            return []

        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        live_chunks: List[Dict[str, Any]] = []

        # 1. Overview & missingness profile chunk
        missing_info = ToolRegistry.detect_missing_summary(df)
        dup_cnt = int(df.duplicated().sum())
        col_list = ", ".join(f"`{c}` ({df[c].dtype})" for c in df.columns)
        overview_text = (
            f"[Live Dataset Profile] Rows: {len(df)}, Columns: {len(df.columns)} ({col_list}). "
            f"Exact duplicate rows: {dup_cnt}. "
            f"Missing value summary: {json.dumps(missing_info.get('columns_with_missing', {}))}."
        )
        _, safe_overview, _ = GuardrailPipeline.redact_output(overview_text)
        live_chunks.append({
            "chunk_id": "live_df_overview",
            "doc_id": "live_dataset",
            "skill_code": clean_skill,
            "modality": "dataset",
            "title": "Active Dataset Schema & Missingness Profile",
            "doc_title": "Active Dataset (`df`)",
            "source_type": "dataset_live",
            "content": safe_overview,
        })

        # 2. Target column detailed empirical chunk (median, IQR outliers, unique values)
        target_col = (task_context or {}).get("target_column")
        inspect_cols: List[str] = []
        if target_col and target_col in df.columns:
            inspect_cols.append(str(target_col))
        for c in df.columns:
            if str(c) not in inspect_cols and len(inspect_cols) < 4:
                inspect_cols.append(str(c))

        for c in inspect_cols:
            col_sum = ToolRegistry.get_column_summary(df, c)
            extra = ""
            if pd.api.types.is_numeric_dtype(df[c]):
                iqr_info = ToolRegistry.detect_outliers_iqr(df, c)
                extra = f" | IQR Outliers: {json.dumps(iqr_info)}"
            col_txt = f"[Live Column Stats `{c}`] {json.dumps(col_sum)}{extra}"
            _, safe_col_txt, _ = GuardrailPipeline.redact_output(col_txt)
            live_chunks.append({
                "chunk_id": f"live_col_{c}",
                "doc_id": "live_dataset",
                "skill_code": clean_skill,
                "modality": "dataset",
                "title": f"Live Column Telemetry: `{c}`",
                "doc_title": "Active Dataset (`df`)",
                "source_type": "dataset_live",
                "content": safe_col_txt,
            })

        return live_chunks

    def retrieve(
        self,
        query: str,
        skill_code: str = "S1",
        df: Optional[pd.DataFrame] = None,
        task_context: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
        include_live_dataset: bool = True,
        user_role: str = "student",
    ) -> RAGResult:
        """
        Execute Hybrid Retrieval (BM25 + Dense SVD/Char Cosine + RRF Fusion + Skill Affinity).
        Filters instructor-only rubric/answer-key chunks from student context to prevent leaks.
        """
        self._rebuild_index_if_needed()
        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        clean_role = (user_role or "student").strip().lower()
        is_educator = clean_role in ("instructor", "admin")
        expanded_q = MultilingualQueryExpander.expand(query, skill_code=clean_skill)

        # Combine persistent store chunks + ephemeral live dataset chunks
        candidates: List[Dict[str, Any]] = [dict(c) for c in self._cached_chunks]
        live_chunks: List[Dict[str, Any]] = []
        if include_live_dataset and df is not None:
            live_chunks = self.build_live_dataset_chunks(df, clean_skill, task_context=task_context)
            candidates.extend(live_chunks)

        if not candidates:
            return RAGResult(query=query, expanded_query=expanded_q, skill_code=clean_skill)

        n_persisted = len(self._cached_chunks)
        n_total = len(candidates)

        # Compute BM25 scores over persisted + live chunks
        bm25_scores = np.zeros(n_total, dtype=float)
        if n_persisted > 0:
            bm25_scores[:n_persisted] = self.bm25.score_all(expanded_q)
        if live_chunks:
            live_bm25 = BM25Index()
            live_bm25.fit([f"{c['title']}\n{c['content']}" for c in live_chunks])
            bm25_scores[n_persisted:] = live_bm25.score_all(expanded_q)

        # Compute Dense Cosine scores over persisted + live chunks
        dense_scores = np.zeros(n_total, dtype=float)
        if n_persisted > 0:
            dense_scores[:n_persisted] = self.dense.score_all(expanded_q)
        if live_chunks and self.dense.word_vec is not None:
            try:
                live_texts = [f"{c['title']}\n{c['content']}" for c in live_chunks]
                l_word = self.dense.word_vec.transform(live_texts)
                q_word = self.dense.word_vec.transform([expanded_q])
                dense_scores[n_persisted:] = cosine_similarity(q_word, l_word)[0]
            except Exception:
                dense_scores[n_persisted:] = 0.35

        # Reciprocal Rank Fusion (RRF) with k=35
        rrf_k = 35.0
        bm25_order = np.argsort(-bm25_scores)
        dense_order = np.argsort(-dense_scores)
        bm25_rank = np.empty(n_total, dtype=int)
        dense_rank = np.empty(n_total, dtype=int)
        bm25_rank[bm25_order] = np.arange(n_total)
        dense_rank[dense_order] = np.arange(n_total)

        scored_items: List[Tuple[float, Dict[str, Any]]] = []
        for idx, item in enumerate(candidates):
            src_type = item.get("source_type", "")
            content_low = (item.get("content") or "").lower()
            # Strict RBAC: Never inject assessment rubric answer keys into non-educator retrieval
            if not is_educator and (
                src_type == "rubric"
                or "verified answer:" in content_low
                or "answer key" in content_low
            ):
                continue

            r_bm25 = 1.0 / (rrf_k + bm25_rank[idx] + 1.0)
            r_dense = 1.15 / (rrf_k + dense_rank[idx] + 1.0)

            # Metadata skill affinity boost, live empirical boost & teacher material priority
            c_skill = (item.get("skill_code") or "GENERAL").upper()
            skill_boost = 0.0
            if src_type == "dataset_live":
                skill_boost = 0.028
            elif c_skill == clean_skill:
                skill_boost = 0.032
            elif c_skill == "GENERAL":
                skill_boost = 0.008
            if src_type == "teacher_doc" and (c_skill == clean_skill or c_skill == "GENERAL"):
                skill_boost += 0.012

            # Bonus when exact active task target column appears in chunk
            target_col = (task_context or {}).get("target_column")
            col_boost = 0.010 if (target_col and target_col.lower() in item["content"].lower()) else 0.0

            rrf_total = r_bm25 + r_dense + skill_boost + col_boost
            enriched = dict(item)
            enriched["bm25_score"] = round(float(bm25_scores[idx]), 4)
            enriched["dense_score"] = round(float(dense_scores[idx]), 4)
            enriched["rrf_score"] = round(float(rrf_total), 5)
            scored_items.append((rrf_total, enriched))

        scored_items.sort(key=lambda x: x[0], reverse=True)

        # Diversity filter (avoid near-duplicate chunks via Jaccard overlap > 0.80)
        selected: List[Dict[str, Any]] = []
        selected_token_sets: List[set] = []
        for _, cand in scored_items:
            cand_tokens = set(tokenize_code_aware(cand["content"]))
            is_dup = False
            for prev_toks in selected_token_sets:
                if cand_tokens and prev_toks:
                    jacc = len(cand_tokens & prev_toks) / max(len(cand_tokens | prev_toks), 1)
                    if jacc > 0.80:
                        is_dup = True
                        break
            if is_dup:
                continue
            selected.append(cand)
            selected_token_sets.append(cand_tokens)
            if len(selected) >= top_k:
                break

        # Guarantee at least one live empirical dataset chunk when active DataFrame is provided
        if include_live_dataset and live_chunks and not any(c["source_type"] == "dataset_live" for c in selected):
            live_cands = [cand for _, cand in scored_items if cand["source_type"] == "dataset_live"]
            if live_cands and selected:
                if len(selected) >= top_k and top_k >= 2:
                    selected[-1] = live_cands[0]
                elif len(selected) < top_k:
                    selected.append(live_cands[0])

        # Format grounded context & citations
        context_lines = ["### [RETRIEVED RAG EVIDENCE — USE THIS AS AUTHORITATIVE GROUND TRUTH]"]
        citations: List[str] = []
        for rank, ch in enumerate(selected, 1):
            src_label = f"{ch['title']} [{ch['skill_code']}]"
            if src_label not in citations:
                citations.append(src_label)
            context_lines.append(
                f"[{rank}] Source: `{ch['chunk_id']}` | Skill: `{ch['skill_code']}` | "
                f"Type: `{ch['source_type']}` | RRF: {ch['rrf_score']:.4f}\n{ch['content']}"
            )

        top_score = selected[0]["rrf_score"] if selected else 0.0
        avg_dense = round(
            sum(c["dense_score"] for c in selected) / max(len(selected), 1), 4
        )
        skill_matches = sum(1 for c in selected if c["skill_code"] == clean_skill or c["source_type"] == "dataset_live")
        has_live = any(c["source_type"] == "dataset_live" for c in selected)

        metrics = {
            "total_indexed_chunks": n_persisted,
            "live_dataset_chunks": len(live_chunks),
            "vector_dim": self.dense.vector_dim,
            "retrieved_count": len(selected),
            "top_rrf_score": top_score,
            "avg_dense_cosine": avg_dense,
            "skill_alignment_ratio": round(skill_matches / max(len(selected), 1), 2),
            "dataset_grounded": has_live,
        }

        return RAGResult(
            query=query,
            expanded_query=expanded_q,
            skill_code=clean_skill,
            chunks=selected,
            context_text="\n\n".join(context_lines),
            citations=citations,
            metrics=metrics,
        )

    def get_stats(self) -> Dict[str, Any]:
        """Return index statistics for diagnostics UI."""
        self._rebuild_index_if_needed()
        docs = self.store.list_documents()
        return {
            "total_documents": len(docs),
            "total_chunks": len(self._cached_chunks),
            "vector_dimension": self.dense.vector_dim,
            "retriever_mode": "Hybrid (Okapi BM25 + TF-IDF/TruncatedSVD Dense + Char N-Gram + RRF)",
            "documents": docs,
        }

    def evaluate_benchmark(self, top_k: int = 3) -> Dict[str, Any]:
        """Run built-in S1-S6 retrieval evaluation measuring Hit@K, MRR, and Skill Precision."""
        benchmark_cases = [
            ("Why use median instead of mean when data is skewed?", "S1", "median"),
            ("ExamScore me missing values kaisy fill karein?", "S1", "fillna"),
            ("How do I prevent duplicate rows from causing data leakage?", "S2", "drop_duplicates"),
            ("Strip dollar sign from Price string and convert to float", "S3", "astype"),
            ("How does groupby mean prevent Simpson's paradox?", "S4", "groupby"),
            ("Calculate IQR and Tukey fences to remove extreme anomalies", "S5", "iqr"),
            ("Why normalize features between 0 and 1 before KNN?", "S6", "min"),
        ]

        hits = 0
        rr_sum = 0.0
        skill_matched = 0
        details: List[Dict[str, Any]] = []

        for q, expected_skill, expected_kw in benchmark_cases:
            res = self.retrieve(query=q, skill_code=expected_skill, top_k=top_k, include_live_dataset=False)
            first_hit_rank = None
            for idx, ch in enumerate(res.chunks, 1):
                if expected_kw in ch["content"].lower() and ch["skill_code"] == expected_skill:
                    first_hit_rank = idx
                    break
            if first_hit_rank is not None:
                hits += 1
                rr_sum += 1.0 / first_hit_rank
            if res.chunks and res.chunks[0]["skill_code"] == expected_skill:
                skill_matched += 1
            details.append({
                "query": q,
                "expected_skill": expected_skill,
                "hit": first_hit_rank is not None,
                "rank": first_hit_rank,
                "top_source": res.chunks[0]["chunk_id"] if res.chunks else None,
            })

        n = len(benchmark_cases)
        return {
            "total_queries": n,
            "top_k": top_k,
            "hit_rate_at_k": round((hits / n) * 100, 1),
            "mrr": round(rr_sum / n, 3),
            "top1_skill_precision": round((skill_matched / n) * 100, 1),
            "details": details,
        }
