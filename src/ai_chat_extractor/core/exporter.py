"""
Exporters for AI Chat Extractor.

Provides functionality to export conversations to various formats:
- Markdown
- JSON
- HTML
"""

import json
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Conversation, MessageRole


class Exporter(ABC):
    """Abstract base class for conversation exporters."""

    @property
    @abstractmethod
    def extension(self) -> str:
        """File extension for this export format."""
        pass

    @abstractmethod
    def export(self, conversation: Conversation) -> str:
        """
        Export a conversation to string format.

        Args:
            conversation: The conversation to export.

        Returns:
            The exported content as a string.
        """
        pass

    def save(
        self,
        conversation: Conversation,
        output_dir: Path,
        filename: Optional[str] = None,
    ) -> Path:
        """
        Save a conversation to a file.

        Args:
            conversation: The conversation to save.
            output_dir: Directory to save the file in.
            filename: Optional custom filename (without extension).

        Returns:
            Path to the saved file.
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        if not filename:
            date_str = conversation.created_at.strftime("%Y-%m-%d") if conversation.created_at else datetime.now().strftime("%Y-%m-%d")
            filename = f"{conversation.source}-{date_str}-{conversation.id[:8]}"

        output_path = output_dir / f"{filename}.{self.extension}"
        content = self.export(conversation)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return output_path


class MarkdownExporter(Exporter):
    """Export conversations to Markdown format."""

    @property
    def extension(self) -> str:
        return "md"

    def export(self, conversation: Conversation) -> str:
        lines = []

        # Header
        lines.append(f"# {conversation.source.replace('_', ' ').title()} Conversation Log")
        lines.append("")
        lines.append(f"**Session ID:** {conversation.id}")
        if conversation.project_name:
            lines.append(f"**Project:** {conversation.project_name}")
        if conversation.created_at:
            lines.append(f"**Date:** {conversation.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Messages:** {conversation.message_count}")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Messages
        role_icons = {
            MessageRole.USER: "## User",
            MessageRole.ASSISTANT: "## Assistant",
            MessageRole.SYSTEM: "### System",
            MessageRole.TOOL_USE: "### Tool Use",
            MessageRole.TOOL_RESULT: "### Tool Result",
            MessageRole.REASONING: "### Reasoning",
        }

        for msg in conversation.messages:
            header = role_icons.get(msg.role, f"## {msg.role.value.title()}")
            lines.append(header)
            lines.append("")
            lines.append(msg.content)
            lines.append("")
            lines.append("---")
            lines.append("")

        return "\n".join(lines)


class JsonExporter(Exporter):
    """Export conversations to JSON format."""

    @property
    def extension(self) -> str:
        return "json"

    def export(self, conversation: Conversation) -> str:
        return json.dumps(conversation.to_dict(), indent=2, ensure_ascii=False)


class HtmlExporter(Exporter):
    """Export conversations to HTML format with styling."""

    @property
    def extension(self) -> str:
        return "html"

    def export(self, conversation: Conversation) -> str:
        date_str = conversation.created_at.strftime("%Y-%m-%d %H:%M:%S") if conversation.created_at else "Unknown"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{conversation.source} Conversation - {conversation.id[:8]}</title>
    <style>
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        .header {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            margin: 0 0 10px 0;
            font-size: 1.5em;
        }}
        .metadata {{
            color: #666;
            font-size: 0.9em;
        }}
        .metadata p {{
            margin: 5px 0;
        }}
        .message {{
            background: white;
            padding: 15px 20px;
            margin-bottom: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .message.user {{
            border-left: 4px solid #3498db;
        }}
        .message.assistant {{
            border-left: 4px solid #2ecc71;
        }}
        .message.system {{
            border-left: 4px solid #95a5a6;
            background: #f8f9fa;
        }}
        .message.tool_use {{
            border-left: 4px solid #f39c12;
            background: #fffbf0;
        }}
        .message.tool_result {{
            border-left: 4px solid #e74c3c;
            background: #fff5f5;
        }}
        .message.reasoning {{
            border-left: 4px solid #9b59b6;
            background: #f9f5ff;
        }}
        .role {{
            font-weight: bold;
            margin-bottom: 10px;
            color: #555;
        }}
        .content {{
            white-space: pre-wrap;
            word-wrap: break-word;
        }}
        pre {{
            background: #f4f4f4;
            padding: 10px;
            border-radius: 4px;
            overflow-x: auto;
        }}
        code {{
            background: #f4f4f4;
            padding: 2px 4px;
            border-radius: 3px;
            font-family: 'Courier New', Consolas, monospace;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{conversation.source.replace('_', ' ').title()} Conversation</h1>
        <div class="metadata">
            <p><strong>Session ID:</strong> {conversation.id}</p>
            {"<p><strong>Project:</strong> " + conversation.project_name + "</p>" if conversation.project_name else ""}
            <p><strong>Date:</strong> {date_str}</p>
            <p><strong>Messages:</strong> {conversation.message_count}</p>
        </div>
    </div>
"""

        role_labels = {
            MessageRole.USER: "User",
            MessageRole.ASSISTANT: "Assistant",
            MessageRole.SYSTEM: "System",
            MessageRole.TOOL_USE: "Tool Use",
            MessageRole.TOOL_RESULT: "Tool Result",
            MessageRole.REASONING: "Reasoning",
        }

        for msg in conversation.messages:
            role_class = msg.role.value
            role_label = role_labels.get(msg.role, msg.role.value.title())
            # Escape HTML in content
            content = msg.content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

            html += f"""    <div class="message {role_class}">
        <div class="role">{role_label}</div>
        <div class="content">{content}</div>
    </div>
"""

        html += """</body>
</html>"""

        return html


def get_exporter(format: str) -> Exporter:
    """
    Get an exporter instance for the specified format.

    Args:
        format: Export format ('markdown', 'json', 'html')

    Returns:
        An Exporter instance.

    Raises:
        ValueError: If the format is not supported.
    """
    exporters = {
        "markdown": MarkdownExporter,
        "md": MarkdownExporter,
        "json": JsonExporter,
        "html": HtmlExporter,
    }

    if format.lower() not in exporters:
        raise ValueError(f"Unsupported export format: {format}. Supported: {list(exporters.keys())}")

    return exporters[format.lower()]()
