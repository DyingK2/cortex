"""
实验 03 — 模型列表与选择

查询 API 供应商有哪些可用模型，理解模型命名规则和选择策略。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY, GEMINI_API_KEY (可选)

观察要点：
- 模型 ID 的命名规律（有什么规则？）
- 同一供应商的不同模型之间差别是什么
- 定价差异（推理模型 vs 聊天模型）
- 怎么根据任务选模型
"""

import json
import os
import sys

import requests

DEEPSEEK_KEY = os.environ.get("DEEPSEEK_API_KEY")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

if not DEEPSEEK_KEY:
    print("错误：请设置 DEEPSEEK_API_KEY")
    sys.exit(1)


def print_section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


# ═════════════════════════════════════════════════════════════
#  DeepSeek 模型列表
# ═════════════════════════════════════════════════════════════

def list_deepseek_models():
    print_section("DeepSeek 可用模型")

    url = "https://api.deepseek.com/v1/models"
    headers = {"Authorization": f"Bearer {DEEPSEEK_KEY}"}

    resp = requests.get(url, headers=headers, timeout=10)

    if resp.status_code != 200:
        print(f"请求失败: {resp.status_code} — {resp.text[:200]}")
        return

    data = resp.json()
    models = data.get("data", [])

    print(f"共 {len(models)} 个模型:\n")
    for m in sorted(models, key=lambda x: x["id"]):
        print(f"  • {m['id']}")
        if "owned_by" in m:
            print(f"    owned_by: {m['owned_by']}")

    print(f"""
DeepSeek 模型解读：
  - deepseek-chat      通用聊天模型，便宜，适合日常任务
  - deepseek-reasoner   推理模型（类似 o1），会「思考」后回答，更贵但更准确

命名规律：
  - 「chat」= 通用对话        「reasoner」= 深度推理
  - 没有版本号的是最新版，有日期后缀的（如 -0324）是特定版本
""")


# ═════════════════════════════════════════════════════════════
#  Gemini 模型列表
# ═════════════════════════════════════════════════════════════

def list_gemini_models():
    print_section("Gemini 可用模型")

    if not GEMINI_KEY:
        print("跳过：未设置 GEMINI_API_KEY")
        return

    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_KEY}"

    resp = requests.get(url, timeout=10)

    if resp.status_code != 200:
        print(f"请求失败: {resp.status_code} — {resp.text[:200]}")
        return

    data = resp.json()
    models = data.get("models", [])

    # 只显示支持 generateContent 的模型（即聊天模型）
    chat_models = [
        m for m in models
        if "generateContent" in m.get("supportedGenerationMethods", [])
    ]

    print(f"共 {len(models)} 个模型，其中 {len(chat_models)} 个支持聊天:\n")
    for m in chat_models:
        name = m["name"].replace("models/", "")
        desc = m.get("description", "")[:60]
        ctx = m.get("inputTokenLimit", "?")
        print(f"  • {name}")
        print(f"    上下文: {ctx} tokens | {desc}")

    print(f"""
Gemini 模型命名规律：
  - gemini-2.0-flash      快速模型，便宜，适合大多数任务
  - gemini-2.0-pro        旗舰模型，更强但更贵
  - gemini-2.5-flash/pro  最新版本
  - 带 -exp 的是实验版，可能不稳定
  - 带 -thinking 的有推理能力（类似 DeepSeek Reasoner）
""")


# ═════════════════════════════════════════════════════════════
#  模型选择决策
# ═════════════════════════════════════════════════════════════

def model_selection_guide():
    print_section("模型选择策略")
    print("""
选模型的三个维度：

  1. 能力 (Quality)
     旗舰/Pro > 标准 > Mini/Flash
     复杂推理、代码生成、长文写作 → 选旗舰
     日常对话、简单问答、翻译 → 标准就够

  2. 速度 (Latency)
     Flash/Mini < 标准 < 旗舰/Pro < 推理模型
     实时交互、streaming → 选 Flash
     后台批处理、不急 → 可以用旗舰

  3. 价格 (Cost)
     Flash/Mini < 标准 < 旗舰 << 推理模型
     实验阶段 → 用最便宜的（DeepSeek Chat 极便宜）
     生产环境 → 根据 quality 需求选最便宜的够用的

实用原则：
  • 先用便宜模型验证 prompt，效果不够再升级
  • 推理模型（reasoner/thinking）别滥用，贵 5-10 倍
  • 同样的 OpenAI 兼容 API，换 model 字段就能切换

各厂商当前定价量级（2025 参考）：

  ┌─────────────────┬──────────────┬──────────────┐
  │ 模型            │ Input        │ Output       │
  │                 │ ($/M tokens) │ ($/M tokens) │
  ├─────────────────┼──────────────┼──────────────┤
  │ DeepSeek Chat   │ ~0.14        │ ~0.28        │
  │ DeepSeek Reason │ ~0.55        │ ~2.19        │
  │ Gemini Flash    │ ~0.10        │ ~0.40        │
  │ Gemini Pro      │ ~1.25        │ ~5.00        │
  │ Claude Sonnet   │ ~3.00        │ ~15.00       │
  │ Claude Opus     │ ~15.00       │ ~75.00       │
  │ GPT-4o          │ ~2.50        │ ~10.00       │
  └─────────────────┴──────────────┴──────────────┘

  注意：价格经常变动，以官网为准。
  重点不是记住数字，而是理解量级差异（10x-100x）。
""")


def main():
    list_deepseek_models()
    list_gemini_models()
    model_selection_guide()


if __name__ == "__main__":
    main()
