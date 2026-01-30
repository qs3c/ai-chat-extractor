# AI Chat Extractor

[English](README.md) | 中文

一个通用的 AI CLI 工具对话提取器。

## 支持的 AI 工具

| AI 工具 | 状态 | 数据格式 | 备注 |
|---------|------|----------|------|
| Claude Code | ✅ 完全支持 | JSONL | 完整对话提取 |
| OpenAI Codex CLI | ✅ 完全支持 | JSONL | 完整对话提取 |
| Gemini CLI | ✅ 完全支持 | JSON | 完整对话，包含思考过程和 token 统计 |
| Antigravity (桌面版) | ⚠️ 部分支持 | Protocol Buffers (加密) | 仅能提取 artifacts（计划、演练报告） |

## 安装

```bash
# 从源码安装
git clone https://github.com/qs3c/ai-chat-extractor.git
cd ai-chat-extractor
pip install -e .

# 或使用 pip（发布后）
pip install ai-chat-extractor
```

## 使用方法

### 列出可用的 Provider

```bash
ai-chat-extract --list-providers
```

### 列出会话

```bash
# 列出所有 provider 的所有会话
ai-chat-extract --list

# 列出指定 provider 的会话
ai-chat-extract --list --provider codex

# 限制显示数量
ai-chat-extract --list --limit 10
```

### 导出会话

```bash
# 按编号导出指定会话
ai-chat-extract --provider claude_code --extract 1,2,3

# 导出所有会话
ai-chat-extract --all

# 导出最近的会话
ai-chat-extract --recent 5

# 指定输出目录
ai-chat-extract --all --output ~/my-chat-logs

# 导出为不同格式
ai-chat-extract --all --format json
ai-chat-extract --all --format html

# 包含详细信息（工具调用、推理过程等）
ai-chat-extract --extract 1 --provider codex --detailed
```

## 导出格式

- **Markdown**（默认）：简洁易读的文本格式
- **JSON**：结构化数据，便于程序处理
- **HTML**：美观的网页格式，带样式

## 数据位置

工具会自动从以下位置查找对话数据：

- **Claude Code**: `~/.claude/projects/`
- **Codex CLI**: `~/.codex/sessions/`
- **Gemini CLI**: `~/.gemini/tmp/<project-hash>/chats/`
- **Antigravity**: `~/.gemini/antigravity/`（仅 artifacts，对话已加密）

### Antigravity 限制

Antigravity 使用加密的 Protocol Buffers 格式存储对话（熵值约 8.0 bits/byte）。
仅能提取以下数据：
- 实现计划 (`brain/<session>/implementation_plan.md`)
- 演练/验证报告 (`brain/<session>/walkthrough.md`)
- 会话元数据

## 开发

```bash
# 克隆并以开发模式安装
git clone https://github.com/qs3c/ai-chat-extractor.git
cd ai-chat-extractor
pip install -e .

# 运行测试
pytest
```

## 添加新的 Provider

要添加对新 AI 工具的支持，创建一个继承自 `BaseProvider` 的类：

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
        # 实现
        pass

    def parse_conversation(self, file_path, detailed=False) -> Conversation:
        # 实现
        pass
```

## 许可证

MIT License
