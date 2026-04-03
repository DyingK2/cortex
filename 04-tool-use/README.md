# Phase 4 — Tool Use

> 它怎么调工具

## 为什么这个 Phase 是转折点

Phase 1-3 里，LLM 只能「说话」。它能回答问题、生成文本，但不能做任何事情——不能查天气、不能读文件、不能调 API。

Tool use（也叫 function calling）改变了这一切：**LLM 可以决定调用外部工具，然后基于工具返回的结果继续回答。** 这是从「聊天机器人」到「AI agent」的第一步。

## 核心问题

学完这个 phase，你应该能回答：

1. **Tool use 的机制是什么？** LLM 本身并不执行工具——它只是输出一段结构化数据说"我想调这个工具"。谁来真正执行？
2. **工具定义怎么传给模型？** JSON Schema 在这里扮演什么角色？模型怎么知道有哪些工具可用？
3. **一次工具调用的完整流程是什么？** 从用户提问到最终回答，消息是怎么在 user → assistant → tool → assistant 之间流转的？
4. **模型怎么决定是否调用工具？** 什么情况下它会选择直接回答，什么情况下会调工具？`tool_choice` 参数怎么控制这个行为？
5. **Parallel tool calling 是什么？** 模型能一次请求调多个工具吗？这在 API 层面怎么表示？
6. **不同 API 的 tool use 格式有什么区别？** OpenAI 格式 vs Anthropic 格式，核心思路一样但细节不同。

## 关键概念

### Tool Use 不是魔法，是协议

LLM 不能「执行」任何东西。Tool use 的本质是：

1. 你在 API 请求里告诉模型："你有这些工具可用"（通过 `tools` 参数）
2. 模型分析用户问题后，**输出一段结构化的 JSON**，说"我想调用工具 X，参数是 Y"
3. **你的代码**负责真正执行这个工具调用（发 HTTP 请求、查数据库、读文件……）
4. 你把工具的执行结果放回消息列表，再次调用 API
5. 模型看到工具结果后，生成最终回答

关键理解：**模型只是在「说」它想调工具，真正的执行在你这边。** 这就是为什么叫 "function calling"——模型在 call function，但 function 的实现是你写的。

### 工具定义：JSON Schema

工具通过 JSON Schema 描述，告诉模型三件事：
- **名字**：工具叫什么（`get_weather`、`search_database`）
- **描述**：这个工具是干什么的（模型靠这个决定什么时候用它）
- **参数**：需要什么输入，每个参数的类型、描述、是否必填

```json
{
  "type": "function",
  "function": {
    "name": "get_weather",
    "description": "获取指定城市的当前天气信息",
    "parameters": {
      "type": "object",
      "properties": {
        "city": {
          "type": "string",
          "description": "城市名称，如 'Beijing'"
        }
      },
      "required": ["city"]
    }
  }
}
```

工具描述的质量直接影响模型的调用准确率。描述越清晰、参数越明确，模型越不容易犯错。

### 消息流转：多轮对话中的 tool 角色

一次完整的 tool use 对话的 `messages` 列表：

```
[user]       "北京今天天气怎么样？"
[assistant]  tool_calls: [{name: "get_weather", arguments: {city: "Beijing"}}]
[tool]       {result: "晴，25°C，湿度 40%"}
[assistant]  "北京今天天气晴朗，气温 25°C，湿度 40%，适合户外活动。"
```

注意：
- `assistant` 消息里带 `tool_calls` 字段——这是模型在「请求」调用工具
- `tool` 消息（有些 API 叫 `function`）——这是你把执行结果传回给模型
- 最后的 `assistant` 消息——模型根据工具结果生成自然语言回答

### tool_choice：控制工具调用行为

| 值 | 含义 |
|---|------|
| `auto` | 模型自己决定是否调工具（默认） |
| `none` | 禁止调工具，只能直接回答 |
| `required` | 必须调工具（Anthropic 用 `any`） |
| `{"type": "function", "function": {"name": "xxx"}}` | 必须调指定的工具 |

### Parallel Tool Calling

有些模型支持一次返回多个 tool call。比如用户问"北京和上海的天气"，模型可以同时请求两次 `get_weather`，而不是一次一个。

这在 API 响应里表现为 `tool_calls` 数组有多个元素，你需要全部执行后把结果一起传回去。

### OpenAI 兼容格式 vs Anthropic 原生格式

**OpenAI 格式**（DeepSeek、大多数兼容 API 都用这个）：
- 工具定义在 `tools` 参数里
- 模型响应里的 `tool_calls` 是 `message` 上的字段
- 工具结果用 `role: "tool"` 的消息传回，通过 `tool_call_id` 关联

**Anthropic 格式**：
- 工具定义也在 `tools` 参数里
- 模型响应用 `content` 数组里的 `tool_use` block
- 工具结果用 `tool_result` block 传回，通过 `tool_use_id` 关联
- `tool_choice` 的值不同：`auto` / `any` / `tool`

核心思路完全一样，只是 JSON 结构不同。理解了一个，另一个秒懂。

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| 基础 tool call | `experiments/01_basic_tool_call.py` | 完整走一遍 tool use 流程：定义工具 → 模型请求调用 → 执行 → 返回结果 |
| 工具描述的影响 | `experiments/02_tool_description.py` | 改变工具描述的措辞，观察模型调用行为的变化 |
| 多工具选择 | `experiments/03_multi_tools.py` | 提供多个工具，观察模型如何根据问题选择正确的工具 |
| Parallel tool calling | `experiments/04_parallel_calls.py` | 测试模型能否一次请求多个工具调用 |
| tool_choice 参数 | `experiments/05_tool_choice.py` | 对比 auto / none / required / 指定工具的行为差异 |
| Anthropic 格式对比 | `experiments/06_anthropic_format.py` | 用 Anthropic API 做同样的 tool call，对比两种格式的异同 |

运行前确保环境变量已设置：

```bash
export DEEPSEEK_API_KEY="your-key-here"
```

实验 06 还需要：

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

## 推荐资源

- [OpenAI — Function Calling Guide](https://platform.openai.com/docs/guides/function-calling) — 最清晰的 tool use 入门文档
- [Anthropic — Tool Use](https://docs.anthropic.com/en/docs/build-with-claude/tool-use/overview) — Anthropic 格式的官方文档
- [DeepSeek — Function Calling](https://api-docs.deepseek.com/guides/function_calling) — DeepSeek 的 tool use 文档
- [Anthropic Academy — Tool Use Course](https://docs.anthropic.com/) — 交互式课程

## 学完之后

你应该能：
- 向别人画出 tool use 的完整消息流转图（user → assistant(tool_call) → tool(result) → assistant(answer)）
- 自己写一个带工具的 API 调用，不依赖任何框架
- 理解为什么 tool use 是 agent 的基础——没有工具，agent 只能说不能做
- 根据场景选择 `tool_choice` 策略
- 在 OpenAI 兼容格式和 Anthropic 格式之间自如切换
