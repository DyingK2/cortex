"""
实验 01 — 最小 Agent Loop

把 Phase 4 的线性工具调用代码变成 while 循环。
核心区别：Phase 4 里你硬编码了"调一次工具，然后结束"，
这里模型自己决定调几次工具、什么时候结束。

提供两个工具：get_weather 和 get_time，让模型自己决定调用策略。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- while 循环的结构：检查 finish_reason，决定是否继续
- 模型可能一次调多个工具（parallel tool calls），也可能分多轮调
- 每轮循环 messages 列表在增长——打印出来看
- 对比 Phase 4 的线性代码：逻辑上从"你控制流程"变成了"模型控制流程"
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
MAX_ITERATIONS = 10  # 安全阀：防止无限循环

# ── 工具定义 ─────────────────────────────────────────────
TOOLS = [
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
                        "description": "城市名称，如 'Beijing'",
                    }
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "获取指定城市的当前时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如 'Beijing'",
                    }
                },
                "required": ["city"],
            },
        },
    },
]


# ── 工具实现（模拟） ────────────────────────────────────────
def get_weather(city):
    data = {
        "Beijing": {"temperature": 22, "condition": "晴", "humidity": 35},
        "Shanghai": {"temperature": 26, "condition": "多云", "humidity": 72},
        "Tokyo": {"temperature": 18, "condition": "小雨", "humidity": 85},
    }
    return data.get(city, {"temperature": 20, "condition": "未知", "humidity": 50})


def get_time(city):
    data = {
        "Beijing": "14:30 CST",
        "Shanghai": "14:30 CST",
        "Tokyo": "15:30 JST",
    }
    return {"city": city, "time": data.get(city, "未知")}


TOOL_REGISTRY = {
    "get_weather": get_weather,
    "get_time": get_time,
}


# ── API 调用 ─────────────────────────────────────────────
def chat(messages, tools=None):
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": "deepseek-chat",
            "messages": messages,
            **({"tools": tools} if tools else {}),
        },
        timeout=30,
    )
    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        sys.exit(1)
    return response.json()


# ── Agent Loop ───────────────────────────────────────────
def run_agent(user_message):
    """
    最小 agent loop。
    对比 Phase 4 的线性代码——那里你写了 4 步固定流程，
    这里只有一个 while 循环，步数由模型决定。
    """
    messages = [{"role": "user", "content": user_message}]

    print("=" * 60)
    print(f"用户任务: {user_message}")
    print(f"可用工具: {list(TOOL_REGISTRY.keys())}")
    print(f"最大迭代: {MAX_ITERATIONS}")
    print("=" * 60)

    iteration = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1
        print(f"\n── 第 {iteration} 轮 ──")

        # 调用 LLM
        data = chat(messages, tools=TOOLS)
        choice = data["choices"][0]
        assistant_msg = choice["message"]
        finish_reason = choice["finish_reason"]

        # 把 assistant 回复加入历史
        messages.append(assistant_msg)

        print(f"finish_reason: {finish_reason}")

        # ── 检查是否完成 ──
        if finish_reason == "stop":
            print(f"\n模型最终回答:\n{assistant_msg['content']}")
            break

        if finish_reason == "length":
            print("\n⚠ 被截断了（token 用完），这不是正常结束。")
            break

        # ── 执行工具调用 ──
        tool_calls = assistant_msg.get("tool_calls", [])
        print(f"工具调用: {len(tool_calls)} 个")

        for tc in tool_calls:
            func_name = tc["function"]["name"]
            func_args = json.loads(tc["function"]["arguments"])

            print(f"  → {func_name}({func_args})")

            # 执行工具
            if func_name in TOOL_REGISTRY:
                result = TOOL_REGISTRY[func_name](**func_args)
            else:
                result = {"error": f"未知工具: {func_name}"}

            print(f"    结果: {result}")

            # 结果传回
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": json.dumps(result, ensure_ascii=False),
            })
    else:
        print(f"\n⚠ 达到最大迭代次数 ({MAX_ITERATIONS})，强制停止。")

    # ── 统计 ──
    print(f"\n── 统计 ──")
    print(f"总迭代次数:   {iteration}")
    print(f"消息列表长度: {len(messages)}")
    role_counts = {}
    for m in messages:
        r = m["role"]
        role_counts[r] = role_counts.get(r, 0) + 1
    print(f"消息角色分布: {role_counts}")


def main():
    # 场景 1：简单问题，可能一次就完成
    print("\n" + "█" * 60)
    print("场景 1：简单问题")
    print("█" * 60)
    run_agent("北京现在天气怎么样？")

    # 场景 2：需要多个信息，模型可能调多个工具
    print("\n\n" + "█" * 60)
    print("场景 2：需要多个工具的问题")
    print("█" * 60)
    run_agent("我要去东京出差，帮我查一下东京现在几点了，天气怎么样？再帮我对比一下北京的天气。")


if __name__ == "__main__":
    main()
