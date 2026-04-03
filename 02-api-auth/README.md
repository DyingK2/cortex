# Phase 2 — API & Authentication

> 怎么接入它

## 核心问题

学完这个 phase，你应该能回答：

1. **API 认证是怎么工作的？** Bearer token 是什么？API key 放在哪个 header 里？为什么不能把 key 放在 URL 里？
2. **不同厂商的 API 格式有什么区别？** OpenAI 兼容格式 vs Anthropic 原生格式 vs Google AI 格式，请求结构差在哪？
3. **怎么选模型？** 同一个厂商有多个模型，命名规则是什么？怎么权衡能力、速度、价格？
4. **Streaming 是怎么实现的？** Server-Sent Events 是什么？为什么聊天界面要用 streaming？
5. **API 出错了怎么办？** 401、429、500 分别意味什么？Rate limit 怎么处理？

## 关键概念

### API Key 与认证

API key 是你访问 LLM 服务的凭证。核心要点：

- **Bearer Token**：绝大多数 LLM API 使用 `Authorization: Bearer <key>` header 传递认证。"Bearer" 意思是「持有这个 token 的人就有权限」。
- **API Key vs Session Auth**：API key 是长期有效的凭证，用于程序调用。Session auth（cookie）是浏览器会话用的，短期有效。
- **安全原则**：
  - 永远通过环境变量加载，不要硬编码到代码里
  - 不要提交到 git（用 `.gitignore` 排除 `.env` 文件）
  - 不要放在 URL query parameter 里（会被日志记录）
  - 泄露了立即 rotate（重新生成）

### API 格式对比

三大主流格式，核心差异在请求结构：

| 特性 | OpenAI 兼容 (DeepSeek 等) | Anthropic 原生 | Google AI (Gemini) |
|------|--------------------------|---------------|-------------------|
| 认证 header | `Authorization: Bearer <key>` | `x-api-key: <key>` | `?key=<key>` (query param) 或 OAuth |
| Endpoint | `/v1/chat/completions` | `/v1/messages` | `/v1beta/models/{model}:generateContent` |
| 角色 | `system`, `user`, `assistant` | `system` 单独字段 + `user`, `assistant` | `user`, `model` |
| 输出字段 | `choices[0].message.content` | `content[0].text` | `candidates[0].content.parts[0].text` |
| Token 统计 | `usage.{prompt,completion}_tokens` | `usage.{input,output}_tokens` | `usageMetadata.{prompt,candidates}TokenCount` |

**OpenAI 兼容格式**是事实标准。DeepSeek、Qwen、Mistral、Groq 等都兼容这个格式，意味着换一个 base URL 和 key 就能切换供应商。

### Streaming (Server-Sent Events)

普通请求：等模型生成完所有 token，一次性返回。
Streaming：模型每生成几个 token 就发一个 chunk，客户端逐步显示。

- **协议**：HTTP SSE（Server-Sent Events），响应是 `text/event-stream`
- **格式**：每个 chunk 是 `data: {json}\n\n`，最后一个是 `data: [DONE]\n\n`
- **为什么用**：用户感知延迟从「等 5 秒看到全部」变成「0.5 秒开始看到文字逐步出现」
- **代价**：客户端需要解析 stream，不能直接 `response.json()`

### Rate Limit 与定价

- **Rate limit**：每分钟请求数（RPM）和每分钟 token 数（TPM）的上限。超了返回 429。
- **响应 header**：`x-ratelimit-remaining-requests`、`x-ratelimit-reset-requests` 告诉你剩余额度和重置时间。
- **定价模型**：按 token 计费，input token 和 output token 价格不同。Output 通常比 input 贵 2-5 倍。
- **省钱直觉**：
  - 用最便宜的模型做实验（DeepSeek Chat 极便宜）
  - 控制 `max_tokens` 避免不必要的长输出
  - System prompt 会在每次请求中重复计费

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| 认证机制解剖 | `experiments/01_auth_anatomy.py` | 理解 API 认证的工作方式，看到认证失败的错误 |
| API 格式对比 | `experiments/02_api_formats.py` | 同一个问题发给 DeepSeek 和 Gemini，对比请求/响应结构 |
| 模型列表与选择 | `experiments/03_model_listing.py` | 查询可用模型，理解模型命名和选择策略 |
| Streaming 实战 | `experiments/04_streaming.py` | 在终端看到 token 逐个到达的过程 |
| 错误目录 | `experiments/05_error_catalog.py` | 主动触发各种 API 错误，建立错误处理直觉 |

运行前先安装依赖：

```bash
pip install requests
```

需要设置的环境变量：

```bash
export DEEPSEEK_API_KEY="your-key-here"
export GEMINI_API_KEY="your-key-here"    # 从 Google AI Studio 获取
```

## 推荐资源

- [DeepSeek API 文档](https://platform.deepseek.com/api-docs) — OpenAI 兼容格式的参考
- [Google AI Studio](https://aistudio.google.com/) — 获取 Gemini API key，查看 API 文档
- [Anthropic API Reference](https://docs.anthropic.com/en/api/messages) — Anthropic 原生格式（阅读理解，不需要自己的 key）
- [HTTP 状态码速查](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status) — 理解 401/403/429/500

## 学完之后

你应该能：
- 用 raw HTTP 调用任何 LLM API（不依赖 SDK）
- 看到一个新的 LLM 供应商，快速判断它是 OpenAI 兼容还是自有格式
- 根据任务需求选择合适的模型（能力 vs 价格 vs 速度）
- 实现 streaming 输出，让用户体验更好
- 看懂 API 错误码，知道该怎么处理
