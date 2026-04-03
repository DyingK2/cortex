"""
实验 04 — Streaming 推理

用 streaming 模式调用 deepseek-reasoner，实时观察 thinking tokens 的流出。
这是理解 extended thinking 最直观的方式——你能看到模型"想"的过程。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 推理阶段和回答阶段的切换点：reasoning_content 流完后才开始流 content
- 推理阶段的速度 vs 回答阶段的速度（可能不同）
- 推理过程的"思路"：模型是线性推理还是会来回修正？
- 体验差异：相比非 streaming，你能更早知道模型在"做什么"
"""

import json
import os
import sys
import time

import requests

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("错误：请设置环境变量 DEEPSEEK_API_KEY")
    print("  export DEEPSEEK_API_KEY='your-key-here'")
    sys.exit(1)

BASE_URL = "https://api.deepseek.com/v1"


def stream_reasoner(prompt):
    """Streaming 调用 deepseek-reasoner，实时打印推理和回答。"""
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": "deepseek-reasoner",
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
        },
        timeout=180,
        stream=True,
    )

    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        sys.exit(1)

    phase = None  # "thinking" or "answering"
    reasoning_chars = 0
    content_chars = 0
    start_time = time.time()
    thinking_start = None
    answering_start = None

    for line in response.iter_lines():
        if not line:
            continue

        line_str = line.decode("utf-8")
        if not line_str.startswith("data: "):
            continue

        data_str = line_str[6:]  # 去掉 "data: " 前缀
        if data_str == "[DONE]":
            break

        try:
            chunk = json.loads(data_str)
        except json.JSONDecodeError:
            continue

        delta = chunk["choices"][0].get("delta", {})

        # ── 推理阶段 ──
        reasoning_chunk = delta.get("reasoning_content")
        if reasoning_chunk:
            if phase != "thinking":
                phase = "thinking"
                thinking_start = time.time()
                print("\n🧠 推理开始")
                print("─" * 40)
            print(reasoning_chunk, end="", flush=True)
            reasoning_chars += len(reasoning_chunk)

        # ── 回答阶段 ──
        content_chunk = delta.get("content")
        if content_chunk:
            if phase != "answering":
                phase = "answering"
                answering_start = time.time()
                thinking_elapsed = (
                    answering_start - thinking_start if thinking_start else 0
                )
                print(f"\n\n💬 回答开始（推理耗时 {thinking_elapsed:.1f}s）")
                print("─" * 40)
            print(content_chunk, end="", flush=True)
            content_chars += len(content_chunk)

    # ── 统计 ──
    total_time = time.time() - start_time
    print(f"\n\n{'=' * 40}")
    print(f"总耗时: {total_time:.1f}s")
    if thinking_start and answering_start:
        print(f"  推理阶段: {answering_start - thinking_start:.1f}s")
        print(f"  回答阶段: {time.time() - answering_start:.1f}s")
    print(f"推理字符数: {reasoning_chars}")
    print(f"回答字符数: {content_chars}")
    if reasoning_chars + content_chars > 0:
        print(f"推理占比: {reasoning_chars / (reasoning_chars + content_chars) * 100:.0f}%（按字符）")


def main():
    problem = (
        "小明有一些糖果。他把糖果的一半加一个给了小红，"
        "又把剩下的一半加一个给了小李，"
        "最后又把剩下的一半加一个给了小张，"
        "这时他还剩 1 个糖果。"
        "小明原来有多少个糖果？"
    )

    print("问题：")
    print(problem)
    print(f"\n正在 streaming 调用 deepseek-reasoner……")
    print("（注意观察：先流出推理过程，再流出最终回答）")

    stream_reasoner(problem)


if __name__ == "__main__":
    main()
