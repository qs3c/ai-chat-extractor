"""
Data models for AI Chat Extractor.

Defines unified data structures for representing conversations
from various AI CLI tools.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any


class MessageRole(Enum):
    """Role of a message in a conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    REASONING = "reasoning"


@dataclass
class Message:
    """
    Unified message model representing a single message in a conversation.

    Attributes:
        role: The role of the message sender (user, assistant, etc.)
        content: The text content of the message
        timestamp: When the message was created
        metadata: Additional provider-specific data
    """
    role: MessageRole
    content: str
    timestamp: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        return cls(
            role=MessageRole(data["role"]),
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else None,
            metadata=data.get("metadata", {}),
        )


@dataclass
class Conversation:
    """
    Unified conversation model representing a complete chat session.

    Attributes:
        id: Unique identifier for the conversation
        messages: List of messages in the conversation
        source: Name of the AI tool (e.g., "claude_code", "codex")
        file_path: Path to the source file
        project_name: Name of the project (if applicable)
        created_at: When the conversation started
        updated_at: When the conversation was last modified
        metadata: Additional provider-specific data
    """
    id: str
    messages: List[Message]
    source: str
    file_path: Path
    project_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def message_count(self) -> int:
        """Return the number of messages in the conversation."""
        return len(self.messages)

    @property
    def user_message_count(self) -> int:
        """Return the number of user messages."""
        return sum(1 for m in self.messages if m.role == MessageRole.USER)

    @property
    def assistant_message_count(self) -> int:
        """Return the number of assistant messages."""
        return sum(1 for m in self.messages if m.role == MessageRole.ASSISTANT)

    @property
    def first_user_message(self) -> Optional[str]:
        """Return the first user message content (for preview)."""
        for msg in self.messages:
            if msg.role == MessageRole.USER and msg.content.strip():
                return msg.content[:100]
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert conversation to dictionary."""
        return {
            "id": self.id,
            "source": self.source,
            "file_path": str(self.file_path),
            "project_name": self.project_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": self.message_count,
            "messages": [m.to_dict() for m in self.messages],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Conversation":
        """Create conversation from dictionary."""
        return cls(
            id=data["id"],
            messages=[Message.from_dict(m) for m in data["messages"]],
            source=data["source"],
            file_path=Path(data["file_path"]),
            project_name=data.get("project_name"),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else None,
            updated_at=datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else None,
            metadata=data.get("metadata", {}),
        )
