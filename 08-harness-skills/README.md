# Phase 8 — Harness & Skills

> 怎么定制 AI 工具

## 核心问题

学完这个 phase，你应该能回答：

1. **Harness 是什么概念？** 为什么 AI 工具的价值不只在模型本身，还在模型外面那层「壳」？
2. **CLAUDE.md 的加载机制是怎样的？** 项目级、用户级、`.claude/` 目录分别在什么时候生效？优先级是什么？
3. **Hooks 解决什么问题？** 为什么需要在工具调用前后插入自动化逻辑？和直接写在 prompt 里有什么区别？
4. **Skills 是什么？** 和普通 prompt 有什么区别？为什么要把 prompt 变成可复用的模板？
5. **Settings 和 Memory 各自的作用范围？** 什么信息该放 settings，什么该放 memory，什么该放 CLAUDE.md？

## 关键概念

### Harness（驾驭层）

LLM 本身是个 stateless 的文本生成器。要让它变成有用的工具，需要在它外面包一层：

```
┌─────────────────────────────────────────┐
│              Harness                     │
│  ┌───────────┐  ┌──────────┐            │
│  │ CLAUDE.md │  │ Settings │            │
│  │ (指令)     │  │ (配置)    │            │
│  └───────────┘  └──────────┘            │
│  ┌───────────┐  ┌──────────┐            │
│  │  Hooks    │  │  Skills  │            │
│  │ (自动化)   │  │ (模板)    │            │
│  └───────────┘  └──────────┘            │
│  ┌───────────┐                          │
│  │  Memory   │                          │
│  │ (持久记忆) │                          │
│  └───────────┘                          │
│            ┌─────────┐                  │
│            │  Model  │                  │
│            │ (LLM)   │                  │
│            └─────────┘                  │
└─────────────────────────────────────────┘
```

这就是 harness 的核心思想：**模型能力是固定的，但通过定制它的上下文、工具、自动化流程，你可以把同一个模型变成完全不同的工具。**

Claude Code 是目前最完整的 harness 实现之一。它的每个机制都在解决一个具体问题：

| 机制 | 解决的问题 | 持久性 |
|------|-----------|--------|
| CLAUDE.md | 每次对话都要重复说的项目规则 | 跟项目走（Git） |
| Settings | 工具行为的全局配置 | 跟用户走 |
| Hooks | 工具调用前后的自动检查 | 跟用户/项目走 |
| Skills | 经常重复的复杂指令 | 跟用户/项目走 |
| Memory | 跨对话的经验积累 | 跟用户走 |

### CLAUDE.md — 项目指令

CLAUDE.md 是项目级的系统 prompt。Claude Code 启动时自动加载，相当于给模型注入项目上下文。

**加载层级（从高到低）：**

1. **项目根目录** `./CLAUDE.md` — 团队共享的项目规则，提交到 Git
2. **`.claude/` 目录** `./.claude/CLAUDE.md` — 个人的项目补充，可以 gitignore
3. **用户全局** `~/.claude/CLAUDE.md` — 所有项目通用的个人偏好

关键认知：CLAUDE.md 不是文档，是**指令**。写法应该像给同事的 onboarding 备忘录，不是给用户的 README。

**好的 CLAUDE.md 应该包含：**
- 项目技术栈和约定（语言、框架、代码风格）
- 测试和构建命令
- 不能从代码推断出的项目特殊规则
- 明确的禁止事项

**不该放进 CLAUDE.md 的：**
- 代码能自己表达的东西（架构、目录结构）
- 一次性任务的指令（用对话说就行）
- 过于详细的操作步骤（模型自己能推断）

### Hooks — 自动化钩子

Hooks 在 Claude Code 执行特定动作前后自动触发 shell 命令。关键区别：**hook 由 harness 执行，不是 LLM 执行。** 所以它是确定性的、可靠的。

**Hook 触发时机：**

| Event | 触发点 | 用途举例 |
|-------|--------|---------|
| `PreToolUse` | 工具调用前 | 拦截危险操作、格式检查 |
| `PostToolUse` | 工具调用后 | 自动格式化、日志记录 |
| `Notification` | Claude 发通知时 | 自定义通知方式 |
| `Stop` | Claude 停止响应时 | 自动验证、触发后续流程 |

**配置位置：** `~/.claude/settings.json` 或 `.claude/settings.json`

```jsonc
// settings.json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write",           // 匹配哪个工具
        "hooks": [
          {
            "type": "command",
            "command": "echo 'About to write a file'"
          }
        ]
      }
    ]
  }
}
```

**关键直觉：** Hook 解决的是「每次都要手动检查」的问题。如果你发现自己反复在 Claude 写文件后手动跑 linter，那就该用 hook 自动化它。

### Skills — 可复用指令模板

Skills 是预定义的 prompt 模板，通过 `/skill-name` 触发。本质上是把复杂的、重复的指令打包成一个快捷方式。

**Skills 存放位置：**
- 用户级：`~/.claude/skills/`
- 项目级：`.claude/skills/`

**一个 skill 文件的结构：**

```markdown
---
description: 简短描述，Claude 用来判断何时建议使用
---

# Skill 名称

详细的指令内容...
可以包含变量占位符 $ARGUMENTS
```

**Skills vs 直接在对话里说：**
- Skill 是**可复用的** — 不需要每次重新描述
- Skill 是**可共享的** — 团队可以统一工作流
- Skill 有**上下文加载** — 可以 include 其他文件作为参考

### Settings — 全局配置

`~/.claude/settings.json` 控制 Claude Code 的行为：

- 权限：哪些工具自动批准、哪些需要确认
- Hooks：自动化流程
- 模型偏好
- 自定义 slash commands

**和 CLAUDE.md 的区别：** Settings 控制工具的行为（权限、自动化），CLAUDE.md 控制模型的行为（输出风格、项目规则）。

### Memory — 跨对话记忆

Memory 系统让 Claude Code 在多次对话间积累经验。

**存放位置：** `~/.claude/projects/<project-path>/memory/`

**结构：**
- `MEMORY.md` — 索引文件，列出所有记忆条目
- 独立的 `.md` 文件 — 每条记忆的详细内容

**记忆类型：**
| 类型 | 存什么 | 例子 |
|------|--------|------|
| user | 用户背景、偏好 | "用户是数据科学家，偏好 Python" |
| feedback | 用户的纠正和确认 | "不要在测试中 mock 数据库" |
| project | 项目动态信息 | "下周四之前代码冻结" |
| reference | 外部资源指针 | "bug 跟踪在 Linear 的 INGEST 项目" |

**关键认知：** Memory 不是什么都存。能从代码推断的不存，能从 git 历史看的不存，一次性的不存。只存**跨对话有用的、不能从项目状态推断的信息**。

## 实验

### 实验 1：解剖当前 CLAUDE.md

**目标：** 理解 CLAUDE.md 的实际加载机制和编写原则

**做什么：**
1. 查看本项目的 `CLAUDE.md`，分析每条指令的作用
2. 查看 `~/.claude/CLAUDE.md` 是否存在（用户全局指令）
3. 查看 `.claude/` 目录下是否有额外指令文件
4. 对比观察：修改 CLAUDE.md 中的一条规则，在新对话中验证 Claude 是否遵守

**观察什么：**
- CLAUDE.md 中哪些指令你能感受到实际效果？
- 哪些指令其实可以删掉（模型自己能推断出来）？
- 如果两层 CLAUDE.md 有冲突，实际会怎样？

### 实验 2：创建一个 Hook

**目标：** 体验 hook 的自动化能力，理解 harness 层和 LLM 层的区别

**做什么：**
1. 在 `.claude/settings.json` 中添加一个简单的 `PostToolUse` hook
2. 比如：每次 Claude 写文件后，自动检查文件是否包含硬编码的 API key
3. 测试触发 hook，观察输出
4. 尝试一个 `PreToolUse` hook：在执行 bash 命令前打印警告

**观察什么：**
- Hook 的执行是确定性的还是概率性的？（对比让 LLM 自己检查）
- Hook 失败时会发生什么？Claude 会怎么反应？
- 什么场景适合用 hook，什么适合写在 CLAUDE.md 里？

### 实验 3：创建一个 Skill

**目标：** 理解 skill 的本质——把复杂指令打包成可复用模板

**做什么：**
1. 在 `.claude/skills/` 下创建一个自定义 skill
2. 建议做一个 `experiment-report` skill：给定实验结果，生成标准化的观察报告
3. 用 `/experiment-report` 触发，传入不同参数
4. 对比直接在对话里给完整指令 vs 用 skill 的体验差异

**观察什么：**
- Skill 是在对话开始时加载的，还是调用时加载的？
- Skill 里的 `$ARGUMENTS` 占位符是怎么被替换的？
- 什么类型的指令值得做成 skill？

### 实验 4：Memory 系统探索

**目标：** 理解 memory 的存储机制和实际价值

**做什么：**
1. 查看 `~/.claude/projects/` 目录结构，理解 memory 的物理存储
2. 查看当前项目的 `MEMORY.md` 和各个记忆文件
3. 让 Claude 记住一条新信息，观察文件变化
4. 开启新对话，验证记忆是否生效
5. 让 Claude 忘记一条信息，观察文件变化

**观察什么：**
- Memory 和 CLAUDE.md 的区别在哪？什么时候用哪个？
- Claude 是怎么决定主动存储 vs 不存储的？
- Memory 文件的 frontmatter 有什么作用？

### 实验 5：组合使用——设计你自己的工作流

**目标：** 综合运用 CLAUDE.md + hooks + skills + memory，定制一个完整工作流

**做什么：**
1. 选一个你真实的工作场景（比如：写实验代码 → 测试 → 记录观察）
2. 设计 CLAUDE.md 规则、hook、skill 的组合方案
3. 实际配置并在几次对话中使用
4. 记录哪些配置有用、哪些多余

**观察什么：**
- 各个机制之间是怎么配合的？
- 过度配置和配置不足的边界在哪？
- 你觉得还缺什么机制？

## 参考资源

- [Claude Code 官方文档](https://docs.anthropic.com/en/docs/claude-code)
- [CLAUDE.md 最佳实践](https://docs.anthropic.com/en/docs/claude-code/claude-md)
- [Claude Code Hooks 文档](https://docs.anthropic.com/en/docs/claude-code/hooks)
- 本项目自身的 `CLAUDE.md` 和 `.claude/` 目录 — 最好的学习材料就是你正在用的东西

## 核心收获

学完这个 phase，你应该理解：

- **模型和工具是两回事。** 同一个模型，不同的 harness 配置，产出完全不同的体验。
- **确定性 vs 概率性。** Hooks 是确定性的（harness 执行），CLAUDE.md 是概率性的（LLM 解读）。关键检查不能只靠 prompt。
- **配置的层级思维。** 全局 vs 项目 vs 对话，持久 vs 临时，团队共享 vs 个人定制——每条规则都该想清楚放在哪一层。
- **过度配置是真实的风险。** 不是配置越多越好。CLAUDE.md 太长模型会忽略，hooks 太多会拖慢速度，skills 太多会选择困难。
