"""
Base provider class for AI Chat Extractor.

Defines the abstract interface that all AI tool providers must implement.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

from .models import Conversation


class BaseProvider(ABC):
    """
    Abstract base class for AI chat providers.

    Each AI tool (Claude Code, Codex, etc.) should have a provider
    that implements this interface to extract conversations.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Internal name of the provider.

        Returns:
            A lowercase identifier like 'claude_code', 'codex', etc.
        """
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """
        Human-readable name of the provider.

        Returns:
            A display name like 'Claude Code', 'OpenAI Codex', etc.
        """
        pass

    @property
    @abstractmethod
    def default_data_paths(self) -> List[Path]:
        """
        Default paths where this AI tool stores conversation data.

        Returns:
            List of paths to check, in order of priority.
        """
        pass

    @abstractmethod
    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """
        Find all conversation session files.

        Args:
            path: Optional custom path to search. If None, uses default paths.

        Returns:
            List of paths to session files, sorted by modification time (newest first).
        """
        pass

    @abstractmethod
    def parse_conversation(self, file_path: Path, detailed: bool = False) -> Conversation:
        """
        Parse a session file into a unified Conversation object.

        Args:
            file_path: Path to the session file.
            detailed: If True, include tool use, system messages, etc.

        Returns:
            A Conversation object with all messages.
        """
        pass

    def is_available(self) -> bool:
        """
        Check if this AI tool is installed and has data available.

        Returns:
            True if at least one default data path exists.
        """
        for path in self.default_data_paths:
            if path.exists():
                return True
        return False

    def get_data_path(self) -> Optional[Path]:
        """
        Get the first available data path.

        Returns:
            The first existing data path, or None if none exist.
        """
        for path in self.default_data_paths:
            if path.exists():
                return path
        return None

    def list_sessions(self, limit: Optional[int] = None) -> List[Conversation]:
        """
        List all available sessions with basic info.

        Args:
            limit: Maximum number of sessions to return.

        Returns:
            List of Conversation objects (may have minimal message data for performance).
        """
        sessions = self.find_sessions()
        if limit:
            sessions = sessions[:limit]

        conversations = []
        for session_path in sessions:
            try:
                conv = self.parse_conversation(session_path, detailed=False)
                conversations.append(conv)
            except Exception:
                # Skip problematic files
                continue

        return conversations
