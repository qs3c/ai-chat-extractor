"""
Gemini CLI provider for AI Chat Extractor.

Extracts conversations from Gemini CLI's JSON files stored in ~/.gemini/tmp/<project-hash>/chats/
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Any, Dict

from ..core.base_provider import BaseProvider
from ..core.models import Conversation, Message, MessageRole


class GeminiCliProvider(BaseProvider):
    """Provider for extracting Gemini CLI conversations."""

    @property
    def name(self) -> str:
        return "gemini_cli"

    @property
    def display_name(self) -> str:
        return "Gemini CLI"

    @property
    def default_data_paths(self) -> List[Path]:
        return [Path.home() / ".gemini" / "tmp"]

    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """Find all JSON session files."""
        search_dir = path or self.get_data_path()
        if not search_dir or not search_dir.exists():
            return []

        # Gemini CLI stores sessions in <project-hash>/chats/session-*.json
        sessions = list(search_dir.rglob("chats/session-*.json"))
        # Sort by modification time, newest first
        return sorted(sessions, key=lambda x: x.stat().st_mtime, reverse=True)

    def parse_conversation(self, file_path: Path, detailed: bool = False) -> Conversation:
        """Parse a Gemini CLI JSON file into a Conversation object."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        messages = []
        session_id = data.get("sessionId", file_path.stem)
        project_hash = data.get("projectHash", "")

        for msg in data.get("messages", []):
            parsed = self._parse_message(msg, detailed)
            if parsed:
                messages.append(parsed)

        # Parse timestamps
        start_time = self._parse_timestamp(data.get("startTime"))
        last_updated = self._parse_timestamp(data.get("lastUpdated"))

        # Get summary as project name
        summary = data.get("summary", "")

        return Conversation(
            id=session_id,
            messages=messages,
            source=self.name,
            file_path=file_path,
            project_name=summary or None,
            created_at=start_time,
            updated_at=last_updated,
            metadata={
                "project_hash": project_hash,
                "summary": summary,
            },
        )

    def _parse_message(self, msg: Dict[str, Any], detailed: bool) -> Optional[Message]:
        """Parse a single message."""
        msg_type = msg.get("type")
        content = msg.get("content", "")
        timestamp = self._parse_timestamp(msg.get("timestamp"))

        if msg_type == "user":
            return Message(
                role=MessageRole.USER,
                content=content,
                timestamp=timestamp,
            )

        elif msg_type == "gemini":
            # Build content with optional thoughts
            full_content = content

            if detailed:
                # Add thoughts
                thoughts = msg.get("thoughts", [])
                if thoughts:
                    full_content += "\n\n### Thoughts\n"
                    for thought in thoughts:
                        subject = thought.get("subject", "")
                        description = thought.get("description", "")
                        full_content += f"\n**{subject}**\n{description}\n"

                # Add token info
                tokens = msg.get("tokens", {})
                if tokens:
                    full_content += f"\n\n### Tokens\n"
                    full_content += f"- Input: {tokens.get('input', 0)}\n"
                    full_content += f"- Output: {tokens.get('output', 0)}\n"
                    full_content += f"- Cached: {tokens.get('cached', 0)}\n"
                    full_content += f"- Thoughts: {tokens.get('thoughts', 0)}\n"
                    full_content += f"- Total: {tokens.get('total', 0)}\n"

            model = msg.get("model", "")
            metadata = {"model": model} if model else {}

            return Message(
                role=MessageRole.ASSISTANT,
                content=full_content,
                timestamp=timestamp,
                metadata=metadata,
            )

        elif msg_type == "info" and detailed:
            # Include info messages only in detailed mode
            if content.strip():
                return Message(
                    role=MessageRole.SYSTEM,
                    content=content,
                    timestamp=timestamp,
                )

        elif msg_type == "tool_use" and detailed:
            tool_name = msg.get("toolName", "unknown")
            tool_input = msg.get("input", {})
            content = f"Tool: {tool_name}\nInput: {json.dumps(tool_input, indent=2, ensure_ascii=False)}"
            return Message(
                role=MessageRole.TOOL_USE,
                content=content,
                timestamp=timestamp,
                metadata={"tool_name": tool_name},
            )

        elif msg_type == "tool_result" and detailed:
            result = msg.get("result", "")
            return Message(
                role=MessageRole.TOOL_RESULT,
                content=result,
                timestamp=timestamp,
            )

        return None

    def _parse_timestamp(self, ts_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO timestamp string."""
        if not ts_str:
            return None
        try:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except Exception:
            return None
