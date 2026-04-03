"""
实验 3：Few-shot Prompting

目的：对比 zero-shot 和 few-shot 的效果差异，理解「给例子」的价值和技巧。

观察要点：
- 同一个任务，zero-shot vs one-shot vs few-shot 的输出质量差多少？
- 例子的格式会不会被模型「模仿」？（不只是内容，还有格式、长度、风格）
- 例子的顺序是否影响输出？（recency bias）
"""

import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
BASE_URL = "https://api.deepseek.com"

def chat(messages, system=None):
    payload = {
        "model": "deepseek-chat",
        "messages": [],
        "temperature": 0,
        "max_tokens": 300,
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].extend(messages)

    resp = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json=payload,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


# ============================================================
# 任务：情感分类（positive / negative / neutral）
# 这是一个经典的 few-shot 场景 — 分类任务
# ============================================================

system = "你是一个情感分类器。对给定的文本，判断情感倾向。只输出分类结果。"
test_inputs = [
    "这家餐厅的服务态度很好，但菜品味道一般",
    "简直是浪费时间，再也不会来了",
    "明天下午三点开会",
]

# --- Zero-shot ---
print("=" * 60)
print("Zero-shot：只给指令，不给例子")
print("=" * 60)

for text in test_inputs:
    result = chat(
        [{"role": "user", "content": f"判断以下文本的情感倾向（positive/negative/neutral）：\n\n{text}"}],
        system=system,
    )
    print(f"  输入：{text}")
    print(f"  输出：{result}")
    print()

# --- One-shot ---
print("=" * 60)
print("One-shot：给一个例子")
print("=" * 60)

for text in test_inputs:
    result = chat(
        [
            {"role": "user", "content": "判断以下文本的情感倾向（positive/negative/neutral）：\n\n产品质量不错，下次还会买"},
            {"role": "assistant", "content": "positive"},
            {"role": "user", "content": f"判断以下文本的情感倾向（positive/negative/neutral）：\n\n{text}"},
        ],
        system=system,
    )
    print(f"  输入：{text}")
    print(f"  输出：{result}")
    print()

# --- Few-shot（3 个例子）---
print("=" * 60)
print("Few-shot：给 3 个例子（覆盖三种类别）")
print("=" * 60)

few_shot_examples = [
    {"role": "user", "content": "判断以下文本的情感倾向（positive/negative/neutral）：\n\n产品质量不错，下次还会买"},
    {"role": "assistant", "content": "positive"},
    {"role": "user", "content": "判断以下文本的情感倾向（positive/negative/neutral）：\n\n太差了，完全是虚假宣传"},
    {"role": "assistant", "content": "negative"},
    {"role": "user", "content": "判断以下文本的情感倾向（positive/negative/neutral）：\n\n请问你们几点关门？"},
    {"role": "assistant", "content": "neutral"},
]

for text in test_inputs:
    messages = few_shot_examples + [
        {"role": "user", "content": f"判断以下文本的情感倾向（positive/negative/neutral）：\n\n{text}"},
    ]
    result = chat(messages, system=system)
    print(f"  输入：{text}")
    print(f"  输出：{result}")
    print()


# ============================================================
# 实验 3b：Few-shot 控制输出格式
# 不只是分类 — 例子还能控制输出的「样子」
# ============================================================
print("=" * 60)
print("Few-shot 控制输出格式：例子决定输出的风格和长度")
print("=" * 60)

# 短格式例子
print("\n【短格式例子 → 模型也输出短格式】")
result_short = chat([
    {"role": "user", "content": "解释：递归"},
    {"role": "assistant", "content": "函数调用自身。需要终止条件，否则栈溢出。"},
    {"role": "user", "content": "解释：哈希表"},
    {"role": "assistant", "content": "key-value 存储。通过哈希函数把 key 映射到数组位置，查找 O(1)。"},
    {"role": "user", "content": "解释：闭包"},
])
print(f"  {result_short}")

# 长格式例子
print("\n【长格式例子 → 模型也输出长格式】")
result_long = chat([
    {"role": "user", "content": "解释：递归"},
    {"role": "assistant", "content": "递归是一种编程技巧，指函数在执行过程中调用自身。\n\n核心要素：\n1. 基础情况（base case）：终止递归的条件\n2. 递归步骤：将问题分解为更小的子问题\n\n经典例子是计算阶乘：factorial(n) = n * factorial(n-1)，其中 factorial(0) = 1 是基础情况。\n\n注意：没有正确的基础情况会导致无限递归和栈溢出。"},
    {"role": "user", "content": "解释：闭包"},
])
print(f"  {result_long}")


# ============================================================
# 实验 3c：例子顺序的影响（recency bias）
# ============================================================
print("\n" + "=" * 60)
print("例子顺序的影响：最后一个例子的权重更高？")
print("=" * 60)

# 模糊输入，看模型偏向哪个类别
ambiguous_text = "这个东西还行吧"

# positive 例子放最后
print("\n【positive 例子放最后】")
result_pos_last = chat([
    {"role": "user", "content": "情感分类：太差了"},
    {"role": "assistant", "content": "negative"},
    {"role": "user", "content": "情感分类：非常满意！"},
    {"role": "assistant", "content": "positive"},
    {"role": "user", "content": f"情感分类：{ambiguous_text}"},
], system=system)
print(f"  '{ambiguous_text}' → {result_pos_last}")

# negative 例子放最后
print("\n【negative 例子放最后】")
result_neg_last = chat([
    {"role": "user", "content": "情感分类：非常满意！"},
    {"role": "assistant", "content": "positive"},
    {"role": "user", "content": "情感分类：太差了"},
    {"role": "assistant", "content": "negative"},
    {"role": "user", "content": f"情感分类：{ambiguous_text}"},
], system=system)
print(f"  '{ambiguous_text}' → {result_neg_last}")

print(f"\n  两次结果是否一致？ {result_pos_last.strip() == result_neg_last.strip()}")
print("  如果不一致，说明例子顺序确实影响了模型的判断（recency bias）")


print("\n" + "=" * 60)
print("总结观察")
print("=" * 60)
print("""
1. Zero-shot 的分类结果格式一致吗？（是只输出标签，还是附带解释？）
2. Few-shot 之后，输出格式是否变得更稳定、更符合预期？
3. 例子的「长度」和「风格」是否被模型模仿了？
4. 模糊输入的分类结果是否受例子顺序影响？
""")
