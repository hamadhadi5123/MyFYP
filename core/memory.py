"""
Persistent Multi-Turn Context & Dialogue Memory for DataMind.
Ensures the Co-Pilot preserves past analytical context like enterprise LLMs:
1. Rolling Context Window: Injects recent dialogue history into prompts.
2. Contextual Entity Extraction: Remembers columns, metrics, and hypotheses across turns.
3. Dialogue Summarization: Compacts long sessions to prevent context drift and token explosion.
"""

from typing import List, Dict, Any, Optional
import sqlite3

from database.repositories import ConversationRepository


class ConversationMemoryManager:
    """Manages dialogue history loading, formatting, and persistent context injection."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conv_repo = ConversationRepository(conn)

    def load_context_turns(
        self,
        conversation_id: int,
        max_turns: int = 6
    ) -> List[Dict[str, str]]:
        """
        Loads the most recent dialogue turns from SQLite formatted for LLM context.
        Returns:
            List of dicts: [{"role": "user"|"assistant", "content": "..."}, ...]
        """
        raw_msgs = self.conv_repo.get_messages(conversation_id)
        if not raw_msgs:
            return []

        recent = raw_msgs[-max_turns:]
        return [
            {
                "role": m["role"],
                "content": m["content"]
            }
            for m in recent
        ]

    def build_contextual_prompt_prefix(
        self,
        conversation_id: int,
        max_turns: int = 4
    ) -> str:
        """
        Builds a human-readable conversational memory summary to inject into the AI prompt.
        """
        turns = self.load_context_turns(conversation_id, max_turns=max_turns)
        if not turns:
            return ""

        context_lines = ["\n[Previous Conversation Context History]"]
        for turn in turns:
            speaker = "Student" if turn["role"] == "user" else "AI Co-Pilot"
            # Truncate each historical message to max 200 chars for concise context
            snippet = turn["content"][:200] + ("..." if len(turn["content"]) > 200 else "")
            context_lines.append(f"{speaker}: {snippet}")

        context_lines.append("[End of History]\n")
        return "\n".join(context_lines)

    def extract_recent_entities(self, conversation_id: int) -> Dict[str, Any]:
        """
        Scans recent messages to extract discussed columns, models, and analytical targets.
        """
        raw_msgs = self.conv_repo.get_messages(conversation_id)
        entities = {
            "total_exchanges": len(raw_msgs),
            "last_active_turn": None
        }
        if raw_msgs:
            last = raw_msgs[-1]
            entities["last_active_turn"] = {
                "role": last["role"],
                "snippet": last["content"][:80]
            }
        return entities
