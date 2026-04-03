"""
实验 01 — 基础推理观测

用 deepseek-reasoner 调一次 API，观察响应中的 reasoning_content。
这是你第一次看到模型的"思考过程"——它在给出最终答案之前，先在内部进行推理。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- reasoning_content 和 content 是分开的两个字段
- reasoning_content 通常比 content 长很多（模型"想"的比"说"的多）
- usage 里的 reasoning_tokens 数量——感受额外计算的规模
- 对比 Phase 3 的 CoT prompt：那个是你要求模型"说出来"，这个是模型自己"想"的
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


def call_reasoner(prompt):
    """调用 deepseek-reasoner，返回完整响应。"""
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": "deepseek-reasoner",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=120,  # reasoner 比 chat 慢很多，需要更长超时
    )
    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        sys.exit(1)
    return response.json()


def display_result(data, label=""):
    """展示推理结果的各个部分。"""
    if label:
        print(f"\n{'=' * 60}")
        print(f"  {label}")
        print(f"{'=' * 60}")

    message = data["choices"][0]["message"]
    usage = data["usage"]

    # ── 推理过程 ──
    reasoning = message.get("reasoning_content", "")
    if reasoning:
        print(f"\n── 推理过程 (reasoning_content) ──")
        print(reasoning)
    else:
        print("\n── 推理过程：无 ──")

    # ── 最终回答 ──
    print(f"\n── 最终回答 (content) ──")
    print(message.get("content", ""))

    # ── Token 统计 ──
    print(f"\n── Token 统计 ──")
    print(f"  prompt_tokens:    {usage.get('prompt_tokens', '?')}")
    reasoning_tokens = usage.get("completion_tokens_details", {}).get(
        "reasoning_tokens", usage.get("reasoning_tokens", "?")
    )
    print(f"  reasoning_tokens: {reasoning_tokens}")
    print(f"  completion_tokens: {usage.get('completion_tokens', '?')}")
    total = usage.get("total_tokens", "?")
    print(f"  total_tokens:     {total}")

    # 计算推理 token 占比
    if isinstance(reasoning_tokens, int) and isinstance(
        usage.get("completion_tokens"), int
    ):
        ratio = reasoning_tokens / usage["completion_tokens"] * 100
        print(f"  推理 token 占输出的: {ratio:.1f}%")


def main():
    # ── 一个需要多步推理的数学问题 ──
    problem = (
        "一个水池有两个进水管和一个出水管。"
        "A 管单独注满需要 6 小时，B 管单独注满需要 8 小时，"
        "出水管单独放完需要 12 小时。"
        "如果三管同时打开，多少小时能注满水池？"
    )

    print("问题：")
    print(problem)
    print("\n正在调用 deepseek-reasoner，等待模型推理……")
    print("（reasoner 比 chat 慢，因为它在'想'——这正是我们要观察的）")

    data = call_reasoner(problem)
    display_result(data, "数学推理")


if __name__ == "__main__":
    main()
