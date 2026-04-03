# Phase 5 — Agent Loop

> 它怎么自主循环

## 从 Tool Use 到 Agent

Phase 4 里你手动编排了工具调用：发请求 → 拿到 tool_call → 执行 → 结果传回 → 拿到回答。两次 API 调用，一次工具执行，流程是你硬编码的。

Agent loop 把这个过程变成一个 **while 循环**：只要模型还在请求工具调用，就继续执行。模型自己决定什么时候调工具、调哪个、调几次，直到它认为任务完成了，返回 `finish_reason: "stop"`。

**这就是 agent 的本质——不是一个更聪明的模型，而是一个循环。**

## 核心问题

学完这个 phase，你应该能回答：

1. **Agent loop 的结构是什么？** 最小的 agent loop 需要哪几个部分？和 Phase 4 的手动编排有什么本质区别？
2. **谁在控制循环？** 模型决定「做什么」，但谁决定「是否继续」？harness（编排代码）的职责边界在哪里？
3. **模型怎么知道任务完成了？** 它靠什么信号决定停止调工具、给出最终回答？
4. **多步任务怎么运作？** 一个需要 3-5 次工具调用才能完成的任务，消息列表是怎么增长的？
5. **上下文窗口怎么被消耗？** 每轮循环 token 怎么增长？什么时候会撞到上下文窗口的限制？
6. **错误怎么处理？** 工具执行失败时，应该把什么传回模型？模型能自己恢复吗？
7. **怎么防止无限循环？** 如果模型一直调工具不停下来怎么办？

## 关键概念

### Agent Loop 的最小结构

```python
messages = [{"role": "user", "content": user_task}]

while True:
    response = call_llm(messages, tools=TOOLS)
    assistant_msg = response.choices[0].message

    # 把 assistant 的回复加入对话历史
    messages.append(assistant_msg)

    # 模型说"我完成了"
    if response.choices[0].finish_reason == "stop":
        print(assistant_msg.content)
        break

    # 模型请求调用工具
    for tool_call in assistant_msg.tool_calls:
        result = execute_tool(tool_call)
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result)
        })
```

就这么多。整个 "agent" 的核心就是这个 while 循环。Phase 4 里你写了线性的四步流程，这里变成了循环——模型可以调用任意多次工具，每次调用的结果都影响下一步决策。

### Harness：循环的控制者

运行 agent loop 的那段代码叫 **harness**（有时也叫 orchestrator、runtime）。

harness 的职责：
- **执行工具**：模型只是"说"想调工具，真正执行的是 harness
- **管理对话历史**：维护 messages 列表，确保每轮的消息正确拼装
- **控制循环**：设置最大迭代次数、超时、错误处理等安全机制
- **不做决策**：harness 不应该决定调什么工具——那是模型的事

关键区分：**模型做「what」的决策，harness 做「how」的执行。** 模型说"调 get_weather"，harness 去调；模型说"完成了"，harness 就停。但 harness 也有权说"不管你想不想停，已经循环 20 次了，强制结束"。

### 消息列表的增长

一个需要 3 次工具调用的任务，messages 列表的变化：

```
初始:
  [user] "任务描述"

第 1 轮:
  [user] "任务描述"
  [assistant] tool_calls: [search_files(...)]
  [tool] {搜索结果}

第 2 轮:
  [user] "任务描述"
  [assistant] tool_calls: [search_files(...)]
  [tool] {搜索结果}
  [assistant] tool_calls: [read_file(...)]
  [tool] {文件内容}

第 3 轮:
  [user] "任务描述"
  [assistant] tool_calls: [search_files(...)]
  [tool] {搜索结果}
  [assistant] tool_calls: [read_file(...)]
  [tool] {文件内容}
  [assistant] tool_calls: [write_file(...)]
  [tool] {"success": true}

最终:
  [assistant] "我已经完成了修改，具体改了……"
```

注意每轮都带着完整的历史。这就是为什么 agent 循环越长，token 消耗增长越快——**不是线性增长，而是累积增长**。第 N 轮的 prompt tokens ≈ 前 N-1 轮所有消息的总长度。

### 停止条件

模型停止调用工具的信号：

| 信号 | 含义 |
|------|------|
| `finish_reason: "stop"` | 模型认为任务完成，给出最终文本回答 |
| `finish_reason: "length"` | token 用完了，被强制截断（不是正常停止） |
| harness 设置的 max_iterations | 安全阀——防止模型陷入无限循环 |

真实的 agent 系统通常同时检查这三个条件。

### 错误处理：让模型自己恢复

当工具执行失败时，最好的做法是**把错误信息原样传回模型**，而不是你的代码来处理。

```python
try:
    result = execute_tool(tool_call)
except Exception as e:
    result = {"error": str(e)}

# 不管成功失败，都传回模型
messages.append({
    "role": "tool",
    "tool_call_id": tool_call.id,
    "content": json.dumps(result)
})
```

为什么？因为模型通常能理解错误信息并调整策略：
- 文件不存在 → 模型会尝试搜索正确的文件名
- 参数格式错 → 模型会修正参数重试
- 权限不够 → 模型会告诉用户需要权限

这就是 agent 的"自主性"——不需要你写 if-else 来处理每种错误，模型自己就能做出判断。

### Token 成本的现实

假设每轮对话平均 500 tokens（包括工具定义、调用、结果），一个需要 10 轮的 agent 任务：

```
第 1 轮 prompt:  500 tokens
第 2 轮 prompt:  1,000 tokens
第 3 轮 prompt:  1,500 tokens
...
第 10 轮 prompt: 5,000 tokens

总 prompt tokens: 500 + 1000 + ... + 5000 = 27,500 tokens
```

这是等差数列求和：`N × (N+1) / 2 × 每轮平均 tokens`。10 轮不算多，但 token 用量是单轮的 55 倍。这就是为什么真实 agent 系统都在想办法压缩上下文——summary、sliding window、只保留关键信息。

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| 最小 agent loop | `experiments/01_minimal_loop.py` | 把 Phase 4 的线性代码改成 while 循环，跑通最基本的 agent |
| 多步任务 | `experiments/02_multi_step.py` | 一个需要多次工具调用才能完成的任务，观察模型如何自主规划步骤 |
| 错误恢复 | `experiments/03_error_recovery.py` | 让工具故意失败，观察模型能否自己诊断问题并调整策略 |
| 上下文增长观测 | `experiments/04_context_growth.py` | 打印每轮的 token 用量，直观看到累积增长 |

运行前确保环境变量已设置：

```bash
export DEEPSEEK_API_KEY="your-key-here"
```

## 推荐资源

- [LLM Powered Autonomous Agents — Lilian Weng](https://lilianweng.github.io/posts/2023-06-23-agent/) — Agent 系统的经典综述，ReAct、Reflexion 等模式
- [ReAct: Synergizing Reasoning and Acting](https://arxiv.org/abs/2210.03629) — ReAct 论文，交替推理和行动
- [Anthropic — Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) — Anthropic 对 agent 架构的实践总结
- [OpenAI — Function Calling Guide](https://platform.openai.com/docs/guides/function-calling) — 工具调用的基础（Phase 4 复习）

## 学完之后

你应该能：
- 从零写一个 agent loop，不依赖任何 agent 框架
- 解释 agent 和 chatbot 的本质区别（循环 + 工具执行，不只是更聪明的对话）
- 预估一个 agent 任务的 token 成本（理解累积增长）
- 设计合理的停止条件和安全机制
- 理解 Claude Code、Cursor 这类工具的核心架构——它们本质上就是一个 agent loop + 一组工具
