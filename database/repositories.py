"""
Database repositories for DataMind.
Enforces parameterized queries, user data ownership, and transaction safety across all 13 tables.
"""

import sqlite3
from typing import Optional, List, Dict, Any
from pathlib import Path


class UserRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create(self, full_name: str, email: str, password_hash: str, password_salt: str = "", username: Optional[str] = None) -> int:
        uname = username if username else email.split("@")[0]
        query = """
            INSERT INTO users (full_name, username, email, password_hash, password_salt)
            VALUES (?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (full_name.strip(), uname.strip(), email.strip().lower(), password_hash, password_salt))
            return cursor.lastrowid

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM users WHERE email = ? COLLATE NOCASE"
        cursor = self.conn.cursor()
        cursor.execute(query, (email.strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM users WHERE id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


class SkillRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_all(self) -> List[Dict[str, Any]]:
        query = "SELECT * FROM skills ORDER BY skill_code ASC"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return [dict(r) for r in cursor.fetchall()]

    def get_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM skills WHERE skill_code = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (code,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_by_id(self, skill_id: int) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM skills WHERE id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (skill_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


class DatasetRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create(self, user_id: int, filename: str, stored_path: str, file_type: str,
               file_size: int, row_count: int, column_count: int) -> int:
        query = """
            INSERT INTO datasets (user_id, name, original_filename, filename, stored_path, file_type, file_size, row_count, column_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (user_id, filename, filename, filename, stored_path, file_type, file_size, row_count, column_count))
            return cursor.lastrowid

    def get_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT id, user_id, COALESCE(filename, name) AS filename, stored_path,
                   file_type, COALESCE(file_size, 0) AS file_size, row_count, column_count,
                   COALESCE(created_at, uploaded_at) AS created_at
            FROM datasets
            WHERE user_id = ?
            ORDER BY id DESC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        return [dict(r) for r in cursor.fetchall()]

    def get_by_id_and_user(self, dataset_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM datasets WHERE id = ? AND user_id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (dataset_id, user_id))
        row = cursor.fetchone()
        return dict(row) if row else None

    def delete(self, dataset_id: int, user_id: int) -> bool:
        ds = self.get_by_id_and_user(dataset_id, user_id)
        if not ds:
            return False
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, user_id))
        # Remove file from disk safely
        try:
            path = Path(ds["stored_path"])
            if path.exists():
                path.unlink()
        except Exception:
            pass
        return True


class LearnerStateRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_or_create(self, user_id: int, skill_id: int, initial_alpha: float = 2.0, initial_beta: float = 2.0) -> Dict[str, Any]:
        query = "SELECT * FROM learner_states WHERE user_id = ? AND skill_id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id, skill_id))
        row = cursor.fetchone()
        if row:
            return dict(row)

        prob = initial_alpha / (initial_alpha + initial_beta)
        with self.conn:
            write_cur = self.conn.cursor()
            write_cur.execute(
                """
                INSERT INTO learner_states (user_id, skill_id, alpha, beta, predicted_probability, current_level, recommended_level)
                VALUES (?, ?, ?, ?, ?, 0, 0)
                """,
                (user_id, skill_id, initial_alpha, initial_beta, prob)
            )
            state_id = write_cur.lastrowid

        read_cur = self.conn.cursor()
        read_cur.execute("SELECT * FROM learner_states WHERE id = ?", (state_id,))
        res = read_cur.fetchone()
        return dict(res) if res else {}

    def get_all_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT ls.*, s.skill_code, s.skill_name, s.category
            FROM learner_states ls
            JOIN skills s ON ls.skill_id = s.id
            WHERE ls.user_id = ?
            ORDER BY s.skill_code ASC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        return [dict(r) for r in cursor.fetchall()]

    def update_state(self, user_id: int, skill_id: int, alpha: float, beta: float,
                     prob: float, recommended_level: int, current_level: Optional[int] = None) -> None:
        with self.conn:
            cursor = self.conn.cursor()
            if current_level is not None:
                cursor.execute(
                    """
                    UPDATE learner_states
                    SET alpha = ?, beta = ?, predicted_probability = ?,
                        recommended_level = ?, current_level = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND skill_id = ?
                    """,
                    (alpha, beta, prob, recommended_level, current_level, user_id, skill_id)
                )
            else:
                cursor.execute(
                    """
                    UPDATE learner_states
                    SET alpha = ?, beta = ?, predicted_probability = ?,
                        recommended_level = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND skill_id = ?
                    """,
                    (alpha, beta, prob, recommended_level, user_id, skill_id)
                )

    def set_current_level(self, user_id: int, skill_id: int, level: int) -> None:
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                UPDATE learner_states
                SET current_level = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND skill_id = ?
                """,
                (level, user_id, skill_id)
            )


class AttemptRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def log_attempt(
        self, user_id: int, skill_id: int, autonomy_level: int,
        recommended_level: int, predicted_probability: float, actual_outcome: int,
        task_id: Optional[int] = None, dataset_id: Optional[int] = None,
        student_confidence: int = 3, score: float = 1.0,
        time_taken: float = 0.0, assistance_count: int = 0,
        evidence_type: str = "independent_attempt",
        confidence_error: float = 0.0, brier_score: float = 0.0,
        task_difficulty: int = 1
    ) -> int:
        query = """
            INSERT INTO attempts (
                user_id, task_id, skill_id, dataset_id, autonomy_level,
                recommended_level, predicted_probability, student_confidence,
                actual_outcome, score, time_taken, assistance_count, evidence_type,
                confidence_error, brier_score, task_difficulty
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (
                user_id, task_id, skill_id, dataset_id, autonomy_level,
                recommended_level, predicted_probability, student_confidence,
                actual_outcome, score, time_taken, assistance_count, evidence_type,
                confidence_error, brier_score, task_difficulty
            ))
            return cursor.lastrowid

    def get_history_for_user(self, user_id: int, skill_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if skill_id:
            query = """
                SELECT a.*, s.skill_code, s.skill_name
                FROM attempts a
                JOIN skills s ON a.skill_id = s.id
                WHERE a.user_id = ? AND a.skill_id = ?
                ORDER BY a.created_at ASC
            """
            params = (user_id, skill_id)
        else:
            query = """
                SELECT a.*, s.skill_code, s.skill_name
                FROM attempts a
                JOIN skills s ON a.skill_id = s.id
                WHERE a.user_id = ?
                ORDER BY a.created_at ASC
            """
            params = (user_id,)
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return [dict(r) for r in cursor.fetchall()]


class AutonomyEventRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def log_event(self, user_id: int, skill_id: int, prev_lvl: int, new_lvl: int, reason: str) -> int:
        query = """
            INSERT INTO autonomy_events (user_id, skill_id, previous_level, new_level, reason)
            VALUES (?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (user_id, skill_id, prev_lvl, new_lvl, reason))
            return cursor.lastrowid

    def get_events_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT ae.*, s.skill_code, s.skill_name
            FROM autonomy_events ae
            JOIN skills s ON ae.skill_id = s.id
            WHERE ae.user_id = ?
            ORDER BY ae.created_at DESC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        return [dict(r) for r in cursor.fetchall()]


class ConversationRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_or_create(self, user_id: int, dataset_id: Optional[int] = None, title: str = "Active Co-Pilot Session") -> int:
        cursor = self.conn.cursor()
        cursor.execute("SELECT id FROM conversations WHERE user_id = ? ORDER BY created_at DESC LIMIT 1", (user_id,))
        row = cursor.fetchone()
        if row:
            return row["id"]
        with self.conn:
            write_cur = self.conn.cursor()
            write_cur.execute("INSERT INTO conversations (user_id, dataset_id, title) VALUES (?, ?, ?)", (user_id, dataset_id, title))
            return write_cur.lastrowid

    def add_message(self, conversation_id: int, role: str, content: str, autonomy_level: int = 2) -> int:
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO messages (conversation_id, role, content, autonomy_level) VALUES (?, ?, ?, ?)",
                (conversation_id, role, content, autonomy_level)
            )
            return cursor.lastrowid

    def get_messages(self, conversation_id: int) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC", (conversation_id,))
        return [dict(r) for r in cursor.fetchall()]

    def clear_messages(self, conversation_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))


class ExplanationFeedbackRepository:
    """Repository for Approach B: Explanation-Variety Engine and Pheromone Scoreboard tracking."""
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS explanation_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    skill_id INTEGER NOT NULL,
                    explanation_type TEXT NOT NULL,
                    explanation_id TEXT,
                    selected INTEGER DEFAULT 0,
                    subsequent_success INTEGER DEFAULT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS pheromone_scores (
                    user_id INTEGER NOT NULL,
                    modality TEXT NOT NULL,
                    score REAL NOT NULL DEFAULT 1.0,
                    selections INTEGER NOT NULL DEFAULT 0,
                    successes INTEGER NOT NULL DEFAULT 0,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, modality),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

    def record_feedback(
        self,
        user_id: int,
        skill_id: int,
        explanation_type: str,
        explanation_id: Optional[str] = None,
        selected: int = 1,
        subsequent_success: Optional[int] = None
    ) -> int:
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO explanation_feedback
                (user_id, skill_id, explanation_type, explanation_id, selected, subsequent_success)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, skill_id, explanation_type, explanation_id, selected, subsequent_success))
            return cursor.lastrowid

    def update_subsequent_success(self, feedback_id: int, success: int) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE explanation_feedback SET subsequent_success = ? WHERE id = ?",
                (success, feedback_id)
            )

    def get_user_feedback_history(self, user_id: int) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM explanation_feedback
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,))
        return [dict(r) for r in cursor.fetchall()]

    def get_or_create_pheromone_score(self, user_id: int, modality: str, default_score: float = 1.0) -> Dict[str, Any]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM pheromone_scores WHERE user_id = ? AND modality = ?", (user_id, modality))
        row = cursor.fetchone()
        if row:
            return dict(row)
        with self.conn:
            self.conn.execute("""
                INSERT OR IGNORE INTO pheromone_scores (user_id, modality, score, selections, successes)
                VALUES (?, ?, ?, 0, 0)
            """, (user_id, modality, default_score))
        cursor.execute("SELECT * FROM pheromone_scores WHERE user_id = ? AND modality = ?", (user_id, modality))
        return dict(cursor.fetchone())

    def update_pheromone_score(
        self,
        user_id: int,
        modality: str,
        delta_score: float,
        increment_selection: bool = False,
        increment_success: bool = False,
        evaporate_factor: float = 1.0
    ) -> float:
        current = self.get_or_create_pheromone_score(user_id, modality)
        new_score = max(0.1, (float(current["score"]) * evaporate_factor) + delta_score)
        sel_inc = 1 if increment_selection else 0
        succ_inc = 1 if increment_success else 0
        with self.conn:
            self.conn.execute("""
                UPDATE pheromone_scores
                SET score = ?,
                    selections = selections + ?,
                    successes = successes + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND modality = ?
            """, (new_score, sel_inc, succ_inc, user_id, modality))
        return round(new_score, 4)

    def get_all_pheromone_scores(self, user_id: int) -> Dict[str, float]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT modality, score FROM pheromone_scores WHERE user_id = ?", (user_id,))
        rows = cursor.fetchall()
        return {r["modality"]: float(r["score"]) for r in rows}

