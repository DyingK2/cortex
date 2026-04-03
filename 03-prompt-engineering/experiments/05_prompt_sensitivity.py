"""
实验 5：Prompt 敏感性测试

目的：同一个意图，不同的措辞/结构，观察输出变化有多大。理解 prompt 的「脆弱性」。

观察要点：
- 换个同义词，输出会变吗？
- 指令的顺序（重要指令放前面 vs 放后面）影响遵从度吗？
- "不要做 X" vs "只做 Y"，哪个更可靠？
- 相同 prompt 多次运行（temperature > 0），输出一致性如何？
"""

import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
BASE_URL = "https://api.deepseek.com"

def chat(messages, system=None, temperature=0):
    payload = {
        "model": "deepseek-chat",
        "messages": [],
        "temperature": temperature,
        "max_tokens": 200,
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
# 实验 5a：同义词敏感性
# ============================================================
print("=" * 60)
print("实验 5a：同义词 — 换个动词，输出变吗？")
print("=" * 60)

topic = "量子计算"
variants = [
    f"列出 {topic} 的 3 个应用",
    f"说出 {topic} 的 3 个应用",
    f"给我 {topic} 的 3 个应用",
    f"枚举 {topic} 的 3 个应用",
    f"写出 {topic} 的 3 个应用",
]

for prompt in variants:
    result = chat([{"role": "user", "content": prompt}])
    # 只取前 100 字展示
    preview = result.replace("\n", " ")[:100]
    print(f"\n  '{prompt}'")
    print(f"  → {preview}...")


# ============================================================
# 实验 5b：指令顺序的影响
# ============================================================
print("\n" + "=" * 60)
print("实验 5b：指令顺序 — 重要指令放前面 vs 放后面")
print("=" * 60)

# 格式指令放在前面
print("\n【格式指令在前】")
result_front = chat([{"role": "user", "content": """用恰好一句话回答。不要超过 20 个字。

什么是人工智能？"""}])
print(f"  输出（{len(result_front)}字）：{result_front}")

# 格式指令放在后面
print("\n【格式指令在后】")
result_back = chat([{"role": "user", "content": """什么是人工智能？

用恰好一句话回答。不要超过 20 个字。"""}])
print(f"  输出（{len(result_back)}字）：{result_back}")


# ============================================================
# 实验 5c：否定指令 vs 正面指令
# ============================================================
print("\n" + "=" * 60)
print("实验 5c：否定 vs 正面 — '不要提 X' vs '只说 Y'")
print("=" * 60)

# 否定指令：不要提到 X
print("\n【否定：请介绍苹果公司，不要提到 iPhone】")
result_neg = chat([{"role": "user", "content": "请用 3 句话介绍苹果公司。不要提到 iPhone。"}])
print(f"  {result_neg}")
iphone_in_neg = "iPhone" in result_neg or "iphone" in result_neg.lower()
print(f"  提到了 iPhone？ {'是 ← 否定指令失效！' if iphone_in_neg else '否'}")

# 正面指令：只讨论 Y
print("\n【正面：请只从 Mac 和软件生态的角度介绍苹果公司】")
result_pos = chat([{"role": "user", "content": "请用 3 句话介绍苹果公司。只从 Mac 电脑和软件生态的角度来讲。"}])
print(f"  {result_pos}")
iphone_in_pos = "iPhone" in result_pos or "iphone" in result_pos.lower()
print(f"  提到了 iPhone？ {'是' if iphone_in_pos else '否'}")


# ============================================================
# 实验 5d：Temperature 与一致性
# ============================================================
print("\n" + "=" * 60)
print("实验 5d：Temperature 与一致性 — 同一 prompt 跑 3 次")
print("=" * 60)

prompt = "用一个比喻解释什么是区块链"

for temp in [0, 0.7, 1.2]:
    print(f"\n--- temperature={temp} ---")
    for run in range(3):
        result = chat(
            [{"role": "user", "content": prompt}],
            temperature=temp,
        )
        preview = result.replace("\n", " ")[:80]
        print(f"  第 {run+1} 次：{preview}...")


print("\n" + "=" * 60)
print("总结观察")
print("=" * 60)
print("""
1. 同义动词（列出/说出/给我/枚举/写出）产生的输出差异有多大？
2. 格式指令放在问题前面 vs 后面，遵从度有区别吗？
3. "不要提 X" 是否真的能阻止模型提到 X？为什么？
4. temperature=0 多次运行是否完全一致？temperature=0.7 呢？1.2 呢？
5. 综合来看，写 prompt 时哪些因素最值得注意？
""")
