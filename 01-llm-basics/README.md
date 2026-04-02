# Phase 1 — LLM Basics

> 它是什么

## 核心问题

学完这个 phase，你应该能回答：

1. **LLM 是什么？** 和传统规则系统、传统 NLP（分词 + 统计）有什么本质区别？
2. **Tokenization 怎么工作？** 为什么不是按字/词切分？中文和英文的 token 效率差多少？
3. **模型怎么生成文本？** Next token prediction 具体是什么意思？为什么说 LLM 本质上是个概率模型？
4. **Temperature 和 Top-p 在控制什么？** 什么时候用低 temperature？什么时候用高的？
5. **模型是怎么训练出来的？** Pre-training → SFT → RLHF 三阶段分别在做什么？

## 关键概念

### Transformer 架构

不需要推公式，但要理解核心思想：

- **Self-attention**：每个 token 能「看到」序列中所有其他 token，动态决定关注哪些。这是 Transformer 超越 RNN 的关键。
- **并行计算**：不像 RNN 必须逐步处理，Transformer 可以并行处理整个序列，训练效率大幅提升。
- **Scale 规律**：模型参数越多、训练数据越多、计算越多 → 能力涌现。这就是为什么大家在堆 GPU。

### Tokenization

LLM 不直接处理文字，而是处理 token（整数 ID）。

- **BPE (Byte Pair Encoding)**：从字符开始，反复合并最常见的相邻 pair，构建词表。平衡了字符级的灵活性和词级的效率。
- **关键直觉**：常见词是一个 token（`the` → 1 token），罕见词被拆成多个（`tokenization` → `token` + `ization`）。中文通常每个字 1-2 个 token，英文常见词 1 个 token。
- **为什么重要**：token 数直接决定 API 成本和上下文窗口的使用效率。

### 文本生成

LLM 的核心操作：给定前面的 token 序列，预测下一个 token 的概率分布。

- **Autoregressive**：每次只生成一个 token，把它加到序列末尾，再预测下一个。循环直到生成结束符或达到长度限制。
- **概率分布**：模型不是「选一个答案」，而是给词表中每个 token 一个概率。怎么从这个分布里选 token，就是 sampling 策略。

### Sampling 策略

控制「从概率分布中怎么选 token」：

| 参数 | 作用 | 低值效果 | 高值效果 |
|------|------|----------|----------|
| **Temperature** | 缩放概率分布 | 更确定，倾向高概率 token | 更随机，给低概率 token 更多机会 |
| **Top-p** | 只从累积概率前 p% 的 token 中选 | 候选更少，更保守 | 候选更多，更多样 |
| **Top-k** | 只从概率最高的 k 个 token 中选 | 候选更少 | 候选更多 |

- `temperature=0`：贪心解码（greedy），永远选概率最高的，输出完全确定。适合代码生成、事实查询。
- `temperature=0.7~1.0`：平衡创造性和连贯性。适合对话、写作。
- `temperature>1.0`：高度随机，容易出现不连贯。一般不用。

### 训练三阶段

1. **Pre-training**：在海量文本上训练 next token prediction。模型学到语言知识、世界知识、推理模式。耗时最长、成本最高。
2. **SFT (Supervised Fine-Tuning)**：在人工标注的指令-回答数据上微调。让模型学会「按指令回答问题」而不是「续写文本」。
3. **RLHF (Reinforcement Learning from Human Feedback)**：用人类偏好训练奖励模型，再用 RL 优化。让回答更有帮助、更安全、更符合人类期望。

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| Tokenization 可视化 | `experiments/01_tokenization.py` | 直观看到文本怎么被切成 token |
| 第一次 API 调用 | `experiments/02_first_api_call.py` | 看懂 LLM API 的完整请求/响应结构 |
| Sampling 参数实验 | `experiments/03_sampling_params.py` | 体感理解 temperature/top_p 的效果 |

运行前先安装依赖：

```bash
pip install tiktoken requests
```

API 实验需要设置环境变量：

```bash
export DEEPSEEK_API_KEY="your-key-here"
```

## 推荐资源

- [3Blue1Brown — But what is a GPT?](https://www.youtube.com/watch?v=wjZofJX0v4M) — Transformer 可视化，建立直觉
- [3Blue1Brown — Attention in Transformers](https://www.youtube.com/watch?v=eMlx5fFNoYc) — Self-attention 机制
- [Anthropic — LLM Basics (Academy)](https://docs.anthropic.com/) — 官方课程
- [OpenAI Tokenizer](https://platform.openai.com/tokenizer) — 在线 tokenizer playground
- [Andrej Karpathy — Let's build GPT](https://www.youtube.com/watch?v=kCc8FmEb1nY) — 从零实现一个小 GPT

## 学完之后

你应该能：
- 向别人解释 LLM 为什么能「理解」和「生成」语言（本质是概率预测）
- 估算一段文本大概要多少 token、花多少钱
- 根据任务选择合适的 temperature 参数
- 理解「模型幻觉」的根本原因（概率采样，不是真正理解）
