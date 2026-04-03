"""
实验 4：Chain-of-thought (CoT)

目的：对比「直接回答」和「先推理再回答」的准确率差异，理解 CoT 为什么有效。

观察要点：
- 同样的推理题，直接问 vs 要求 "一步一步想"，正确率差多少？
- CoT 的推理过程本身靠谱吗？有没有「推理过程看似合理但结论错误」的情况？
- CoT 对简单问题有提升吗？还是只对复杂推理有效？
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
        "max_tokens": 800,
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
    data = resp.json()
    tokens = data["usage"]
    return data["choices"][0]["message"]["content"], tokens


# 测试题目（有明确正确答案的推理题）
problems = [
    {
        "question": "一个房间里有 3 个人。每个人带了 2 把椅子进来，然后有 1 个人带着自己的椅子离开了。房间里现在有多少把椅子？",
        "answer": "4",
        "explanation": "3人 × 2椅 = 6椅，1人带走2椅，剩4椅",
    },
    {
        "question": "小明比小红大 3 岁。小红今年 7 岁。5 年后小明多少岁？",
        "answer": "15",
        "explanation": "小明今年 10 岁，5 年后 15 岁",
    },
    {
        "question": "一个农夫有 17 只羊。除了 9 只以外都死了。还剩几只活着的羊？",
        "answer": "9",
        "explanation": "「除了 9 只以外都死了」= 9 只活着",
    },
    {
        "question": "一辆公交车上有 7 个人。到了第一站，下了 3 个人上了 5 个人。到了第二站，下了 4 个人上了 2 个人。现在车上有多少人？",
        "answer": "7",
        "explanation": "7 - 3 + 5 = 9，9 - 4 + 2 = 7",
    },
    {
        "question": "一根绳子长 20 米。剪成 5 米一段，需要剪几刀？",
        "answer": "3",
        "explanation": "20/5 = 4 段，需要 3 刀（段数 - 1）",
    },
]


# ============================================================
# 方式 A：直接回答
# ============================================================
print("=" * 60)
print("方式 A：直接回答（不要求推理过程）")
print("=" * 60)

direct_results = []
direct_total_tokens = 0

for i, p in enumerate(problems):
    answer, tokens = chat([
        {"role": "user", "content": f"{p['question']}\n\n只回答数字，不要解释。"},
    ])
    direct_total_tokens += tokens["completion_tokens"]
    direct_results.append(answer.strip())
    correct = p["answer"] in answer
    print(f"\n  题 {i+1}：{p['question']}")
    print(f"  模型答：{answer.strip()}")
    print(f"  正确答案：{p['answer']}  {'✓' if correct else '✗'}")


# ============================================================
# 方式 B：Chain-of-thought（显式触发）
# ============================================================
print("\n" + "=" * 60)
print("方式 B：Chain-of-thought（请一步一步思考）")
print("=" * 60)

cot_results = []
cot_total_tokens = 0

for i, p in enumerate(problems):
    answer, tokens = chat([
        {"role": "user", "content": f"{p['question']}\n\n请一步一步思考，然后给出最终答案。最终答案用「答案：X」的格式。"},
    ])
    cot_total_tokens += tokens["completion_tokens"]
    cot_results.append(answer.strip())
    correct = p["answer"] in answer
    print(f"\n  题 {i+1}：{p['question']}")
    print(f"  模型推理：")
    for line in answer.strip().split("\n"):
        print(f"    {line}")
    print(f"  正确答案：{p['answer']}  {'✓' if correct else '✗'}")


# ============================================================
# 方式 C：Few-shot CoT（给一个带推理过程的例子）
# ============================================================
print("\n" + "=" * 60)
print("方式 C：Few-shot CoT（给一个推理过程的例子）")
print("=" * 60)

cot_example = [
    {"role": "user", "content": "一个篮子里有 10 个苹果。小明拿走了 3 个，小红拿走了 2 个。篮子里还有几个苹果？请一步一步思考。"},
    {"role": "assistant", "content": "让我一步一步思考：\n1. 篮子最初有 10 个苹果\n2. 小明拿走 3 个：10 - 3 = 7 个\n3. 小红拿走 2 个：7 - 2 = 5 个\n\n答案：5"},
]

# 只测试一道比较复杂的题
test_q = problems[3]  # 公交车题
answer, tokens = chat(
    cot_example + [
        {"role": "user", "content": f"{test_q['question']}\n请一步一步思考。"},
    ],
)
print(f"\n  题目：{test_q['question']}")
print(f"  模型推理：")
for line in answer.strip().split("\n"):
    print(f"    {line}")
print(f"  正确答案：{test_q['answer']}  {'✓' if test_q['answer'] in answer else '✗'}")


# ============================================================
# Token 成本对比
# ============================================================
print("\n" + "=" * 60)
print("Token 成本对比")
print("=" * 60)
print(f"  直接回答 — 总 output tokens: {direct_total_tokens}")
print(f"  CoT 推理 — 总 output tokens: {cot_total_tokens}")
print(f"  CoT 多用了 {cot_total_tokens - direct_total_tokens} tokens（{cot_total_tokens / max(direct_total_tokens, 1):.1f}x）")


print("\n" + "=" * 60)
print("总结观察")
print("=" * 60)
print("""
1. 直接回答 vs CoT，哪个正确率更高？差距有多大？
2. CoT 的推理过程是否合理？有没有推理正确但答案写错的情况？
3. 「除了 9 只以外都死了」这种需要语言理解的题，CoT 有帮助吗？
4. CoT 多花了多少 token？这个成本值得吗？
5. Few-shot CoT（给了推理过程的例子）比 zero-shot CoT（只说"一步一步想"）效果好吗？
""")
