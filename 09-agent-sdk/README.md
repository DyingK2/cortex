# Phase 9 — Agent SDK

> 怎么构建自定义 agent

## 从手写循环到框架

Phase 5 里你从零写了一个 agent loop：while 循环 + tool execution + 消息管理。那是 agent 的本质，但也暴露了一个问题：**当 agent 变复杂时，你需要自己处理的东西太多了。**

- 工具注册和参数校验要自己写
- 对话历史管理要自己做
- 多个 agent 协作要自己编排
- 错误恢复、重试、超时要自己实现
- 上下文压缩、memory 要自己设计

Agent SDK（agent 框架）把这些通用问题抽象出来，让你专注于 agent 的核心：**定义它能做什么，以及它该怎么做决策。**

**但框架不是魔法。** 理解 Phase 5 的手写循环之后再学框架，你会知道框架底下做了什么，什么时候该用框架，什么时候框架反而碍事。

## 核心问题

学完这个 phase，你应该能回答：

1. **Agent SDK 解决了哪些 Phase 5 没解决的问题？** 从手写循环到框架，具体省了什么？又隐藏了什么？
2. **Agent 框架的核心抽象是什么？** Agent、Tool、Memory、Planning——这些概念在不同框架中怎么映射？
3. **怎么注册自定义工具？** 框架的工具注册 vs Phase 4 的手写 JSON schema，体验差异在哪？
4. **怎么扩展 Agent 的行为？** 不只是给 agent 加工具，而是改变它的决策逻辑——框架允许你做到什么程度？
5. **多 agent 协作是怎么工作的？** 多个 agent 之间怎么分工、怎么通信、谁来协调？
6. **框架 vs 手写的取舍？** 什么项目该用框架？什么时候手写反而更好？判断标准是什么？

## 为什么选 Qwen-Agent

这个 phase 的主力框架是 [Qwen-Agent](https://github.com/QwenLM/Qwen-Agent)。选它的理由：

- **轻量：** 核心概念少，源码可读，不像 LangChain 那样层层抽象到看不懂底层
- **OpenAI 兼容：** 直接对接 DeepSeek（我们的主力 API），不需要额外适配
- **中文生态：** 文档、示例、社区都有中文支持
- **够用但不过度：** 提供了 Agent 基类、工具注册、多 agent 协调，没有引入太多"框架魔法"

对比其他框架：

| 框架 | 特点 | 适合 |
|------|------|------|
| **Qwen-Agent** | 轻量、OpenAI 兼容、源码可读 | 学习 agent 框架的本质、快速原型 |
| **LangChain / LangGraph** | 生态最大、抽象最多 | 需要丰富集成的生产项目 |
| **Anthropic Agent SDK** | Claude 原生、handoff 模式 | Claude API 深度集成 |
| **CrewAI** | 角色扮演、多 agent 协作 | 多 agent 场景快速搭建 |
| **原生手写** | 零依赖、完全控制 | 简单场景、需要极致控制 |

## 关键概念

### Agent 框架的核心抽象

不管哪个框架，都在解决同一组问题，只是 API 设计不同：

```
┌─────────────────────────────────────────────┐
│                Agent SDK                     │
│                                              │
│  ┌─────────┐   定义 agent 的身份和行为        │
│  │  Agent   │   system prompt + 工具集        │
│  └────┬────┘   + 决策逻辑                     │
│       │                                      │
│  ┌────┴────┐   工具注册：从 Python 函数        │
│  │  Tool   │   自动生成 JSON schema            │
│  └────┬────┘   + 参数校验 + 执行               │
│       │                                      │
│  ┌────┴────┐   对话历史 + 跨对话记忆            │
│  │ Memory  │   框架自动管理 messages 列表       │
│  └────┬────┘                                  │
│       │                                      │
│  ┌────┴────┐   多 agent 之间的任务分配          │
│  │ Router  │   和结果传递                      │
│  └─────────┘                                  │
└─────────────────────────────────────────────┘
```

### 对比：手写 vs 框架

**Phase 5 手写工具注册：**

```python
# 手动定义 JSON schema
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "获取天气信息",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名"}
            },
            "required": ["city"]
        }
    }
}]

# 手动做 name → function 映射
def execute_tool(tool_call):
    if tool_call.function.name == "get_weather":
        args = json.loads(tool_call.function.arguments)
        return get_weather(**args)
```

**框架的工具注册：**

```python
from qwen_agent.tools import BaseTool, register_tool

@register_tool('get_weather')
class GetWeather(BaseTool):
    description = '获取天气信息'
    parameters = [{'name': 'city', 'type': 'string', 'description': '城市名', 'required': True}]

    def call(self, params, **kwargs):
        city = params['city']
        return f'{city}的天气：晴，25°C'
```

区别不只是语法。框架帮你做了：
- 参数校验（类型、必填项）
- JSON schema 自动生成（不用手写那堆 JSON）
- name → function 映射（不用 if-else 分发）
- 错误处理（工具异常不会导致整个 agent 崩溃）

### Qwen-Agent 的 Agent 体系

Qwen-Agent 提供了几个层次的 Agent：

```
Agent (基类)
├── Assistant        最常用，内置 function calling loop
├── ReActChat        ReAct 模式：思考 → 行动 → 观察
├── Router           根据输入分发给不同的子 agent
└── 自定义 Agent      继承 Agent 基类，重写 _run() 方法
```

**Assistant** 是最直接的——它就是 Phase 5 的 agent loop，但框架帮你处理了循环、消息管理、工具调用：

```python
from qwen_agent.agents import Assistant

bot = Assistant(
    llm={'model': 'deepseek-chat', 'api_key': 'xxx', 'base_url': 'xxx'},
    system_message='你是一个天气助手。',
    function_list=['get_weather']
)

# 一行代码跑起来，框架处理整个 agent loop
for response in bot.run([{"role": "user", "content": "北京天气怎么样？"}]):
    print(response)
```

### 多 Agent 协作

当任务复杂到一个 agent 搞不定时，可以用多个 agent 分工：

```
用户请求
    │
    ▼
┌─────────┐
│  Router  │  分析任务类型
└────┬────┘
     │
     ├── 代码问题 ──▶ CodingAgent (有代码执行工具)
     ├── 数据问题 ──▶ DataAgent (有数据查询工具)
     └── 通用问题 ──▶ ChatAgent (纯对话)
```

Qwen-Agent 的 `Router` 就是做这件事：

```python
from qwen_agent.agents import Router

router = Router(
    llm=llm_cfg,
    agents=[coding_agent, data_agent, chat_agent]
)
```

Router 本身也是一个 agent——它用 LLM 来决定把任务分给谁。这就是 "agent 套 agent" 的模式。

### 框架的代价

框架不是免费的午餐：

| 代价 | 说明 |
|------|------|
| **黑盒** | 框架内部的 agent loop 你看不到，出问题时调试更难 |
| **依赖** | 框架版本更新可能 break API，你的代码跟着被影响 |
| **抽象泄漏** | 框架的抽象和底层 API 不完全对齐时，你需要 hack |
| **性能开销** | 框架的通用处理不一定适合你的场景 |
| **学习成本** | 框架自身的概念和 API 也需要学 |

**判断标准：**
- 工具 ≤ 3 个、逻辑简单 → 手写更快
- 工具 > 5 个、需要多 agent、需要 memory → 框架省事
- 生产环境、需要可靠性 → 看框架的成熟度和社区
- 学习目的 → **先手写理解本质，再用框架提效**（你已经做了 Phase 5，现在正好用框架）

## 实验

### 实验 1：Qwen-Agent Hello World

**目标：** 用框架跑通最简单的 agent，对比 Phase 5 手写循环的代码量

**做什么：**
1. 安装 Qwen-Agent：`pip install qwen-agent`
2. 用 `Assistant` 创建一个带工具的 agent
3. 注册一个自定义工具（比如 `get_time`）
4. 给 agent 一个需要调用工具的任务，观察完整流程

**文件：** `experiments/01_hello_qwen_agent.py`

**观察什么：**
- 框架帮你省了多少代码？具体省了哪些部分？
- agent loop 在哪里？你能不能看到框架内部的循环逻辑？
- 和 Phase 5 的 `01_minimal_loop.py` 对比，输入输出有什么区别？

### 实验 2：自定义工具注册

**目标：** 深入理解框架的工具抽象，对比手写 JSON schema

**做什么：**
1. 注册 2-3 个自定义工具（建议：文件读写、简单计算、信息查询）
2. 给 agent 一个需要组合使用多个工具的任务
3. 尝试注册一个参数复杂的工具（嵌套对象、数组参数），看框架怎么处理
4. 故意让工具返回错误，观察框架的错误处理

**文件：** `experiments/02_custom_tools.py`

**观察什么：**
- 框架生成的 JSON schema 和你手写的一样吗？
- 参数校验在哪一层发生？框架层还是 LLM 层？
- 工具执行失败时，框架的行为 vs Phase 5 手写的行为

### 实验 3：自定义 Agent 行为

**目标：** 不只是"给 agent 加工具"，而是改变 agent 的决策逻辑

**做什么：**
1. 继承 `Agent` 基类，实现自己的 `_run()` 方法
2. 做一个 "谨慎型 agent"：每次调用工具前先输出思考过程（类似 ReAct）
3. 做一个 "确认型 agent"：高风险操作前要求用户确认
4. 对比自定义 agent 和默认 `Assistant` 的行为差异

**文件：** `experiments/03_custom_agent.py`

**观察什么：**
- 框架给你多大的自由度来定制 agent 行为？
- 哪些行为容易定制，哪些被框架锁死了？
- 继承基类 vs 从零写，哪个更灵活？哪个更省事？

### 实验 4：多 Agent 协作

**目标：** 理解多 agent 的核心问题——分工和通信

**做什么：**
1. 创建 2-3 个专业化 agent（如：研究 agent、写作 agent、审核 agent）
2. 用 `Router` 实现任务自动分发
3. 给一个复杂任务，观察 router 怎么分配、各 agent 怎么协作
4. 尝试 agent 之间传递结果的场景

**文件：** `experiments/04_multi_agent.py`

**观察什么：**
- Router 靠什么判断该分给哪个 agent？它的判断可靠吗？
- 多 agent 的 token 消耗和单 agent 比怎么样？
- 什么时候一个强 agent + 多工具就够了，什么时候真的需要多 agent？

### 实验 5：框架 vs 手写——同一任务双实现

**目标：** 直接对比，建立自己的判断标准

**做什么：**
1. 选一个中等复杂的任务（比如：读取文件列表 → 分析内容 → 生成摘要报告）
2. 用 Qwen-Agent 框架实现一遍
3. 用 Phase 5 的手写 agent loop 实现一遍
4. 对比：代码量、可读性、可调试性、扩展性、token 用量

**文件：** `experiments/05_framework_vs_raw.py`

**观察什么：**
- 同一个任务，两种实现的代码量差多少？
- 出问题时，哪个更容易调试？
- 要加一个新功能（比如重试逻辑），哪个改起来更快？
- 你的判断：这个任务该用框架还是手写？

## 安装和环境

```bash
pip install qwen-agent

# 确保 API 环境变量已设置
export DEEPSEEK_API_KEY="your-key-here"
```

Qwen-Agent 支持 OpenAI 兼容 API，LLM 配置示例：

```python
llm_cfg = {
    'model': 'deepseek-chat',
    'model_server': 'https://api.deepseek.com/v1',
    'api_key': os.getenv('DEEPSEEK_API_KEY'),
}
```

## 推荐资源

- [Qwen-Agent GitHub](https://github.com/QwenLM/Qwen-Agent) — 源码是最好的文档，尤其看 `qwen_agent/agents/` 目录
- [Qwen-Agent 示例](https://github.com/QwenLM/Qwen-Agent/tree/main/examples) — 官方示例，从简单到复杂
- [Anthropic — Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) — Agent 设计的实践原则（框架无关）
- [Anthropic Agent SDK](https://github.com/anthropics/anthropic-sdk-python) — Claude 生态的 agent 框架，对比参考
- [LangChain 文档](https://python.langchain.com/) — 最大的 agent 框架，了解生态但不必深入

## 学完之后

你应该能：
- 用 agent 框架快速搭建一个带工具的 agent，不需要手写 agent loop
- 解释 agent 框架的核心抽象（Agent、Tool、Memory、Router）和它们对应的底层实现
- 判断一个场景该用框架还是手写——不是"框架更高级所以用框架"，而是基于具体需求
- 创建自定义 Agent 和自定义 Tool，不只是用框架的默认配置
- 理解多 agent 协作的模式和它的成本
