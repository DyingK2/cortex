"""
实验 02 — 推理 vs 直答对比

同一个问题分别发给 deepseek-chat 和 deepseek-reasoner，对比：
- 回答的正确性
- Token 用量的差异
- 响应时间的差异

用几个不同难度的问题来测试，建立直觉：什么时候值得用 reasoner。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 简单问题：两个模型可能都对，但 reasoner 慢得多——不值得
- 中等问题：chat 可能出错，reasoner 大概率对
- 难题：chat 几乎必错，reasoner 有机会对——这才是 reasoning 的价值
- 看 token 用量的数量级差异：reasoner 可能是 chat 的 10-50 倍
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


def call_model(model, prompt):
    """调用指定模型，返回 (响应数据, 耗时秒数)。"""
    start = time.time()
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=120,
    )
    elapsed = time.time() - start

    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        return None, elapsed

    return response.json(), elapsed


# ── 测试问题 ────────────────────────────────────────────────
PROBLEMS = [
    {
        "label": "简单 — 基础算术",
        "question": "123 × 456 等于多少？",
        "answer": "56088",
        "difficulty": "低",
    },
    {
        "label": "中等 — 逻辑推理",
        "question": (
            "有 5 个人排成一排。已知：\n"
            "- 小明不在最左边也不在最右边\n"
            "- 小红在小明的右边\n"
            "- 小李紧挨着小明\n"
            "- 小张在最左边\n"
            "- 小王不紧挨着小红\n"
            "请给出一个满足所有条件的排列。"
        ),
        "answer": "（多个合法答案，看推理过程是否正确）",
        "difficulty": "中",
    },
    {
        "label": "较难 — 概率推理",
        "question": (
            "三个箱子，其中一个里面有奖品。你选了箱子 A。"
            "主持人打开了箱子 C（空的），然后问你要不要换到箱子 B。"
            "换的话赢的概率是多少？不换呢？请用数学推理解释。"
        ),
        "answer": "换：2/3，不换：1/3（蒙提霍尔问题）",
        "difficulty": "中高",
    },
]


def extract_info(data, model):
    """从 API 响应中提取关键信息。"""
    if data is None:
        return {"content": "（请求失败）", "tokens": "?"}

    message = data["choices"][0]["message"]
    usage = data["usage"]

    result = {
        "content": message.get("content", ""),
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
    }

    # reasoner 特有的字段
    if model == "deepseek-reasoner":
        result["reasoning_content"] = message.get("reasoning_content", "")
        result["reasoning_tokens"] = usage.get(
            "completion_tokens_details", {}
        ).get("reasoning_tokens", usage.get("reasoning_tokens", 0))

    return result


def main():
    for problem in PROBLEMS:
        print("\n" + "█" * 60)
        print(f"  {problem['label']}（难度：{problem['difficulty']}）")
        print("█" * 60)
        print(f"\n问题：{problem['question']}")
        print(f"参考答案：{problem['answer']}")

        # ── 调用 chat model ──
        print(f"\n── deepseek-chat ──")
        print("调用中……")
        chat_data, chat_time = call_model("deepseek-chat", problem["question"])
        chat_info = extract_info(chat_data, "deepseek-chat")

        print(f"耗时: {chat_time:.1f}s")
        print(f"回答: {chat_info['content'][:300]}{'…' if len(chat_info.get('content', '')) > 300 else ''}")
        print(f"Token: prompt={chat_info['prompt_tokens']}, "
              f"completion={chat_info['completion_tokens']}, "
              f"total={chat_info['total_tokens']}")

        # ── 调用 reasoner ──
        print(f"\n── deepseek-reasoner ──")
        print("调用中（reasoner 更慢，耐心等待）……")
        reason_data, reason_time = call_model(
            "deepseek-reasoner", problem["question"]
        )
        reason_info = extract_info(reason_data, "deepseek-reasoner")

        print(f"耗时: {reason_time:.1f}s")
        reasoning = reason_info.get("reasoning_content", "")
        if reasoning:
            print(f"推理过程（前 300 字）: {reasoning[:300]}{'…' if len(reasoning) > 300 else ''}")
        print(f"回答: {reason_info['content'][:300]}{'…' if len(reason_info.get('content', '')) > 300 else ''}")
        reasoning_tokens = reason_info.get("reasoning_tokens", 0)
        print(
            f"Token: prompt={reason_info['prompt_tokens']}, "
            f"reasoning={reasoning_tokens}, "
            f"completion={reason_info['completion_tokens']}, "
            f"total={reason_info['total_tokens']}"
        )

        # ── 对比 ──
        print(f"\n── 对比 ──")
        print(f"  时间: chat {chat_time:.1f}s vs reasoner {reason_time:.1f}s "
              f"（慢了 {reason_time / max(chat_time, 0.1):.1f}x）")
        print(
            f"  总 token: chat {chat_info['total_tokens']} vs "
            f"reasoner {reason_info['total_tokens']} "
            f"（多了 {reason_info['total_tokens'] / max(chat_info['total_tokens'], 1):.1f}x）"
        )
        if reasoning_tokens:
            print(f"  其中推理 token: {reasoning_tokens}"
                  f"（占 reasoner 输出的 "
                  f"{reasoning_tokens / max(reason_info['completion_tokens'], 1) * 100:.0f}%）")


if __name__ == "__main__":
    main()
