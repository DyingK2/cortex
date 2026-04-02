# Cortex

> 建立 LLM 的底层心智模型，理解能力边界，设计自己的 AI 使用方案。

## 这是什么

Cortex 是一个 LLM playground。目标不是跟教程复现 demo，而是理解 LLM 从 token 到 agent 的完整能力栈，建立自己的判断力：什么任务适合用 AI，该用哪种模式，怎么定制自己的工作流。

## 学习路径

| Phase | 主题 | 一句话 |
|-------|------|--------|
| 1 | LLM Basics | 它是什么 |
| 2 | API & Authentication | 怎么接入它 |
| 3 | Prompt Engineering | 怎么有效地指令它 |
| 4 | Tool Use | 它怎么调工具 |
| 5 | Agent Loop | 它怎么自主循环 |
| 6 | Extended Thinking | 它怎么推理 |
| 7 | MCP | 工具怎么标准化 |
| 8 | Harness & Skills | 怎么定制 AI 工具 |
| 9 | Agent SDK | 怎么构建自定义 agent |
| 10 | Interpretability | 它内部在想什么 |

- **Phase 1-3**：地基 — 理解和接入 LLM
- **Phase 4-6**：核心能力 — 工具调用、自主执行、推理
- **Phase 7-9**：工程实践 — 协议、定制、框架
- **Phase 10**：前沿探索 — 理解模型内部

### 重点说明

**Phase 2 — API & Authentication**
不只是 "拿个 key 调一下"。包括：API key 申请与管理、网页账号认证转 API 调用、不同 API 格式对比（OpenAI 兼容 vs Anthropic 原生 vs Google）、rate limit 与定价模型、模型选择策略。

**Phase 3 — Prompt Engineering**
System prompt、structured prompting、few-shot、chain-of-thought。目标是可靠地控制输出，而不是靠运气。

**Phase 8 — Harness & Skills**
以 Claude Code 为例：CLAUDE.md 项目配置、hooks（工具执行前后的自动化）、skills（可复用的 prompt 模板）、settings、memory 系统。核心问题：怎么让 AI 工具适应你的工作方式，而不是反过来。

## 技术栈

- **语言：** Python 做实验和脚本（raw HTTP、SDK 调用），TypeScript 做工具（MCP server、Claude Code 生态）
- **API 接入：**
  - DeepSeek — OpenAI 兼容，国内直连，低成本实验（主力）
  - Gemini — 通过 Google AI Studio（Gemini Pro 订阅）
  - Claude — 通过 Claude Code / Pro 订阅
- **Agent 框架：** Qwen-Agent（Phase 9）
- **概念参考：** Anthropic Academy / Claude API 文档

## 完成的定义

- 能向别人解释 LLM 从 token 到 agent 的完整能力栈
- 至少完成 2 个自己设计的 AI 使用场景（不是跟教程做的）
- 能判断一个任务是否适合用 AI、该用哪种模式
- 有自己定制过的 AI 工作流（harness、skills、hooks）
