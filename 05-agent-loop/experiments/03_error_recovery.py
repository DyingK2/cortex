"""
实验 03 — 错误恢复：模型能自己处理工具失败吗？

故意让某些工具调用失败，观察模型是否能：
- 理解错误信息
- 调整策略（换个参数重试，或者换个工具）
- 最终还是完成任务

这个实验展示了 agent 的一个关键能力：不需要你写 if-else 来处理每种错误，
模型自己就能做出判断。但这也有局限——观察模型什么时候能恢复，什么时候会卡住。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 模型收到错误信息后的反应：重试？换策略？直接告诉用户？
- 把错误原样传回 vs 你的代码吞掉错误，效果有什么不同
- 模型的"恢复能力"不是 100% 的——有时候它会陷入重复错误的循环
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
MAX_ITERATIONS = 10

# ── 模拟一个会出错的文件系统 ──────────────────────────────
FILES = {
    "/data/report_2024.csv": "月份,销售额\n1月,120000\n2月,135000\n3月,98000",
    "/data/report_2025.csv": "月份,销售额\n1月,150000\n2月,162000\n3月,145000",
    "/data/README.md": "数据说明：report_YYYY.csv 包含每月销售数据",
}


def list_files(directory):
    """列出指定目录下的文件"""
    matches = [f for f in FILES if f.startswith(directory)]
    if not matches:
        return {"error": f"目录 '{directory}' 不存在或为空"}
    return {"files": matches}


def read_file(path):
    """读取文件内容"""
    if path not in FILES:
        # 关键：返回有用的错误信息，而不是空结果
        # 这给了模型足够的信息来调整策略
        available = list(FILES.keys())
        return {
            "error": f"文件 '{path}' 不存在",
            "hint": f"可用文件: {available}",
        }
    return {"path": path, "content": FILES[path]}


def calculate(expression):
    """计算数学表达式（故意限制：只支持简单运算）"""
    # 安全限制：只允许数字和基本运算符
    allowed = set("0123456789+-*/.(） ),%")
    if not all(c in allowed or c.isspace() for c in expression):
        return {"error": f"不支持的表达式: '{expression}'，只支持基本四则运算"}
    try:
        result = eval(expression)  # 实验代码，生产环境不要用 eval
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": f"计算错误: {str(e)}"}


TOOL_REGISTRY = {
    "list_files": list_files,
    "read_file": read_file,
    "calculate": calculate,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出指定目录下的文件路径",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "目录路径，如 '/data'",
                    }
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取指定路径的文件内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件的完整路径",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式，支持加减乘除",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如 '(120000 + 135000) / 2'",
                    }
                },
                "required": ["expression"],
            },
        },
    },
]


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
    messages = [{"role": "user", "content": user_message}]

    print("=" * 60)
    print(f"任务: {user_message}")
    print("=" * 60)

    iteration = 0
    error_count = 0

    while iteration < MAX_ITERATIONS:
        iteration += 1
        print(f"\n── 第 {iteration} 轮 ──")

        data = chat(messages, tools=TOOLS)
        choice = data["choices"][0]
        assistant_msg = choice["message"]
        finish_reason = choice["finish_reason"]

        messages.append(assistant_msg)

        if assistant_msg.get("content"):
            print(f"模型思考: {assistant_msg['content'][:200]}")

        if finish_reason == "stop":
            print(f"\n{'─' * 40}")
            print(f"最终回答:\n{assistant_msg['content']}")
            break

        if finish_reason == "length":
            print("\n⚠ Token 用完。")
            break

        tool_calls = assistant_msg.get("tool_calls", [])

        for tc in tool_calls:
            func_name = tc["function"]["name"]
            func_args = json.loads(tc["function"]["arguments"])

            print(f"  → {func_name}({json.dumps(func_args, ensure_ascii=False)})")

            if func_name in TOOL_REGISTRY:
                result = TOOL_REGISTRY[func_name](**func_args)
            else:
                result = {"error": f"未知工具: {func_name}"}

            # 检查是否出错
            is_error = "error" in result if isinstance(result, dict) else False
            if is_error:
                error_count += 1
                print(f"    ✗ 错误: {result['error']}")
                if "hint" in result:
                    print(f"    提示: {result['hint']}")
            else:
                print(f"    ✓ {json.dumps(result, ensure_ascii=False)[:120]}")

            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": json.dumps(result, ensure_ascii=False),
            })
    else:
        print(f"\n⚠ 达到最大迭代次数 ({MAX_ITERATIONS})。")

    print(f"\n── 统计 ──")
    print(f"总迭代: {iteration} | 工具错误: {error_count} | 消息数: {len(messages)}")


def main():
    # 场景 1：模型一开始可能猜错文件路径，需要先 list 再 read
    print("\n" + "█" * 60)
    print("场景 1：模型需要先探索再行动")
    print("█" * 60)
    print("（模型不知道文件叫什么，可能先猜错路径，然后通过错误信息调整）")
    run_agent("帮我对比 2024 年和 2025 年 1 月的销售数据，增长了多少百分比？")

    # 场景 2：故意用一个会触发错误的任务
    print("\n\n" + "█" * 60)
    print("场景 2：不存在的数据")
    print("█" * 60)
    print("（没有 2023 年的数据，模型需要发现这个事实并告诉用户）")
    run_agent("帮我读取 2023 年的销售报告，总结一下全年趋势。")


if __name__ == "__main__":
    main()
