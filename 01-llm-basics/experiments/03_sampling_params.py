"""
实验 03 — Sampling 参数实验

同一个 prompt，用不同的 temperature 和 top_p 多次调用，
对比输出差异，建立对这些参数的体感。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- temperature=0 时，多次调用输出是否完全一样？
- temperature 从 0.5 → 1.0 → 1.5，输出怎么变化？
- top_p=0.1 vs top_p=0.9，输出有什么不同？
- 什么组合适合「精确任务」，什么适合「创意任务」？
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


def call_llm(prompt: str, temperature: float = 1.0, top_p: float = 1.0) -> str:
    """发送一次 API 调用，返回模型回答。"""
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": 100,
        },
        timeout=30,
    )

    if response.status_code != 200:
        return f"[错误 {response.status_code}: {response.text}]"

    return response.json()["choices"][0]["message"]["content"]


def experiment(title: str, prompt: str, configs: list[dict], repeat: int = 1) -> None:
    """对同一个 prompt 用不同参数调用，打印对比结果。"""
    print("=" * 60)
    print(title)
    print(f"Prompt: {prompt!r}")
    print("=" * 60)

    for config in configs:
        temp = config.get("temperature", 1.0)
        top_p = config.get("top_p", 1.0)
        label = config.get("label", f"temp={temp}, top_p={top_p}")

        print(f"\n--- {label} ---")
        for i in range(repeat):
            result = call_llm(prompt, temperature=temp, top_p=top_p)
            prefix = f"  [{i+1}] " if repeat > 1 else "  "
            print(f"{prefix}{result}")

    print()


def main():
    # ── 实验 1：Temperature 对比 ─────────────────────────
    experiment(
        title="实验 1：Temperature 对确定性的影响",
        prompt="用一个词形容太阳。",
        configs=[
            {"temperature": 0, "label": "temperature=0 (贪心)"},
            {"temperature": 0, "label": "temperature=0 (再来一次，应该一样)"},
            {"temperature": 0.5, "label": "temperature=0.5"},
            {"temperature": 1.0, "label": "temperature=1.0"},
            {"temperature": 1.5, "label": "temperature=1.5 (高随机)"},
        ],
    )

    # ── 实验 2：同一 Temperature 多次调用 ────────────────
    experiment(
        title="实验 2：temperature=1.0，同一 prompt 调 5 次",
        prompt="随机说一种动物。",
        configs=[
            {"temperature": 1.0, "label": "temperature=1.0 × 5"},
        ],
        repeat=5,
    )

    # ── 实验 3：Top-p 对比 ───────────────────────────────
    experiment(
        title="实验 3：Top-p 的影响",
        prompt="写一句关于编程的格言。",
        configs=[
            {"temperature": 1.0, "top_p": 0.1, "label": "top_p=0.1 (极保守)"},
            {"temperature": 1.0, "top_p": 0.5, "label": "top_p=0.5"},
            {"temperature": 1.0, "top_p": 0.9, "label": "top_p=0.9"},
            {"temperature": 1.0, "top_p": 1.0, "label": "top_p=1.0 (不限制)"},
        ],
    )

    # ── 实验 4：实际场景推荐参数 ─────────────────────────
    experiment(
        title="实验 4：不同场景的推荐参数",
        prompt="把以下 Python 代码翻译成 JavaScript：print('hello')",
        configs=[
            {"temperature": 0, "label": "代码翻译 → temp=0 (推荐：精确任务)"},
            {"temperature": 1.0, "label": "代码翻译 → temp=1.0 (不推荐：太随机)"},
        ],
    )

    experiment(
        title="实验 4b：创意任务",
        prompt="用一句话描述一个赛博朋克世界的早晨。",
        configs=[
            {"temperature": 0, "label": "创意写作 → temp=0 (不推荐：太死板)"},
            {"temperature": 0.8, "label": "创意写作 → temp=0.8 (推荐：有创造力但连贯)"},
        ],
    )

    # ── 总结 ─────────────────────────────────────────────
    print("=" * 60)
    print("参数选择经验法则")
    print("=" * 60)
    print("""
  场景                  temperature    top_p
  ─────────────────────────────────────────
  代码生成/翻译          0             1.0
  事实问答               0 ~ 0.3       1.0
  日常对话               0.7           1.0
  创意写作               0.8 ~ 1.0     1.0
  头脑风暴               1.0 ~ 1.2     1.0

  注意：一般只调 temperature 或 top_p 其中一个，不同时调两个。
  OpenAI 文档建议：调了 temperature 就让 top_p=1，反之亦然。
""")


if __name__ == "__main__":
    main()
