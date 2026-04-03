# Phase 3 — Prompt Engineering

> 怎么有效地指令它

## 核心问题

学完这个 phase，你应该能回答：

1. **System prompt 在做什么？** 它和 user message 有什么本质区别？模型真的会「服从」system prompt 吗？
2. **怎么可靠地控制输出格式？** 想要 JSON、表格、特定结构，prompt 该怎么写？什么时候会失败？
3. **Few-shot 是什么？** 给例子 vs 不给例子，效果差多少？例子的质量和数量怎么权衡？
4. **Chain-of-thought 为什么有效？** 让模型「先想再答」能提升多少推理准确率？什么任务适合用？
5. **Prompt 有多脆弱？** 措辞的微小变化（换个词、换个顺序）会导致完全不同的输出吗？

## 关键概念

### System Prompt

System prompt 是对话开始前给模型的「角色设定」和「行为规则」。

- **作用**：设定角色（"你是一个翻译助手"）、限制行为（"只用中文回答"）、定义输出格式（"用 JSON 返回"）
- **和 user message 的区别**：system prompt 设定上下文和规则，user message 是具体任务。模型会把 system prompt 当作更高优先级的指令，但不是绝对的 — 足够强的 user message 可以覆盖 system prompt
- **实践要点**：
  - 简短明确比冗长模糊好
  - 正面指令（"用中文回答"）比负面指令（"不要用英文"）更可靠
  - System prompt 在每次请求中都会重复发送，占 token、花钱

### 结构化 Prompting

用清晰的结构控制模型的输出格式：

- **Delimiter 分隔**：用 `---`、`###`、XML 标签等分隔不同部分，帮助模型理解 prompt 的结构
- **输出模板**：在 prompt 中明确给出期望的输出格式，比如 "用以下 JSON 格式返回：{...}"
- **角色限定**：给模型一个明确的角色，缩小它的「行为空间」
- **关键直觉**：模型更像「补全」而不是「理解」— 你给它的格式越明确，它越容易沿着你的格式继续生成

### Few-shot Prompting

在 prompt 中给几个输入-输出的例子，让模型「模仿」你期望的模式。

| 方式 | 说明 | 适用场景 |
|------|------|----------|
| **Zero-shot** | 只给指令，不给例子 | 简单任务、模型已经擅长的事 |
| **One-shot** | 给一个例子 | 格式示范，让模型知道你要什么 |
| **Few-shot** | 给 2-5 个例子 | 复杂格式、特定风格、边界情况 |

- **例子的选择比数量重要**：覆盖边界情况的 3 个例子 > 重复模式的 10 个例子
- **例子的顺序有影响**：模型对最后一个例子的「记忆」最强（recency bias）
- **什么时候不用 few-shot**：任务本身很明确（如翻译），加例子反而浪费 token

### Chain-of-thought (CoT)

让模型在给出最终答案之前，先输出推理过程。

- **核心机制**：LLM 是 autoregressive 的 — 每个 token 只能基于前面的 token 生成。如果直接要求答案，模型必须在一个 token 内「想出」答案。让它先写推理步骤，等于给了它更多「计算空间」。
- **触发方式**：
  - 显式："请一步一步思考"（Let's think step by step）
  - 隐式：给出包含推理过程的 few-shot 例子
- **效果**：对数学、逻辑、多步推理任务提升显著（准确率可能从 30% → 80%+）
- **代价**：输出更长 → 更多 token → 更贵、更慢
- **什么时候不用**：简单事实查询、翻译、格式转换 — 加了 CoT 反而啰嗦

### Prompt 的脆弱性

Prompt engineering 的「工程」部分：同一个意图，不同的措辞可能产生很不同的结果。

- **顺序敏感**：指令的顺序影响模型的注意力分配。重要指令放前面或后面，效果不同。
- **措辞敏感**："列出" vs "枚举" vs "给我" — 看似同义，输出可能不同
- **否定不可靠**："不要提到 X" 反而可能让模型更容易提到 X（因为 X 进入了上下文）
- **实践启示**：不要写一次 prompt 就觉得搞定了。好的 prompt 需要迭代测试。

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| System Prompt 探索 | `experiments/01_system_prompt.py` | 对比有/无 system prompt 的行为差异 |
| 输出格式控制 | `experiments/02_output_format.py` | 用不同策略让模型输出结构化数据 |
| Few-shot 对比 | `experiments/03_few_shot.py` | Zero-shot vs few-shot 的效果差异 |
| Chain-of-thought | `experiments/04_chain_of_thought.py` | 直接回答 vs CoT 的推理准确率对比 |
| Prompt 敏感性 | `experiments/05_prompt_sensitivity.py` | 微小措辞变化对输出的影响 |

运行前先安装依赖：

```bash
pip install requests
```

需要设置的环境变量：

```bash
export DEEPSEEK_API_KEY="your-key-here"
```

## 推荐资源

- [Anthropic — Prompt Engineering Guide](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview) — 最实用的 prompt 工程指南
- [OpenAI — Prompt Engineering](https://platform.openai.com/docs/guides/prompt-engineering) — 通用技巧
- [Chain-of-Thought Prompting (Wei et al., 2022)](https://arxiv.org/abs/2201.11903) — CoT 的原始论文
- [Prompt Engineering Guide](https://www.promptingguide.ai/) — 社区整理的综合指南

## 学完之后

你应该能：
- 写出结构清晰、可靠控制输出的 prompt
- 根据任务类型选择合适的 prompting 策略（zero-shot / few-shot / CoT）
- 理解 prompt 为什么会「失败」，并知道怎么调试
- 对 "prompt 就是写一句话" 这种说法有自己的判断
