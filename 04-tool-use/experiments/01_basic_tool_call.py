"""
实验 01 — 基础 Tool Call：完整走一遍工具调用流程

用 raw HTTP 调 DeepSeek API，不用任何 SDK，完整展示 tool use 的四步流转：
  1. 定义工具 + 发送用户问题
  2. 模型返回 tool_calls（"我想调这个工具"）
  3. 你执行工具，把结果传回去
  4. 模型基于工具结果生成最终回答

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 模型的第一次响应里没有 content，只有 tool_calls — 它在"请求"调工具，不是在回答
- tool_calls 里的 arguments 是 JSON 字符串，不是 dict — 需要你自己 json.loads
- finish_reason 是 "tool_calls" 而不是 "stop" — 表示模型还没说完，等你提供工具结果
- 第二次请求时 messages 里包含完整对话历史：user → assistant(tool_call) → tool(result)
- 第二次响应才是最终回答，finish_reason 变回 "stop"
"""

import json
import os
import sys

import requests

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("错误：请设置环境变量 DEEPSEEK_API_KEY")
    print("  export DEEPSEEK_API_KEY='your-key-here'")
    sys.exit(1)

BASE_URL = "https://api.deepseek.com/v1"

# ── 工具定义 ─────────────────────────────────────────────
# 这就是你告诉模型"你有什么工具可用"的方式
# 模型不知道工具的实现，它只看到这个 JSON Schema 描述

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息，包括温度、天气状况和湿度",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如 'Beijing', 'Shanghai'",
                    }
                },
                "required": ["city"],
            },
        },
    }
]


def fake_get_weather(city: str) -> dict:
    """
    模拟天气 API。真实场景中这里会调外部天气服务。
    重点不是天气数据真不真，而是看模型怎么使用工具返回的结果。
    """
    weather_data = {
        "Beijing": {"temperature": 22, "condition": "晴", "humidity": 35},
        "Shanghai": {"temperature": 26, "condition": "多云", "humidity": 72},
        "Guangzhou": {"temperature": 30, "condition": "雷阵雨", "humidity": 88},
    }
    if city in weather_data:
        return {"city": city, **weather_data[city]}
    return {"city": city, "temperature": 20, "condition": "未知", "humidity": 50}


def chat(messages, tools=None):
    """发送 chat completion 请求，返回响应 JSON。"""
    url = f"{BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }
    payload = {
        "model": "deepseek-chat",
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools

    response = requests.post(url, headers=headers, json=payload, timeout=30)
    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        sys.exit(1)
    return response.json()


def main():
    # ════════════════════════════════════════════════════════
    # 第一步：发送用户问题 + 工具定义
    # ════════════════════════════════════════════════════════
    print("=" * 60)
    print("第一步：发送用户问题 + 工具定义")
    print("=" * 60)

    messages = [
        {"role": "user", "content": "北京今天天气怎么样？"}
    ]

    print(f"用户问题: {messages[0]['content']}")
    print(f"可用工具: {[t['function']['name'] for t in TOOLS]}")
    print()
    print("发送请求中...")

    data = chat(messages, tools=TOOLS)

    # ════════════════════════════════════════════════════════
    # 第二步：解析模型的 tool call 请求
    # ════════════════════════════════════════════════════════
    print()
    print("=" * 60)
    print("第二步：模型返回 tool_calls")
    print("=" * 60)

    assistant_message = data["choices"][0]["message"]
    print("模型响应（完整）:")
    print(json.dumps(assistant_message, indent=2, ensure_ascii=False))
    print()

    # 关键观察点
    content = assistant_message.get("content")
    tool_calls = assistant_message.get("tool_calls")

    print("── 关键观察 ──")
    print(f"content:       {repr(content)}")
    print(f"  → 注意：content 是空的！模型没有直接回答，它选择了调工具。")
    print(f"tool_calls:    {len(tool_calls)} 个调用")
    print(f"finish_reason: {data['choices'][0]['finish_reason']}")
    print(f"  → 不是 'stop'，而是 'tool_calls' — 模型在等你提供工具结果。")
    print()

    # 解析每个 tool call
    for i, tc in enumerate(tool_calls):
        func_name = tc["function"]["name"]
        func_args_str = tc["function"]["arguments"]
        func_args = json.loads(func_args_str)  # 注意：arguments 是字符串，要手动解析
        tc_id = tc["id"]

        print(f"Tool call #{i}:")
        print(f"  id:        {tc_id}")
        print(f"  函数名:     {func_name}")
        print(f"  参数(原始): {repr(func_args_str)}  ← 这是字符串！")
        print(f"  参数(解析): {func_args}  ← json.loads 之后才是 dict")

    # ════════════════════════════════════════════════════════
    # 第三步：执行工具 + 把结果传回
    # ════════════════════════════════════════════════════════
    print()
    print("=" * 60)
    print("第三步：执行工具，结果传回模型")
    print("=" * 60)

    # 先把 assistant 的 tool_calls 消息原样加入对话历史
    messages.append(assistant_message)

    # 执行每个 tool call，把结果加入对话历史
    for tc in tool_calls:
        func_name = tc["function"]["name"]
        func_args = json.loads(tc["function"]["arguments"])
        tc_id = tc["id"]

        # 执行工具
        if func_name == "get_weather":
            result = fake_get_weather(**func_args)
        else:
            result = {"error": f"未知工具: {func_name}"}

        print(f"执行 {func_name}({func_args}) → {result}")

        # 工具结果作为 tool 角色的消息传回
        # tool_call_id 必须和 assistant 的 tool_calls 里的 id 对应
        tool_message = {
            "role": "tool",
            "tool_call_id": tc_id,
            "content": json.dumps(result, ensure_ascii=False),
        }
        messages.append(tool_message)

    print()
    print("当前对话历史（4 条消息）:")
    for i, msg in enumerate(messages):
        role = msg["role"]
        if role == "user":
            print(f"  [{i}] user:      {msg['content']}")
        elif role == "assistant":
            names = [tc["function"]["name"] for tc in msg.get("tool_calls", [])]
            print(f"  [{i}] assistant:  → tool_calls: {names}")
        elif role == "tool":
            print(f"  [{i}] tool:      (id={msg['tool_call_id'][:12]}...) {msg['content']}")

    # ════════════════════════════════════════════════════════
    # 第四步：模型基于工具结果生成最终回答
    # ════════════════════════════════════════════════════════
    print()
    print("=" * 60)
    print("第四步：模型生成最终回答")
    print("=" * 60)
    print()
    print("发送请求中（带完整对话历史）...")

    data2 = chat(messages, tools=TOOLS)

    final_message = data2["choices"][0]["message"]
    print()
    print(f"最终回答:      {final_message['content']}")
    print(f"finish_reason: {data2['choices'][0]['finish_reason']}")
    print(f"  → 现在是 'stop' — 模型完成了回答。")

    # ════════════════════════════════════════════════════════
    # 总结：完整流程回顾
    # ════════════════════════════════════════════════════════
    print()
    print("=" * 60)
    print("完整流程回顾")
    print("=" * 60)
    print()
    print("  用户提问 ──→ API 请求 #1（带 tools 定义）")
    print("       │")
    print("       ↓")
    print("  模型返回 tool_calls（不是直接回答）")
    print("       │")
    print("       ↓")
    print("  你的代码执行工具（模型不参与这一步！）")
    print("       │")
    print("       ↓")
    print("  把工具结果 + 对话历史 ──→ API 请求 #2")
    print("       │")
    print("       ↓")
    print("  模型基于工具结果生成最终回答")
    print()
    print("关键：一次完整的 tool use 需要至少 2 次 API 调用。")
    print("模型只是'说'它想调工具，真正执行的是你的代码。")

    # ── Token 用量 ───────────────────────────────────────
    print()
    usage1 = data["usage"]
    usage2 = data2["usage"]
    print("Token 用量:")
    print(f"  第一次调用: prompt={usage1['prompt_tokens']}, "
          f"completion={usage1['completion_tokens']}, "
          f"total={usage1['total_tokens']}")
    print(f"  第二次调用: prompt={usage2['prompt_tokens']}, "
          f"completion={usage2['completion_tokens']}, "
          f"total={usage2['total_tokens']}")
    print(f"  合计:       {usage1['total_tokens'] + usage2['total_tokens']} tokens")
    print()
    print("思考：第二次调用的 prompt_tokens 比第一次多很多，")
    print("因为它包含了完整的对话历史（含工具定义 + tool call + tool result）。")
    print("Tool use 会显著增加 token 消耗——这是用能力换成本。")


if __name__ == "__main__":
    main()
