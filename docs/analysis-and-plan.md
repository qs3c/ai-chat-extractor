# AI Chat Extractor - 分析与设计文档

## 1. 项目背景

本项目旨在创建一个通用的 AI 聊天记录提取工具，支持从多种 AI CLI 工具中提取对话记录并导出为可读格式。

参考项目：[claude-conversation-extractor](https://github.com/ZeroSumQuant/claude-conversation-extractor)

## 2. Claude Conversation Extractor 实现原理分析

### 2.1 数据存储位置

Claude Code 将对话存储在用户主目录下：

- **macOS/Linux**: `~/.claude/projects/<project-hash>/chat_<session-id>.jsonl`
- **Windows**: `%USERPROFILE%\.claude\projects\<project-hash>\chat_<session-id>.jsonl`

### 2.2 JSONL 数据结构

每个 `.jsonl` 文件包含一个完整的对话会话，每行是一个 JSON 对象：

```json
// 用户消息
{
  "type": "user",
  "message": {
    "role": "user",
    "content": [{"type": "text", "text": "用户输入的内容"}]
  },
  "timestamp": "2025-01-30T12:00:00.000Z"
}

// 助手消息
{
  "type": "assistant",
  "message": {
    "role": "assistant",
    "content": [{"type": "text", "text": "Claude 的回复"}]
  },
  "timestamp": "2025-01-30T12:00:05.000Z"
}

// 工具调用
{
  "type": "tool_use",
  "tool": {
    "name": "Bash",
    "input": {"command": "ls -la"}
  },
  "timestamp": "2025-01-30T12:00:10.000Z"
}

// 工具结果
{
  "type": "tool_result",
  "result": {
    "output": "命令执行结果..."
  },
  "timestamp": "2025-01-30T12:00:11.000Z"
}
```

### 2.3 核心实现逻辑

1. **发现会话文件**
   - 递归扫描 `~/.claude/projects/` 目录
   - 查找所有 `.jsonl` 文件
   - 按修改时间排序（最新优先）

2. **解析对话内容**
   - 逐行读取 JSON 对象
   - 根据 `type` 字段分类处理：`user`、`assistant`、`tool_use`、`tool_result`、`system`
   - 从 `message.content` 中提取文本内容

3. **内容提取**
   - 处理字符串格式：直接返回
   - 处理数组格式：遍历提取 `type: "text"` 的项目

4. **导出格式**
   - Markdown：带有角色标识的格式化文档
   - JSON：结构化数据，便于程序处理
   - HTML：带样式的网页格式

### 2.4 关键代码片段

```python
def extract_conversation(self, jsonl_path: Path) -> List[Dict]:
    conversation = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line.strip())

            if entry.get("type") == "user" and "message" in entry:
                msg = entry["message"]
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    text = self._extract_text_content(content)
                    conversation.append({
                        "role": "user",
                        "content": text,
                        "timestamp": entry.get("timestamp", "")
                    })

            elif entry.get("type") == "assistant" and "message" in entry:
                # 类似处理...

    return conversation
```

## 3. 通用 AI 聊天提取器设计方案

### 3.1 设计目标

- 支持多种 AI CLI 工具：Claude Code、Codex、Gemini CLI、Antigravity 等
- 插件化架构，易于扩展新的 AI 工具支持
- 统一的导出格式和搜索功能
- 跨平台支持（Windows、macOS、Linux）

### 3.2 项目结构

```
ai-chat-extractor/
├── src/
│   └── ai_chat_extractor/
│       ├── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py         # 数据模型定义
│       │   ├── extractor.py      # 提取器基类
│       │   ├── exporter.py       # 导出器（MD/JSON/HTML）
│       │   └── searcher.py       # 搜索引擎
│       ├── providers/            # 各 AI 工具的适配器
│       │   ├── __init__.py
│       │   ├── base.py           # Provider 抽象基类
│       │   ├── claude_code.py    # Claude Code 适配器
│       │   ├── codex.py          # OpenAI Codex 适配器
│       │   ├── gemini_cli.py     # Gemini CLI 适配器
│       │   └── antigravity.py    # Antigravity 适配器
│       ├── cli.py                # 命令行入口
│       └── ui.py                 # 交互式界面
├── tests/
├── docs/
├── pyproject.toml
└── README.md
```

### 3.3 核心数据模型

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime
from enum import Enum

class MessageRole(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"

@dataclass
class Message:
    """统一的消息模型"""
    role: MessageRole
    content: str
    timestamp: Optional[datetime] = None
    metadata: Dict = field(default_factory=dict)

@dataclass
class Conversation:
    """统一的对话模型"""
    id: str
    messages: List[Message]
    source: str              # provider 名称
    file_path: Path
    project_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Dict = field(default_factory=dict)
```

### 3.4 Provider 抽象基类

```python
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

class BaseProvider(ABC):
    """AI 聊天记录提供者的抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """提供者名称，如 'claude_code', 'codex'"""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """显示名称，如 'Claude Code', 'OpenAI Codex'"""
        pass

    @property
    @abstractmethod
    def default_data_paths(self) -> List[Path]:
        """默认数据存储路径列表（按优先级排序）"""
        pass

    @abstractmethod
    def find_sessions(self, path: Optional[Path] = None) -> List[Path]:
        """查找所有会话文件"""
        pass

    @abstractmethod
    def parse_conversation(self, file_path: Path) -> Conversation:
        """解析单个会话文件为统一格式"""
        pass

    def is_available(self) -> bool:
        """检查该 AI 工具是否已安装/可用"""
        for path in self.default_data_paths:
            if path.exists():
                return True
        return False
```

### 3.5 各 AI 工具数据位置调研

| AI 工具 | 数据位置 | 格式 | 状态 |
|---------|---------|------|------|
| Claude Code | `~/.claude/projects/` | JSONL | ✅ 已确认 |
| Codex CLI | `~/.codex/` | JSONL | ✅ 已确认 |
| Gemini CLI | `~/.gemini/tmp/<project-hash>/chats/` | JSON | ✅ 已确认 |
| Antigravity | `~/.gemini/antigravity/conversations/` | Protocol Buffers (.pb) 加密 | ✅ 已确认 |

#### 3.5.1 Codex CLI 数据格式详解

**数据位置**:
- 历史记录: `~/.codex/history.jsonl` - 简单的用户输入历史
- 完整会话: `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<session-id>.jsonl`

**history.jsonl 格式**:
```json
{"session_id":"019ba087-158b-7fe0-a621-4e740da2a6ad","ts":1767924793,"text":"你是什么模型"}
```

**session JSONL 格式** (每行一个 JSON 对象):
```json
// 会话元数据
{"timestamp":"...","type":"session_meta","payload":{"id":"...","cwd":"...","model_provider":"codex","cli_version":"0.92.0",...}}

// 用户消息
{"timestamp":"...","type":"response_item","payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"用户输入"}]}}

// 事件消息（用户实际输入）
{"timestamp":"...","type":"event_msg","payload":{"type":"user_message","message":"用户输入","images":[]}}

// AI 推理过程
{"timestamp":"...","type":"event_msg","payload":{"type":"agent_reasoning","text":"推理摘要"}}
{"timestamp":"...","type":"response_item","payload":{"type":"reasoning","summary":[{"type":"summary_text","text":"..."}],"encrypted_content":"..."}}

// 工具调用
{"timestamp":"...","type":"response_item","payload":{"type":"function_call","name":"shell_command","arguments":"{...}","call_id":"..."}}

// 工具结果
{"timestamp":"...","type":"response_item","payload":{"type":"function_call_output","call_id":"...","output":"..."}}

// Token 统计
{"timestamp":"...","type":"event_msg","payload":{"type":"token_count","info":{...}}}

// 上下文信息
{"timestamp":"...","type":"turn_context","payload":{"cwd":"...","model":"gpt-5.2-codex",...}}
```

**关键字段**:
- `type`: 消息类型 (`session_meta`, `response_item`, `event_msg`, `turn_context`)
- `payload.type`: 负载类型 (`message`, `function_call`, `function_call_output`, `reasoning`, `user_message`, `agent_reasoning`, `token_count`)
- `payload.role`: 角色 (`user`, `developer`, `assistant`)

#### 3.5.2 Gemini CLI 数据格式

**数据位置**:
- 会话文件: `~/.gemini/tmp/<project-hash>/chats/session-<date>-<session-id>.json`
- 日志文件: `~/.gemini/tmp/<project-hash>/logs.json`

**JSON 格式**:
```json
{
  "sessionId": "26419bc0-7dda-4ac8-94f5-5d7a03abbdea",
  "projectHash": "d90ddddfc1f9904f953e95ed8ccbdaf670c28b522bdd80140796db8dee98c585",
  "startTime": "2026-01-30T03:00:59.038Z",
  "lastUpdated": "2026-01-30T03:11:43.106Z",
  "messages": [
    {
      "id": "5617499a-c150-4fcd-922f-682838f82bf1",
      "timestamp": "2026-01-30T03:00:59.038Z",
      "type": "user",
      "content": "你好，你是什么模型"
    },
    {
      "id": "00fd550c-655e-4404-b741-973ec9e4d4d0",
      "timestamp": "2026-01-30T03:01:02.007Z",
      "type": "gemini",
      "content": "您好！我是一个大型语言模型，由 Google 训练。",
      "thoughts": [
        {
          "subject": "Considering Identity Disclosure",
          "description": "I've processed the user's greeting...",
          "timestamp": "2026-01-30T03:01:01.955Z"
        }
      ],
      "tokens": {
        "input": 6966,
        "output": 14,
        "cached": 0,
        "thoughts": 38,
        "tool": 0,
        "total": 7018
      },
      "model": "gemini-2.5-flash"
    }
  ],
  "summary": "Identify the AI model's name."
}
```

**消息类型**:
- `user`: 用户消息
- `gemini`: AI 回复（包含 thoughts、tokens、model）
- `info`: 系统信息（如认证状态）
- `tool_use`: 工具调用
- `tool_result`: 工具结果

**特点**:
- 完整的对话内容（未加密）
- 包含 AI 思考过程 (thoughts)
- 包含 token 统计
- 包含使用的模型名称

#### 3.5.3 Antigravity (桌面应用) 数据格式

**数据位置**:
- 对话文件: `~/.gemini/antigravity/conversations/<uuid>.pb`
- 配置: `~/.gemini/GEMINI.md` (全局规则)
- 工件: `~/.gemini/antigravity/brain/<uuid>/`
- 注解: `~/.gemini/antigravity/annotations/<uuid>.pbtxt`

**格式**: Protocol Buffers 二进制格式（加密）
- 对话内容使用加密存储
- 熵值分析：7.99/8.0 bits/byte，表明数据已加密
- 无法直接解析对话内容

**可提取的数据**:

1. **工件 (Artifacts)** - 存储在 `brain/<session-id>/` 目录:
   - `implementation_plan.md` - 实现计划
   - `implementation_plan.md.metadata.json` - 计划元数据
   - `walkthrough.md` - 验证报告
   - `walkthrough.md.metadata.json` - 报告元数据

2. **元数据 JSON 格式**:
```json
{
  "artifactType": "ARTIFACT_TYPE_IMPLEMENTATION_PLAN",
  "summary": "实现会话自愈机制...",
  "updatedAt": "2026-01-29T02:03:51.993880200Z",
  "version": "1"
}
```

3. **注解文件** (`.pbtxt` 文本格式):
```
last_user_view_time:{seconds:1769685016 nanos:783000000}
```

**目录结构**:
```
~/.gemini/antigravity/
├── conversations/          # 加密的对话文件
│   └── <uuid>.pb
├── brain/                  # 工件目录
│   └── <uuid>/
│       ├── implementation_plan.md
│       ├── implementation_plan.md.metadata.json
│       ├── walkthrough.md
│       └── walkthrough.md.metadata.json
├── annotations/            # 注解文件
│   └── <uuid>.pbtxt
├── implicit/               # 隐式数据（加密）
├── knowledge/              # 知识库
└── scratch/                # 临时文件
```

## 4. 实现计划

### Phase 1: 基础架构
- [x] 创建项目结构
- [x] 实现核心数据模型
- [x] 实现 Provider 抽象基类
- [x] 实现导出器（Markdown、JSON、HTML）

### Phase 2: Claude Code 支持
- [x] 实现 Claude Code Provider
- [x] 测试对话提取功能
- [x] 实现基本 CLI

### Phase 3: Codex 支持
- [x] 调研 Codex 数据格式
- [x] 实现 Codex Provider
- [x] 测试和验证

### Phase 3.5: Gemini CLI 支持
- [x] 调研 Gemini CLI 数据格式（与 Antigravity 不同）
- [x] 实现 Gemini CLI Provider
- [x] 测试和验证（包含 thoughts 和 tokens）

### Phase 4: 其他 AI 工具支持
- [x] 调研 Antigravity/Gemini CLI 数据格式
- [x] 实现 Antigravity Provider (部分支持 - 对话内容加密，仅能提取工件)
- [ ] 其他工具...

### Phase 5: 高级功能
- [ ] 搜索功能
- [ ] 交互式 UI
- [ ] 批量导出
- [ ] 自动发现已安装的 AI 工具

## 5. 更新日志

- **2025-01-30**: 初始文档创建，完成 Claude Code 实现原理分析
- **2025-01-30**: 完成 Codex CLI 数据格式调研，发现使用 JSONL 格式存储在 `~/.codex/sessions/`
- **2025-01-30**: 完成 Antigravity/Gemini CLI 数据格式调研，发现使用 Protocol Buffers 格式存储在 `~/.gemini/antigravity/conversations/`
- **2025-01-30**: 完成基础架构实现，包括数据模型、Provider 基类、导出器
- **2025-01-30**: 完成 Claude Code Provider 和 Codex Provider 实现
- **2025-01-30**: 完成 CLI 实现，支持列出、导出会话
- **2025-01-30**: 完成 Antigravity Provider 实现（部分支持）
  - 发现对话内容使用加密存储（熵值 7.99/8.0）
  - 可提取工件：实现计划 (implementation_plan.md)、验证报告 (walkthrough.md)
  - 工件元数据存储在 `brain/<session-id>/*.metadata.json`
- **2025-01-30**: 完成 Gemini CLI Provider 实现（完整支持）
  - 发现 Gemini CLI 和 Antigravity 是不同的工具
  - Gemini CLI 使用 JSON 格式存储在 `~/.gemini/tmp/<project-hash>/chats/`
  - 支持提取完整对话、思考过程 (thoughts)、token 统计
