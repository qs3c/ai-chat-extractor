# AI Chat Extractor

English | [中文](README_zh.md)

A universal tool for extracting conversations from AI CLI tools.

## Supported AI Tools

| AI Tool | Status | Data Format | Notes |
|---------|--------|-------------|-------|
| Claude Code | ✅ Full Support | JSONL | Complete conversation extraction |
| OpenAI Codex CLI | ✅ Full Support | JSONL | Complete conversation extraction |
| Gemini CLI | ✅ Full Support | JSON | Complete conversation with thoughts & tokens |
| Antigravity (Desktop) | ⚠️ Partial Support | Protocol Buffers (encrypted) | Only artifacts (plans, walkthroughs) can be extracted |

## Installation

```bash
# From source
git clone https://github.com/qs3c/ai-chat-extractor.git
cd ai-chat-extractor
pip install -e .

# Or using pip (when published)
pip install ai-chat-extractor
```

## Usage

### List Available Providers

```bash
ai-chat-extract --list-providers
```

### List Sessions

```bash
# List all sessions from all providers
ai-chat-extract --list

# List sessions from a specific provider
ai-chat-extract --list --provider codex

# Limit number of sessions
ai-chat-extract --list --limit 10
```

### Export Sessions

```bash
# Export specific sessions by number
ai-chat-extract --provider claude_code --extract 1,2,3

# Export all sessions
ai-chat-extract --all

# Export recent sessions
ai-chat-extract --recent 5

# Specify output directory
ai-chat-extract --all --output ~/my-chat-logs

# Export as different formats
ai-chat-extract --all --format json
ai-chat-extract --all --format html

# Include detailed information (tool use, reasoning, etc.)
ai-chat-extract --extract 1 --provider codex --detailed
```

## Export Formats

- **Markdown** (default): Clean, readable text format
- **JSON**: Structured data for programmatic processing
- **HTML**: Beautiful web-viewable format with styling

## Data Locations

The tool automatically finds conversation data from:

- **Claude Code**: `~/.claude/projects/`
- **Codex CLI**: `~/.codex/sessions/`
- **Gemini CLI**: `~/.gemini/tmp/<project-hash>/chats/`
- **Antigravity**: `~/.gemini/antigravity/` (artifacts only, conversations are encrypted)

### Antigravity Limitations

Antigravity stores conversations in encrypted Protocol Buffers format (entropy ~8.0 bits/byte).
Only the following data can be extracted:
- Implementation plans (`brain/<session>/implementation_plan.md`)
- Walkthroughs/verification reports (`brain/<session>/walkthrough.md`)
- Session metadata

## Development

```bash
# Clone and install in development mode
git clone https://github.com/qs3c/ai-chat-extractor.git
cd ai-chat-extractor
pip install -e .

# Run tests
pytest
```

## Adding New Providers

To add support for a new AI tool, create a new provider class that inherits from `BaseProvider`:

```python
from ai_chat_extractor.core import BaseProvider, Conversation, Message, MessageRole

class MyNewProvider(BaseProvider):
    @property
    def name(self) -> str:
        return "my_new_tool"

    @property
    def display_name(self) -> str:
        return "My New AI Tool"

    @property
    def default_data_paths(self) -> List[Path]:
        return [Path.home() / ".my_new_tool" / "data"]

    def find_sessions(self, path=None) -> List[Path]:
        # Implementation
        pass

    def parse_conversation(self, file_path, detailed=False) -> Conversation:
        # Implementation
        pass
```

## License

MIT License
