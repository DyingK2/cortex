# Phase 7 — MCP (Model Context Protocol)

> 工具怎么标准化

## 核心问题

学完这个 phase，你应该能回答：

1. **MCP 解决什么问题？** 没有 MCP 之前，每个 AI 应用怎么接工具？N 个模型 × M 个工具 = N×M 个适配器，MCP 怎么把这个变成 N+M？
2. **MCP 的架构是什么？** Host、Client、Server 三个角色分别是谁？数据怎么流动？
3. **MCP 有哪些原语（primitives）？** Tools、Resources、Prompts 各自适合什么场景？跟 Phase 4 的 tool use 有什么关系？
4. **Transport 层怎么工作？** stdio vs Streamable HTTP，什么时候用哪个？
5. **怎么写一个 MCP Server？** 从零实现一个能被 Claude Code / Claude Desktop 调用的 server。

## 为什么需要 MCP

在 Phase 4（Tool Use）里，你已经知道 LLM 怎么调用工具：模型输出结构化的 tool call，应用层执行，把结果送回模型。但那里的工具定义是硬编码在应用里的。

问题来了：

- 你写了一个「查 Obsidian 笔记」的工具给 Claude Code 用，想给 Cursor 也用 → 重写适配层
- 你的工具需要读本地文件、查数据库、调 API → 每个 AI 应用都要自己实现这些能力
- 社区有人写了很好的工具 → 没有标准接口，集成成本高

**MCP 的思路**：定义一个标准协议，让工具侧（Server）和 AI 应用侧（Client）各自独立开发，通过协议对接。就像 USB 让外设不用关心主机是什么牌子。

## 关键概念

### 架构：Host / Client / Server

```
┌─────────────────────────────────────────┐
│  Host（AI 应用）                         │
│  例：Claude Desktop, Claude Code, IDE    │
│                                         │
│  ┌──────────┐  ┌──────────┐             │
│  │ Client A │  │ Client B │  ...        │
│  └────┬─────┘  └────┬─────┘             │
└───────┼──────────────┼──────────────────┘
        │              │        ← MCP 协议（JSON-RPC 2.0）
   ┌────┴─────┐  ┌─────┴────┐
   │ Server A │  │ Server B │
   │(文件系统) │  │(数据库)   │
   └──────────┘  └──────────┘
```

- **Host**：用户面对的 AI 应用。管理多个 Client 实例。
- **Client**：Host 内部，每个 Client 维护和一个 Server 的 1:1 连接。处理协议协商、能力发现。
- **Server**：暴露工具/资源/prompt 的进程。可以是本地进程（stdio），也可以是远程服务（HTTP）。

关键点：Server 不知道自己被谁用。Client 不知道 Server 内部怎么实现。**协议是边界。**

### 三大原语

| 原语 | 控制方 | 用途 | 类比 |
|------|--------|------|------|
| **Tools** | 模型调用（Model-controlled） | 模型决定什么时候调用，类似 function calling | Phase 4 的 tool use |
| **Resources** | 应用控制（Application-controlled） | 向模型暴露数据/内容（文件、数据库记录等） | GET 请求、只读数据源 |
| **Prompts** | 用户控制（User-controlled） | 预定义的 prompt 模板，用户主动触发 | slash commands |

- **Tools** 是最核心的。模型看到 tool 的 name + description + input schema，自主决定是否调用。这就是 Phase 4 学的 tool use，只不过工具现在是通过 MCP 协议动态发现的，而不是硬编码在 system prompt 里。
- **Resources** 是补充上下文。比如 MCP server 暴露一个 `obsidian://note/{title}` 资源，应用可以读取笔记内容注入对话。
- **Prompts** 是可复用的 prompt 模板。比如 `review-code` prompt，用户选择后展开为完整的 system + user prompt。

### Transport：进程间怎么通信

MCP 用 JSON-RPC 2.0 作为消息格式，transport 层负责消息的传输：

| Transport | 机制 | 适用场景 |
|-----------|------|----------|
| **stdio** | Server 作为子进程，通过 stdin/stdout 通信 | 本地工具、CLI 集成（Claude Code 主要用这个） |
| **Streamable HTTP** | Server 作为 HTTP 服务，Client 通过 HTTP POST 发请求 | 远程服务、多用户共享 |

stdio 最简单：Host 启动 Server 进程，往 stdin 写 JSON-RPC 消息，从 stdout 读响应。

### 协议生命周期

```
Client                    Server
  │                         │
  │── initialize ──────────>│    能力协商
  │<── initialize result ───│
  │── initialized ─────────>│    确认就绪
  │                         │
  │── tools/list ──────────>│    发现工具
  │<── tool list ───────────│
  │                         │
  │── tools/call ──────────>│    调用工具
  │<── tool result ─────────│
  │                         │
  │   ... (会话持续) ...     │
  │                         │
  │── shutdown ────────────>│    关闭
  │                         │
```

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| MCP 协议抓包 | `experiments/01_inspect_protocol.md` | 观察真实的 MCP JSON-RPC 消息交互 |
| 最小 MCP Server | `experiments/02_minimal_server.py` | 用 Python SDK 写一个最小的 MCP server，暴露一个 tool |
| 在 Claude Code 中使用 | `experiments/03_connect_to_claude_code.md` | 把自己的 server 接入 Claude Code，实际调用 |
| Resource 暴露 | `experiments/04_resource_server.py` | 实现一个暴露 Resources 的 server，理解 Tools vs Resources |
| 真实场景：Obsidian MCP | `experiments/05_obsidian_mcp.md` | 分析 obsidian-mcp-server 的实现，理解生产级 MCP server |

### 运行前准备

```bash
# MCP Python SDK
pip install mcp

# 如果要做 TypeScript 版
npm install @modelcontextprotocol/sdk
```

## 推荐资源

- [MCP 官方文档](https://modelcontextprotocol.io/) — 协议规范、架构、quickstart
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) — Python server/client 实现
- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk) — TypeScript 实现
- [Anthropic MCP 介绍文章](https://www.anthropic.com/news/model-context-protocol) — 设计动机和愿景
- [Claude Code MCP 配置文档](https://docs.anthropic.com/en/docs/claude-code) — 如何在 Claude Code 中配置 MCP server

## 和其他 Phase 的关系

- **Phase 4（Tool Use）** → MCP 的 Tools 原语就是 tool use 的标准化封装。Phase 4 是理解机制，Phase 7 是理解协议。
- **Phase 5（Agent Loop）** → Agent 在循环中调用工具，MCP 让可调用的工具集可以动态扩展。
- **Phase 8（Harness & Skills）** → Claude Code 的 MCP 配置是 harness 定制的一部分。

## 学完之后

你应该能：
- 解释 MCP 的设计动机和架构（Host/Client/Server 三角）
- 区分 Tools、Resources、Prompts 三种原语的适用场景
- 从零写一个 MCP Server 并接入 Claude Code
- 读懂社区 MCP Server 的源码，判断其实现质量
- 判断一个需求是否适合做成 MCP Server，还是直接 tool use 就够了
