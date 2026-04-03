"""
实验 04 — 上下文增长观测

专门观察 agent loop 中 token 用量如何随迭代次数增长。
每轮打印 prompt_tokens 和 completion_tokens，最后画一个 ASCII 图表。

这不是一个功能实验，而是一个"成本意识"实验：
理解为什么 agent 任务比单次对话贵得多，为什么真实 agent 系统都在想办法压缩上下文。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- prompt_tokens 每轮增长多少？增长是线性还是加速的？
- 工具定义占了多少 prompt tokens？（第一轮的 prompt_tokens 很大一部分是工具定义）
- completion_tokens 相对稳定还是波动大？
- 如果任务需要 10+ 轮，token 总量会达到什么量级？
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
MAX_ITERATIONS = 15

# ── 用一组工具来制造足够多的交互轮次 ─────────────────────
# 模拟一个"知识库"，模型需要多次查询才能回答复杂问题

KB = {
    "python": {
        "creator": "Guido van Rossum",
        "year": 1991,
        "typing": "dynamic",
        "paradigm": "multi-paradigm",
    },
    "rust": {
        "creator": "Graydon Hoare",
        "year": 2010,
        "typing": "static",
        "paradigm": "multi-paradigm",
    },
    "javascript": {
        "creator": "Brendan Eich",
        "year": 1995,
        "typing": "dynamic",
        "paradigm": "multi-paradigm",
    },
    "go": {
        "creator": "Rob Pike, Ken Thompson, Robert Griesemer",
        "year": 2009,
        "typing": "static",
        "paradigm": "concurrent, imperative",
    },
    "typescript": {
        "creator": "Anders Hejlsberg",
        "year": 2012,
        "typing": "static",
        "paradigm": "multi-paradigm",
    },
}

POPULARITY = {
    "python": {"rank": 1, "market_share": "28%", "trend": "上升"},
    "javascript": {"rank": 2, "market_share": "22%", "trend": "稳定"},
    "typescript": {"rank": 3, "market_share": "12%", "trend": "快速上升"},
    "go": {"rank": 7, "market_share": "4%", "trend": "稳定"},
    "rust": {"rank": 14, "market_share": "2%", "trend": "上升"},
}


def lookup_language(name):
    """查询编程语言的基本信息"""
    name = name.lower()
    if name not in KB:
        return {"error": f"未收录语言: {name}", "available": list(KB.keys())}
    return {"language": name, **KB[name]}


def get_popularity(name):
    """查询编程语言的流行度排名"""
    name = name.lower()
    if name not in POPULARITY:
        return {"error": f"无流行度数据: {name}"}
    return {"language": name, **POPULARITY[name]}


def compare_languages(lang1, lang2, aspect):
    """对比两种语言的某个方面"""
    lang1, lang2 = lang1.lower(), lang2.lower()
    if lang1 not in KB:
        return {"error": f"未收录: {lang1}"}
    if lang2 not in KB:
        return {"error": f"未收录: {lang2}"}
    if aspect not in ("typing", "year", "paradigm"):
        return {"error": f"不支持的对比维度: {aspect}，支持: typing, year, paradigm"}
    return {
        lang1: KB[lang1][aspect],
        lang2: KB[lang2][aspect],
        "aspect": aspect,
    }


TOOL_REGISTRY = {
    "lookup_language": lookup_language,
    "get_popularity": get_popularity,
    "compare_languages": compare_languages,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_language",
            "description": "查询一种编程语言的基本信息（创造者、年份、类型系统、范式）",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "语言名称，如 'Python'"}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_popularity",
            "description": "查询编程语言的当前流行度排名和市场份额",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "语言名称"}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_languages",
            "description": "对比两种语言在某个维度上的差异（typing/year/paradigm）",
            "parameters": {
                "type": "object",
                "properties": {
                    "lang1": {"type": "string", "description": "第一种语言"},
                    "lang2": {"type": "string", "description": "第二种语言"},
                    "aspect": {
                        "type": "string",
                        "description": "对比维度：typing（类型系统）、year（诞生年份）、paradigm（编程范式）",
                    },
                },
                "required": ["lang1", "lang2", "aspect"],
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


# ── Agent Loop（带 token 追踪） ──────────────────────────
def run_agent(user_message):
    messages = [{"role": "user", "content": user_message}]

    print("=" * 60)
    print(f"任务: {user_message}")
    print("=" * 60)

    # 记录每轮的 token 用量
    token_log = []

    iteration = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1

        data = chat(messages, tools=TOOLS)
        choice = data["choices"][0]
        assistant_msg = choice["message"]
        finish_reason = choice["finish_reason"]
        usage = data["usage"]

        # 记录 token 用量
        token_log.append({
            "iteration": iteration,
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "total_tokens": usage["total_tokens"],
        })

        print(f"\n第 {iteration} 轮 | "
              f"prompt: {usage['prompt_tokens']:>5} | "
              f"completion: {usage['completion_tokens']:>4} | "
              f"total: {usage['total_tokens']:>5} | "
              f"finish: {finish_reason}")

        messages.append(assistant_msg)

        if finish_reason == "stop":
            print(f"\n最终回答:\n{assistant_msg['content'][:300]}...")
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

            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": json.dumps(result, ensure_ascii=False),
            })
    else:
        print(f"\n⚠ 达到最大迭代次数。")

    # ── Token 用量分析 ────────────────────────────────────
    print("\n" + "=" * 60)
    print("Token 用量分析")
    print("=" * 60)

    # 表格
    print(f"\n{'轮次':>4} | {'Prompt':>7} | {'Completion':>10} | {'Total':>7} | {'Prompt 增长':>10}")
    print("-" * 55)
    for i, log in enumerate(token_log):
        growth = ""
        if i > 0:
            diff = log["prompt_tokens"] - token_log[i - 1]["prompt_tokens"]
            growth = f"+{diff}"
        print(f"{log['iteration']:>4} | {log['prompt_tokens']:>7} | "
              f"{log['completion_tokens']:>10} | {log['total_tokens']:>7} | {growth:>10}")

    # 总计
    total_prompt = sum(l["prompt_tokens"] for l in token_log)
    total_completion = sum(l["completion_tokens"] for l in token_log)
    total_all = sum(l["total_tokens"] for l in token_log)
    print("-" * 55)
    print(f"{'合计':>4} | {total_prompt:>7} | {total_completion:>10} | {total_all:>7}")

    # ASCII 柱状图：prompt tokens 增长
    print("\nPrompt tokens 每轮增长（直观感受累积效应）:")
    max_prompt = max(l["prompt_tokens"] for l in token_log)
    bar_width = 40
    for log in token_log:
        bar_len = int(log["prompt_tokens"] / max_prompt * bar_width)
        bar = "█" * bar_len
        print(f"  第{log['iteration']:>2}轮 |{bar} {log['prompt_tokens']}")

    # 对比：如果是单次调用
    single_call_tokens = token_log[0]["total_tokens"] if token_log else 0
    print(f"\n对比:")
    print(f"  如果只是单次 API 调用: ~{single_call_tokens} tokens")
    print(f"  Agent loop 实际消耗:    {total_all} tokens")
    if single_call_tokens > 0:
        print(f"  倍数:                   {total_all / single_call_tokens:.1f}x")


def main():
    # 一个需要多次查询的复杂问题
    run_agent(
        "帮我做一份编程语言对比报告：对比 Python、Rust、Go 和 TypeScript。"
        "我需要知道每种语言的基本信息、流行度排名，"
        "以及 Python vs Rust、Go vs TypeScript 在类型系统上的区别。"
    )


if __name__ == "__main__":
    main()
