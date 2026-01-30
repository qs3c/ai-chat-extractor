"""
OpenAI Codex CLI provider for AI Chat Extractor.

Extracts conversations from Codex CLI's JSONL files stored in ~/.codex/sessions/
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Any, Dict

from ..core.base_provider import BaseProvider
from ..core.models import Conversation, Message, MessageRole


class CodexProvider(BaseProvider):
    """Provider for extracting OpenAI Codex CLI conversations."""

    @property
    def name(self) -> str:
        return "codex"

    @property
    def display_name(self) -> str:
        return "OpenAI Codex CLI"

    @property
    def default_data_paths(self) -> List[Path]:
        return [Path.home() / ".codex" / "sessions"]

    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """Find all JSONL session files."""
        search_dir = path or self.get_data_path()
        if not search_dir or not search_dir.exists():
            return []

        # Codex stores sessions in YYYY/MM/DD subdirectories
        sessions = list(search_dir.rglob("rollout-*.jsonl"))
        # Sort by modification time, newest first
        return sorted(sessions, key=lambda x: x.stat().st_mtime, reverse=True)

    def parse_conversation(self, file_path: Path, detailed: bool = False) -> Conversation:
        """Parse a Codex JSONL file into a Conversation object."""
        messages = []
        session_id = None
        first_timestamp = None
        last_timestamp = None
        cwd = None
        model = None

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    entry_type = entry.get("type")
                    timestamp = self._parse_timestamp(entry.get("timestamp"))

                    # Track timestamps
                    if timestamp:
                        if first_timestamp is None:
                            first_timestamp = timestamp
                        last_timestamp = timestamp

                    # Extract session metadata
                    if entry_type == "session_meta":
                        payload = entry.get("payload", {})
                        session_id = payload.get("id")
                        cwd = payload.get("cwd")

                    # Extract turn context for model info
                    elif entry_type == "turn_context":
                        payload = entry.get("payload", {})
                        if not cwd:
                            cwd = payload.get("cwd")
                        if not model:
                            model = payload.get("model")

                    # Extract user messages from event_msg
                    elif entry_type == "event_msg":
                        payload = entry.get("payload", {})
                        if payload.get("type") == "user_message":
                            user_text = payload.get("message", "")
                            if user_text and user_text.strip():
                                messages.append(Message(
                                    role=MessageRole.USER,
                                    content=user_text,
                                    timestamp=timestamp,
                                ))

                        # Include reasoning in detailed mode
                        elif detailed and payload.get("type") == "agent_reasoning":
                            reasoning_text = payload.get("text", "")
                            if reasoning_text:
                                messages.append(Message(
                                    role=MessageRole.REASONING,
                                    content=reasoning_text,
                                    timestamp=timestamp,
                                ))

                    # Extract response items
                    elif entry_type == "response_item":
                        parsed = self._parse_response_item(entry, detailed)
                        messages.extend(parsed)

                except json.JSONDecodeError:
                    continue
                except Exception:
                    continue

        # Use filename-based ID if session_id not found
        if not session_id:
            session_id = file_path.stem

        # Extract project name from cwd
        project_name = Path(cwd).name if cwd else None

        return Conversation(
            id=session_id,
            messages=messages,
            source=self.name,
            file_path=file_path,
            project_name=project_name,
            created_at=first_timestamp,
            updated_at=last_timestamp,
            metadata={"model": model, "cwd": cwd} if model or cwd else {},
        )

    def _parse_response_item(self, entry: Dict[str, Any], detailed: bool) -> List[Message]:
        """Parse a response_item entry."""
        messages = []
        payload = entry.get("payload", {})
        payload_type = payload.get("type")
        timestamp = self._parse_timestamp(entry.get("timestamp"))

        if payload_type == "message":
            role = payload.get("role")
            content_list = payload.get("content", [])

            # Extract text content
            text_parts = []
            for item in content_list:
                if isinstance(item, dict) and item.get("type") == "input_text":
                    text = item.get("text", "")
                    # Skip system/permission instructions
                    if text and not text.startswith("<permissions instructions>"):
                        # Skip environment context and AGENTS.md instructions
                        if not text.startswith("<environment_context>") and not text.startswith("# AGENTS.md"):
                            text_parts.append(text)

            content = "\n".join(text_parts)

            if content and content.strip():
                # Skip user messages from response_item - they are already captured from event_msg
                # to avoid duplicates
                if role == "assistant":
                    messages.append(Message(
                        role=MessageRole.ASSISTANT,
                        content=content,
                        timestamp=timestamp,
                    ))
                elif role == "developer" and detailed:
                    messages.append(Message(
                        role=MessageRole.SYSTEM,
                        content=content,
                        timestamp=timestamp,
                    ))

        elif payload_type == "function_call" and detailed:
            func_name = payload.get("name", "unknown")
            arguments = payload.get("arguments", "{}")
            try:
                args_dict = json.loads(arguments)
                args_str = json.dumps(args_dict, indent=2, ensure_ascii=False)
            except json.JSONDecodeError:
                args_str = arguments

            content = f"Function: {func_name}\nArguments: {args_str}"
            messages.append(Message(
                role=MessageRole.TOOL_USE,
                content=content,
                timestamp=timestamp,
                metadata={"function_name": func_name, "call_id": payload.get("call_id")},
            ))

        elif payload_type == "function_call_output" and detailed:
            output = payload.get("output", "")
            call_id = payload.get("call_id", "")
            messages.append(Message(
                role=MessageRole.TOOL_RESULT,
                content=output,
                timestamp=timestamp,
                metadata={"call_id": call_id},
            ))

        elif payload_type == "reasoning" and detailed:
            summary_list = payload.get("summary", [])
            summary_texts = []
            for item in summary_list:
                if isinstance(item, dict) and item.get("type") == "summary_text":
                    summary_texts.append(item.get("text", ""))

            if summary_texts:
                content = "\n".join(summary_texts)
                messages.append(Message(
                    role=MessageRole.REASONING,
                    content=content,
                    timestamp=timestamp,
                ))

        return messages

    def _parse_timestamp(self, ts_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO timestamp string."""
        if not ts_str:
            return None
        try:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except Exception:
            return None
