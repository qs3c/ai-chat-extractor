"""
Claude Code provider for AI Chat Extractor.

Extracts conversations from Claude Code's JSONL files stored in ~/.claude/projects/
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Any, Dict

from ..core.base_provider import BaseProvider
from ..core.models import Conversation, Message, MessageRole


class ClaudeCodeProvider(BaseProvider):
    """Provider for extracting Claude Code conversations."""

    @property
    def name(self) -> str:
        return "claude_code"

    @property
    def display_name(self) -> str:
        return "Claude Code"

    @property
    def default_data_paths(self) -> List[Path]:
        return [Path.home() / ".claude" / "projects"]

    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """Find all JSONL session files."""
        search_dir = path or self.get_data_path()
        if not search_dir or not search_dir.exists():
            return []

        sessions = list(search_dir.rglob("*.jsonl"))
        # Sort by modification time, newest first
        return sorted(sessions, key=lambda x: x.stat().st_mtime, reverse=True)

    def parse_conversation(self, file_path: Path, detailed: bool = False) -> Conversation:
        """Parse a Claude Code JSONL file into a Conversation object."""
        messages = []
        first_timestamp = None
        last_timestamp = None

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    parsed_messages = self._parse_entry(entry, detailed)
                    messages.extend(parsed_messages)

                    # Track timestamps
                    ts_str = entry.get("timestamp")
                    if ts_str:
                        ts = self._parse_timestamp(ts_str)
                        if ts:
                            if first_timestamp is None:
                                first_timestamp = ts
                            last_timestamp = ts

                except json.JSONDecodeError:
                    continue
                except Exception:
                    continue

        # Extract project name from path
        project_name = file_path.parent.name

        return Conversation(
            id=file_path.stem,
            messages=messages,
            source=self.name,
            file_path=file_path,
            project_name=project_name,
            created_at=first_timestamp,
            updated_at=last_timestamp,
        )

    def _parse_entry(self, entry: Dict[str, Any], detailed: bool) -> List[Message]:
        """Parse a single JSONL entry into Message objects."""
        messages = []
        entry_type = entry.get("type")
        timestamp = self._parse_timestamp(entry.get("timestamp"))

        if entry_type == "user" and "message" in entry:
            msg = entry["message"]
            if isinstance(msg, dict) and msg.get("role") == "user":
                content = self._extract_text_content(msg.get("content", ""))
                if content and content.strip():
                    messages.append(Message(
                        role=MessageRole.USER,
                        content=content,
                        timestamp=timestamp,
                    ))

        elif entry_type == "assistant" and "message" in entry:
            msg = entry["message"]
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                content = self._extract_text_content(msg.get("content", []), detailed)
                if content and content.strip():
                    messages.append(Message(
                        role=MessageRole.ASSISTANT,
                        content=content,
                        timestamp=timestamp,
                    ))

        elif detailed:
            # Include tool use and system messages in detailed mode
            if entry_type == "tool_use":
                tool_data = entry.get("tool", {})
                tool_name = tool_data.get("name", "unknown")
                tool_input = tool_data.get("input", {})
                content = f"Tool: {tool_name}\nInput: {json.dumps(tool_input, indent=2, ensure_ascii=False)}"
                messages.append(Message(
                    role=MessageRole.TOOL_USE,
                    content=content,
                    timestamp=timestamp,
                    metadata={"tool_name": tool_name},
                ))

            elif entry_type == "tool_result":
                result = entry.get("result", {})
                output = result.get("output", "") or result.get("error", "")
                messages.append(Message(
                    role=MessageRole.TOOL_RESULT,
                    content=output,
                    timestamp=timestamp,
                ))

            elif entry_type == "system" and "message" in entry:
                msg = entry.get("message", "")
                if msg:
                    messages.append(Message(
                        role=MessageRole.SYSTEM,
                        content=msg,
                        timestamp=timestamp,
                    ))

        return messages

    def _extract_text_content(self, content: Any, detailed: bool = False) -> str:
        """Extract text from various content formats."""
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            text_parts = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        text_parts.append(item.get("text", ""))
                    elif detailed and item.get("type") == "tool_use":
                        tool_name = item.get("name", "unknown")
                        tool_input = item.get("input", {})
                        text_parts.append(f"\n[Tool: {tool_name}]")
                        text_parts.append(f"Input: {json.dumps(tool_input, indent=2, ensure_ascii=False)}\n")
            return "\n".join(text_parts)
        else:
            return str(content)

    def _parse_timestamp(self, ts_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO timestamp string."""
        if not ts_str:
            return None
        try:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except Exception:
            return None
