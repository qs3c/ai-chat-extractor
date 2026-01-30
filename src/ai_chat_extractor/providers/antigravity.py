"""
Antigravity (Gemini CLI) provider for AI Chat Extractor.

Note: Antigravity stores conversations in encrypted Protocol Buffers format.
This provider can only extract:
- Session metadata (from annotations/*.pbtxt)
- Artifacts (implementation plans, walkthroughs from brain/*/*)

Full conversation content is encrypted and cannot be extracted.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from ..core.base_provider import BaseProvider
from ..core.models import Conversation, Message, MessageRole


class AntigravityProvider(BaseProvider):
    """
    Provider for extracting Antigravity (Gemini CLI) data.

    Limitations:
    - Conversation content is encrypted and cannot be extracted
    - Only metadata and artifacts (plans, walkthroughs) are available
    """

    @property
    def name(self) -> str:
        return "antigravity"

    @property
    def display_name(self) -> str:
        return "Antigravity (Gemini CLI)"

    @property
    def default_data_paths(self) -> List[Path]:
        return [Path.home() / ".gemini" / "antigravity"]

    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """Find all conversation files (encrypted .pb files)."""
        search_dir = path or self.get_data_path()
        if not search_dir or not search_dir.exists():
            return []

        conversations_dir = search_dir / "conversations"
        if not conversations_dir.exists():
            return []

        sessions = list(conversations_dir.glob("*.pb"))
        # Sort by modification time, newest first
        return sorted(sessions, key=lambda x: x.stat().st_mtime, reverse=True)

    def parse_conversation(self, file_path: Path, detailed: bool = False) -> Conversation:
        """
        Parse an Antigravity session.

        Note: The actual conversation content is encrypted.
        This method extracts available metadata and artifacts.
        """
        session_id = file_path.stem
        base_dir = self.get_data_path()

        messages = []
        metadata = {
            "encrypted": True,
            "note": "Conversation content is encrypted. Only artifacts are available."
        }

        # Try to get annotation data
        annotation_file = base_dir / "annotations" / f"{session_id}.pbtxt"
        last_view_time = None
        if annotation_file.exists():
            try:
                content = annotation_file.read_text(encoding="utf-8")
                # Parse simple pbtxt format
                match = re.search(r'seconds:(\d+)', content)
                if match:
                    last_view_time = datetime.fromtimestamp(int(match.group(1)))
            except Exception:
                pass

        # Try to get artifacts from brain directory
        brain_dir = base_dir / "brain" / session_id
        if brain_dir.exists():
            artifacts = self._extract_artifacts(brain_dir, detailed)
            messages.extend(artifacts)

        # Get file timestamps
        file_stat = file_path.stat()
        created_at = datetime.fromtimestamp(file_stat.st_ctime)
        updated_at = datetime.fromtimestamp(file_stat.st_mtime)

        # Add a note about encryption
        if not messages:
            messages.append(Message(
                role=MessageRole.SYSTEM,
                content="[Conversation content is encrypted and cannot be extracted]\n\n"
                        "Antigravity stores conversations in encrypted Protocol Buffers format.\n"
                        "Only artifacts (implementation plans, walkthroughs) are available if present.",
                timestamp=updated_at,
            ))

        return Conversation(
            id=session_id,
            messages=messages,
            source=self.name,
            file_path=file_path,
            project_name=self._get_project_name(brain_dir) if brain_dir.exists() else None,
            created_at=created_at,
            updated_at=updated_at,
            metadata=metadata,
        )

    def _extract_artifacts(self, brain_dir: Path, detailed: bool) -> List[Message]:
        """Extract artifacts from the brain directory."""
        messages = []

        # Look for metadata.json files to understand artifacts
        for metadata_file in brain_dir.glob("*.metadata.json"):
            try:
                with open(metadata_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)

                artifact_type = meta.get("artifactType", "UNKNOWN")
                summary = meta.get("summary", "")
                updated_at_str = meta.get("updatedAt", "")

                # Parse timestamp
                timestamp = None
                if updated_at_str:
                    try:
                        # Handle ISO format with nanoseconds
                        updated_at_str = re.sub(r'\.\d+Z$', 'Z', updated_at_str)
                        timestamp = datetime.fromisoformat(updated_at_str.replace("Z", "+00:00"))
                    except Exception:
                        pass

                # Get the corresponding content file
                content_file = metadata_file.parent / metadata_file.name.replace(".metadata.json", "")
                content = ""
                if content_file.exists():
                    try:
                        content = content_file.read_text(encoding="utf-8")
                    except Exception:
                        pass

                # Create message based on artifact type
                artifact_type_display = artifact_type.replace("ARTIFACT_TYPE_", "").replace("_", " ").title()

                if content or summary:
                    msg_content = f"## {artifact_type_display}\n\n"
                    if summary:
                        msg_content += f"**Summary:** {summary}\n\n"
                    if content and detailed:
                        msg_content += f"### Content\n\n{content}"
                    elif content:
                        # Show truncated content in non-detailed mode
                        preview = content[:500] + "..." if len(content) > 500 else content
                        msg_content += f"### Content Preview\n\n{preview}"

                    messages.append(Message(
                        role=MessageRole.ASSISTANT,
                        content=msg_content,
                        timestamp=timestamp,
                        metadata={"artifact_type": artifact_type},
                    ))

            except Exception:
                continue

        return messages

    def _get_project_name(self, brain_dir: Path) -> Optional[str]:
        """Try to extract project name from artifacts."""
        for metadata_file in brain_dir.glob("*.metadata.json"):
            try:
                with open(metadata_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                summary = meta.get("summary", "")
                if summary:
                    # Use first few words of summary as project hint
                    words = summary.split()[:5]
                    return " ".join(words) + "..."
            except Exception:
                continue
        return None

    def list_sessions_with_artifacts(self) -> List[Dict[str, Any]]:
        """
        List sessions that have extractable artifacts.

        Returns a list of dicts with session info and artifact availability.
        """
        sessions = []
        base_dir = self.get_data_path()

        for pb_file in self.find_sessions():
            session_id = pb_file.stem
            brain_dir = base_dir / "brain" / session_id

            has_artifacts = brain_dir.exists() and any(brain_dir.glob("*.metadata.json"))

            sessions.append({
                "id": session_id,
                "file_path": pb_file,
                "has_artifacts": has_artifacts,
                "size": pb_file.stat().st_size,
                "modified": datetime.fromtimestamp(pb_file.stat().st_mtime),
            })

        return sessions
