"""
实验 2：输出格式控制

目的：探索怎么用 prompt 让模型输出结构化数据（JSON、表格等），理解什么策略有效。

观察要点：
- 只说 "用 JSON 返回" vs 给出具体的 JSON 模板，效果差多少？
- 模型生成的 JSON 能直接 json.loads() 吗？还是会带多余内容？
- XML 标签、markdown 代码块等 delimiter 对格式控制有多大帮助？
"""

import json
import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
BASE_URL = "https://api.deepseek.com"

def chat(messages, system=None):
    payload = {
        "model": "deepseek-chat",
        "messages": [],
        "temperature": 0,  # 用 0 来减少随机性，专注看格式控制效果
        "max_tokens": 500,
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


task = "分析一下 Python 这门编程语言的优缺点"


# ============================================================
# 策略 1：只说 "用 JSON 返回"（模糊指令）
# ============================================================
print("=" * 60)
print("策略 1：模糊指令 — '用 JSON 格式返回'")
print("=" * 60)

answer1 = chat([{"role": "user", "content": f"{task}\n\n用 JSON 格式返回。"}])
print(answer1)

# 尝试解析
print("\n--- 能解析为 JSON 吗？ ---")
try:
    parsed = json.loads(answer1)
    print(f"成功！keys: {list(parsed.keys())}")
except json.JSONDecodeError as e:
    print(f"失败：{e}")
    # 尝试提取 JSON 块
    if "```" in answer1:
        print("（模型在 JSON 外面包了 markdown 代码块）")


# ============================================================
# 策略 2：给出精确的 JSON 模板
# ============================================================
print("\n" + "=" * 60)
print("策略 2：精确模板 — 明确给出 JSON 结构")
print("=" * 60)

answer2 = chat(
    [{"role": "user", "content": f"""{task}

严格按以下 JSON 格式返回，不要添加任何其他文字：

{{
  "language": "语言名称",
  "pros": ["优点1", "优点2", "优点3"],
  "cons": ["缺点1", "缺点2", "缺点3"],
  "best_for": "最适合的使用场景（一句话）"
}}"""}],
    system="你是一个技术分析助手。只输出 JSON，不要包含任何 markdown 标记或额外解释。",
)
print(answer2)

print("\n--- 能解析为 JSON 吗？ ---")
try:
    parsed = json.loads(answer2)
    print(f"成功！")
    print(f"  pros: {parsed.get('pros', 'N/A')}")
    print(f"  cons: {parsed.get('cons', 'N/A')}")
except json.JSONDecodeError as e:
    print(f"失败：{e}")


# ============================================================
# 策略 3：用 XML 标签做 delimiter
# ============================================================
print("\n" + "=" * 60)
print("策略 3：XML 标签 — 用标签划分输出结构")
print("=" * 60)

answer3 = chat(
    [{"role": "user", "content": f"""请分析 Python 的优缺点，按以下格式返回：

<analysis>
<pros>
- 优点（每条一行）
</pros>
<cons>
- 缺点（每条一行）
</cons>
<verdict>一句话总结</verdict>
</analysis>"""}],
)
print(answer3)

print("\n--- 是否遵循了 XML 标签结构？ ---")
has_tags = all(tag in answer3 for tag in ["<analysis>", "</analysis>", "<pros>", "<cons>", "<verdict>"])
print(f"包含所有标签：{has_tags}")


# ============================================================
# 策略 4：Markdown 表格输出
# ============================================================
print("\n" + "=" * 60)
print("策略 4：Markdown 表格")
print("=" * 60)

answer4 = chat(
    [{"role": "user", "content": """对比 Python、JavaScript、Go 三门语言。
用 markdown 表格格式，列包括：语言、类型系统、主要用途、学习难度、运行速度。
只输出表格，不要其他文字。"""}],
)
print(answer4)


# ============================================================
# 策略 5：分步输出控制
# ============================================================
print("\n" + "=" * 60)
print("策略 5：分步输出 — 用编号控制回答结构")
print("=" * 60)

answer5 = chat(
    [{"role": "user", "content": """评价 Python 这门语言。严格按以下步骤回答：

第一步：用一句话概括 Python 是什么
第二步：列出恰好 3 个优点（每个不超过 15 字）
第三步：列出恰好 3 个缺点（每个不超过 15 字）
第四步：给出 1-10 的推荐分数，只写数字"""}],
)
print(answer5)


print("\n" + "=" * 60)
print("总结观察")
print("=" * 60)
print("""
1. 模糊指令（"用 JSON 返回"）的可靠性如何？
2. 精确模板 vs 模糊指令，哪个更容易让输出可解析？
3. XML 标签和 markdown 表格，模型遵从度如何？
4. 分步编号能否精确控制回答的长度和条目数？
5. temperature=0 在格式控制中起什么作用？
""")
