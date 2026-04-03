# Phase 6 — Extended Thinking

> 它怎么推理

## 从"说"到"想"

Phase 3 里你用 prompt 技巧（chain-of-thought、few-shot）让模型"展示推理过程"。但那本质上是一种输出格式——你要求模型把思考写出来，它就写了。模型的计算量（forward pass 次数）并没有增加。

Extended thinking 不一样。**它是 API 层面的能力：模型在生成最终回答之前，先用额外的 token 进行内部推理。** 这些 "thinking tokens" 是真正的额外计算——模型花更多算力来"想"，然后再"说"。

类比：
- Prompt-level CoT = 让人"边说边想"（说出来的就是想的）
- Extended thinking = 让人"先在草稿纸上演算，再给你答案"（草稿纸上的内容是额外的）

## 核心问题

学完这个 phase，你应该能回答：

1. **Extended thinking 和 prompt-level CoT 有什么本质区别？** 一个是输出格式技巧，一个是额外计算。它们在 API 层面怎么体现？
2. **Thinking tokens 在 API 响应里长什么样？** DeepSeek 的 `reasoning_content` 和 Anthropic 的 `thinking` block 分别是什么结构？
3. **什么类型的任务受益于 extended thinking？** 数学、逻辑、代码、多步推理——哪些场景有显著提升，哪些没区别？
4. **Thinking tokens 的成本是什么？** 它们怎么计费？和输出 token 一样吗？
5. **怎么控制思考的"深度"？** Anthropic 的 `budget_tokens` 参数是什么？DeepSeek 能控制吗？
6. **Streaming 时 thinking tokens 怎么处理？** 它们是先全部出完再出回答，还是交替出现？
7. **Extended thinking 和 tool use 能不能一起用？** 有什么限制？

## 关键概念

### Reasoning Model vs Chat Model

同一个 API provider 通常提供两类模型：

| 类型 | 示例 | 特点 |
|------|------|------|
| Chat model | `deepseek-chat`、`claude-sonnet-4-20250514` | 快速回答，token 成本低 |
| Reasoning model | `deepseek-reasoner`、`claude-sonnet-4-20250514` + thinking | 先推理再回答，token 成本高，准确率高 |

DeepSeek 把 reasoning 做成了独立模型（`deepseek-reasoner`，背后是 R1）。Anthropic 把 thinking 做成了同一个模型的参数开关。思路不同，效果类似。

### DeepSeek Reasoner 的 API 格式

DeepSeek Reasoner 的响应在标准 OpenAI 格式上加了一个字段：

```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "最终答案：42",
      "reasoning_content": "让我一步步分析这个问题……首先……然后……所以答案是 42。"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 50,
    "completion_tokens": 200,
    "reasoning_tokens": 1500,
    "completion_tokens_details": {
      "reasoning_tokens": 1500
    }
  }
}
```

关键点：
- `reasoning_content`：模型的思考过程，和 `content`（最终回答）分开
- `usage.reasoning_tokens`：思考用了多少 token——注意这个数字通常远大于回答本身
- 你的代码不需要任何改动（还是 `/chat/completions`），只是模型名换成 `deepseek-reasoner`

### Anthropic Extended Thinking 的 API 格式

Anthropic 不用独立模型，而是在请求里开一个开关：

```json
{
  "model": "claude-sonnet-4-20250514",
  "max_tokens": 16000,
  "thinking": {
    "type": "enabled",
    "budget_tokens": 10000
  },
  "messages": [...]
}
```

响应的 `content` 数组里会多出 `thinking` block：

```json
{
  "content": [
    {
      "type": "thinking",
      "thinking": "让我分析一下这个问题……首先考虑……"
    },
    {
      "type": "text",
      "text": "最终答案是 42。"
    }
  ],
  "usage": {
    "input_tokens": 50,
    "output_tokens": 1200
  }
}
```

关键点：
- `budget_tokens`：你控制模型最多花多少 token 来"想"。这是 Anthropic 独有的——你能调节思考深度
- `thinking` block 在 `text` block 之前——模型先想后说
- Thinking tokens 计入 `output_tokens`，按输出 token 价格计费

### 什么任务该用 Extended Thinking

**显著受益：**
- 数学题、逻辑推理、谜题
- 多步骤问题（需要维持中间状态）
- 代码 debug（需要追踪执行流程）
- 需要权衡多个因素的决策

**不太需要：**
- 简单的信息检索、翻译、总结
- 创意写作（想太多反而不好）
- 格式转换、数据提取

经验法则：**如果你自己做这个任务也需要草稿纸，那模型大概也需要 extended thinking。**

### Thinking Tokens 的成本现实

以 DeepSeek Reasoner 为例，一个数学问题的 token 分布：

```
Prompt tokens:     100     （你的问题）
Reasoning tokens:  2,000   （模型的思考）
Completion tokens: 50      （最终答案）
```

思考 token 占了 95% 的输出。虽然 DeepSeek 的定价较低，但 reasoning token 的量级意味着成本可能是普通对话的 10-50 倍。

Anthropic 的 `budget_tokens` 让你设上限，这是个有用的成本控制手段。

### Streaming 中的 Thinking

Streaming 时，thinking tokens 和 content tokens 是分阶段出的：

```
[thinking tokens 开始流出]  ← 模型在"想"
[thinking tokens 结束]
[content tokens 开始流出]   ← 模型在"说"
[content tokens 结束]
```

DeepSeek streaming 时，thinking 部分在 `delta.reasoning_content` 里，回答在 `delta.content` 里。你可以实时看到模型在"想什么"——这对理解模型推理过程非常有价值。

### Extended Thinking + Tool Use 的限制

这是一个实际的工程约束：

- **DeepSeek Reasoner：** 不支持 function calling / tool use。想要 reasoning + tools，你需要自己编排（先让 reasoner 想，再让 chat model 执行工具）
- **Anthropic：** Extended thinking 和 tool use 可以一起用，但有细节限制（比如 thinking block 在 tool use 循环中的行为）

这意味着 Phase 5 的 agent loop 和 Phase 6 的 extended thinking 目前并不容易直接组合——这是当前 LLM 工程的一个真实限制。

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| 基础推理观测 | `experiments/01_basic_reasoning.py` | 用 deepseek-reasoner 调一次 API，观察 reasoning_content 和 token 分布 |
| 推理 vs 直答对比 | `experiments/02_reasoning_vs_chat.py` | 同一个问题分别用 deepseek-chat 和 deepseek-reasoner，对比回答质量 |
| 推理边界探测 | `experiments/03_reasoning_limits.py` | 用不同难度的问题测试：简单问题 reasoning 是否浪费，难题是否真有提升 |
| Streaming 推理 | `experiments/04_streaming_thinking.py` | 用 streaming 实时观察 thinking tokens 的流出过程 |

运行前确保环境变量已设置：

```bash
export DEEPSEEK_API_KEY="your-key-here"
```

## 推荐资源

- [DeepSeek R1 — API 文档](https://api-docs.deepseek.com/guides/reasoning_model) — DeepSeek Reasoner 的使用指南
- [Anthropic — Extended Thinking](https://docs.anthropic.com/en/docs/build-with-claude/extended-thinking) — Anthropic 的 thinking 功能文档
- [DeepSeek R1 论文](https://arxiv.org/abs/2501.12948) — R1 的训练方法和技术细节
- [OpenAI — Reasoning Models](https://platform.openai.com/docs/guides/reasoning) — o1/o3 系列的推理模型指南（不同实现思路的参考）

## 学完之后

你应该能：
- 区分 prompt-level CoT 和 API-level extended thinking 的本质差异
- 用 DeepSeek Reasoner API 获取推理过程，理解 reasoning_content 的结构
- 判断一个任务是否值得用 reasoning model（成本 vs 收益）
- 理解 streaming 中 thinking tokens 的流出模式
- 知道 extended thinking 和 tool use 目前的组合限制
