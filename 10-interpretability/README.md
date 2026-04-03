# Phase 10 — Interpretability

> 它内部在想什么

## 核心问题

学完这个 phase，你应该能回答：

1. **为什么需要 interpretability？** 模型越来越强，但我们不知道它「为什么」输出某个答案。这带来什么风险？
2. **什么是 mechanistic interpretability？** 和 behavioral testing（Phase 3 在做的）有什么本质区别？
3. **什么是 feature？** 模型内部的神经元在编码什么？为什么单个神经元不等于一个概念？
4. **什么是 superposition？** 为什么模型能用 N 个神经元表示远超 N 个概念？这给解释模型带来什么困难？
5. **Sparse Autoencoder (SAE) 是怎么工作的？** 它怎么把叠加的 feature 分解出来？
6. **Feature 能干什么？** 找到一个 feature 之后，能读取它、激活它、抑制它 — 这意味着什么？

## 关键概念

### 两种理解 LLM 的方式

| 方法 | 做什么 | 能回答 | 不能回答 |
|------|--------|--------|----------|
| **Behavioral** (黑箱) | 设计 prompt，观察输出 | 它在什么条件下表现好/差 | 它为什么这样回答 |
| **Mechanistic** (白箱) | 分析模型内部的权重和激活 | 它内部用什么机制来完成任务 | （计算成本极高，目前只能分析局部） |

Phase 1-9 做的都是 behavioral 方向。Phase 10 进入 mechanistic 方向。

### Neurons vs Features

- **Neuron（神经元）**：模型中一个具体的计算单元，有明确的位置（第几层、第几个）
- **Feature（特征）**：一个有意义的概念方向（比如「代码中的 Python 语法」「法语文本」「讽刺语气」）

关键发现：**一个 feature 通常不对应一个 neuron。** 大多数 neuron 是 polysemantic（多义的）— 同一个 neuron 在不同上下文中响应完全不同的概念。

### Superposition（叠加）

模型面临一个问题：现实世界的概念数量远超模型的维度数。

解决方案：**superposition** — 把多个 feature 叠加编码到同一组神经元中，用近似正交的方向来区分。就像在一个 3D 空间里塞进几百个「几乎不冲突」的方向。

代价：feature 之间会有少量干扰（interference），但只要这些 feature 不同时激活（稀疏性），干扰就可以忽略。

**为什么这很重要：** superposition 意味着你不能直接看单个神经元来理解模型。你需要找到那些隐藏的方向 — 这就是 SAE 做的事。

### Sparse Autoencoder (SAE)

SAE 是目前 interpretability 研究的核心工具：

```
模型中间层的激活向量 (d 维)
        ↓
   Encoder: 线性变换 → ReLU → 稀疏的高维表示 (D 维, D >> d)
        ↓
   Decoder: 线性变换 → 重建原始激活 (d 维)
```

- **输入**：模型某一层的 activation vector（比如 residual stream）
- **瓶颈**：编码到一个更高维但稀疏的空间（比如 d=4096 → D=65536，但只有几十个非零）
- **输出**：重建原始 activation

训练目标：重建误差最小 + 编码尽量稀疏。

结果：SAE 的每个高维方向倾向于对应一个可解释的 feature。

### Feature 的操作

找到 feature 之后，可以：

- **读取（Read）**：看某个 feature 在处理不同输入时的激活强度 → 理解这个 feature 在「检测什么」
- **激活（Activate/Steer）**：人工注入某个 feature 的激活 → 改变模型的行为（比如注入「法语」feature → 模型开始说法语）
- **抑制（Suppress）**：把某个 feature 的激活压到 0 → 关闭模型的某个能力或倾向

这就是为什么 interpretability 不只是学术研究 — 它给了你精确控制模型行为的能力。

### Circuits（回路）

单个 feature 告诉你「模型知道什么」，circuit 告诉你「模型怎么思考」：

- **Circuit**：一组 feature 之间的连接模式，共同完成某个计算任务
- 例子：IOI circuit（Indirect Object Identification）— 模型怎么理解「When Mary and John went to the store, John gave a drink to ___」中应该填 Mary

Circuits 研究目前还在早期，但它指向一个终极目标：**完全理解模型的推理过程。**

## 实验

| 实验 | 文件 | 目的 |
|------|------|------|
| Neuronpedia 探索 | `experiments/01_neuronpedia_explore.py` | 通过 API 查询已知 feature，直观看到 feature 是什么 |
| SAE 基础：Toy Model | `experiments/02_toy_sae.py` | 从零实现一个最简 SAE，理解 superposition 和 feature 分解 |
| Feature Steering | `experiments/03_feature_steering.py` | 观察激活/抑制特定 feature 对模型输出的影响 |

### 实验 1：Neuronpedia 探索

**目标：** 直观感受「feature 是什么」

Neuronpedia 是一个社区驱动的 feature 可视化平台，收录了对多个模型的 SAE 分析结果。通过它的 API，你可以：
- 查询特定 feature 的激活样本
- 看到哪些文本片段会触发某个 feature
- 理解 feature 的 specificity（有多精确）

**观察重点：**
- 一个 feature 到底有多「干净」？是不是真的只对应一个概念？
- 不同层的 feature 抽象程度有什么区别？（早期层 vs 晚期层）

### 实验 2：Toy Model SAE

**目标：** 亲手实现 superposition → SAE 分解的完整过程

用一个极简设置：
1. 构造一个 toy model：5 个已知 feature，压缩到 2 维空间（制造 superposition）
2. 训练一个 SAE 来恢复原始的 5 个 feature
3. 可视化：SAE 是否成功找到了那 5 个方向？

**观察重点：**
- Superposition 是什么样的？在 2D 空间里看到 5 个方向是什么感觉？
- SAE 的稀疏性约束（L1 penalty）怎么影响分解质量？
- 什么条件下 SAE 会失败？（feature 太多？不够稀疏？）

### 实验 3：Feature Steering

**目标：** 体感理解「feature 可以被操控」

使用 Anthropic 的 API（如果可用）或 TransformerLens + 开源模型：
- 找一个已知 feature（比如语言、语气、话题相关）
- 在推理时注入/抑制这个 feature
- 观察输出变化

**观察重点：**
- Steering 的效果有多强？是微调还是剧变？
- 有没有副作用？改变一个 feature 会不会影响其他能力？
- 这和 prompt engineering 比，哪个更精确？

## 工具

| 工具 | 用途 | 链接 |
|------|------|------|
| **Neuronpedia** | Feature 可视化平台，查看 SAE 分析结果 | neuronpedia.org |
| **TransformerLens** | Mechanistic interpretability 库，hook 进模型内部 | Neel Nanda 开发 |
| **SAELens** | 训练和分析 SAE 的库 | 基于 TransformerLens |
| **PyTorch** | 实现 toy model 和 SAE | — |

安装依赖：

```bash
pip install torch numpy matplotlib
# 实验 1 只需要 requests
# 实验 2-3 需要上面这些
# 如果要用 TransformerLens（实验 3 可选）：
# pip install transformer-lens sae-lens
```

## 推荐资源

### 必读

- [Anthropic — Scaling Monosemanticity (2024)](https://transformer-circuits.pub/2024/scaling-monosemanticity/) — SAE 扩展到 Claude 级别模型的里程碑论文
- [Anthropic — Toy Models of Superposition (2022)](https://transformer-circuits.pub/2022/toy_model/) — 理解 superposition 的经典论文，实验 2 的理论基础
- [Anthropic — Mapping the Mind of a Large Language Model (2024)](https://www.anthropic.com/research/mapping-mind-language-model) — 非技术向博客，feature 是什么、能干什么

### 深入

- [Anthropic — On the Biology of a Large Language Model (2025)](https://transformer-circuits.pub/2025/attribution-graphs/biology.html) — 最新研究：用 attribution graph 追踪模型的「思维过程」
- [Neel Nanda — Mechanistic Interpretability Quickstart Guide](https://www.neelnanda.io/mechanistic-interpretability/quickstart) — TransformerLens 作者的入门指南
- [3Blue1Brown — Visualizing Attention](https://www.youtube.com/watch?v=eMlx5fFNoYc) — 注意力机制可视化（Phase 1 也推荐过，这里是更深入的视角）

### 前沿

- [Anthropic — Circuit Tracing (2025)](https://transformer-circuits.pub/2025/attribution-graphs/) — Attribution graph + circuit 分析
- [Anthropic Research Blog](https://www.anthropic.com/research) — 持续跟进最新 interpretability 研究

## 学完之后

你应该能：
- 向别人解释为什么「看单个神经元」不够，以及 superposition 是什么
- 理解 SAE 的核心思路：把叠加的 feature 分解到稀疏的高维空间
- 用 Neuronpedia 查找和理解特定 feature
- 理解 feature steering 的原理和潜力
- 对「我们离真正理解 LLM 还有多远」有自己的判断
