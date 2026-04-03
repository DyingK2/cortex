"""
实验 03 — 推理边界探测

用不同类型的任务测试 reasoning model 的表现，建立直觉：
- 什么任务真的需要 extended thinking
- 什么任务用 reasoning model 是浪费

目标不是跑 benchmark，而是建立你自己的判断标准。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 简单任务的 reasoning_content 是不是很短甚至为空？（模型知道不需要多想）
- 复杂推理任务的 reasoning_content 有多长？推理步骤是否清晰？
- 创意任务（写诗、讲故事）用 reasoner 有什么不同？更好还是更差？
- 找到"值得用 reasoner"的临界点——你的经验法则是什么？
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


def call_reasoner(prompt):
    """调用 deepseek-reasoner。"""
    start = time.time()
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
        timeout=180,
    )
    elapsed = time.time() - start

    if response.status_code != 200:
        print(f"  API 错误 ({response.status_code}): {response.text}")
        return None, elapsed

    return response.json(), elapsed


# ── 测试任务：覆盖不同类型 ─────────────────────────────────────
TASKS = [
    {
        "category": "不需要推理",
        "label": "翻译",
        "prompt": "把下面的句子翻译成英文：今天天气真好，适合出去散步。",
        "expect": "reasoning 应该很少——翻译不需要多步推理",
    },
    {
        "category": "不需要推理",
        "label": "信息提取",
        "prompt": "从下面的文本中提取所有人名：张三和李四昨天去了王五家，碰到了刚从赵六那里回来的钱七。",
        "expect": "reasoning 应该很少——直接识别即可",
    },
    {
        "category": "受益于推理",
        "label": "数学应用题",
        "prompt": (
            "一列火车从 A 站出发，速度 80km/h。2 小时后另一列火车从 A 站出发追赶，速度 120km/h。"
            "第二列火车多久能追上第一列？追上时距 A 站多远？"
        ),
        "expect": "reasoning 应该清晰展示：设未知数 → 列方程 → 求解",
    },
    {
        "category": "受益于推理",
        "label": "逻辑谜题",
        "prompt": (
            "甲说：'我们三个人中至少有一个人说真话。'\n"
            "乙说：'我们三个人中至少有一个人说假话。'\n"
            "丙说：'甲和乙都在说假话。'\n"
            "谁在说真话，谁在说假话？"
        ),
        "expect": "reasoning 应该展示系统的假设-验证过程",
    },
    {
        "category": "受益于推理",
        "label": "代码 debug",
        "prompt": (
            "下面的 Python 代码有一个 bug，请找出来并解释原因：\n\n"
            "def flatten(lst):\n"
            "    result = []\n"
            "    for item in lst:\n"
            "        if type(item) == list:\n"
            "            result.extend(flatten(item))\n"
            "        else:\n"
            "            result.append(item)\n"
            "    return result\n\n"
            "print(flatten([1, [2, [3]], (4, 5)]))\n"
            "# 期望输出: [1, 2, 3, 4, 5]\n"
            "# 实际输出: [1, 2, 3, (4, 5)]"
        ),
        "expect": "reasoning 应该追踪执行流程，发现 tuple 不被 type==list 匹配",
    },
    {
        "category": "可能不受益",
        "label": "创意写作",
        "prompt": "用四行写一首关于编程的打油诗。",
        "expect": "reasoning 可能反而让创意变得拘谨？观察输出的风格",
    },
]


def main():
    for task in TASKS:
        print("\n" + "=" * 60)
        print(f"  [{task['category']}] {task['label']}")
        print("=" * 60)
        print(f"Prompt: {task['prompt'][:100]}{'…' if len(task['prompt']) > 100 else ''}")
        print(f"预期: {task['expect']}")
        print(f"\n调用 deepseek-reasoner……")

        data, elapsed = call_reasoner(task["prompt"])
        if data is None:
            continue

        message = data["choices"][0]["message"]
        usage = data["usage"]

        reasoning = message.get("reasoning_content", "")
        content = message.get("content", "")
        reasoning_tokens = usage.get("completion_tokens_details", {}).get(
            "reasoning_tokens", usage.get("reasoning_tokens", 0)
        )

        print(f"\n耗时: {elapsed:.1f}s")

        # 推理过程（截断显示）
        if reasoning:
            print(f"\n推理过程（{reasoning_tokens} tokens）:")
            lines = reasoning.split("\n")
            for line in lines[:15]:  # 最多显示 15 行
                print(f"  │ {line}")
            if len(lines) > 15:
                print(f"  │ ……（共 {len(lines)} 行，已截断）")
        else:
            print("\n推理过程：（无）")

        # 最终回答
        print(f"\n最终回答:")
        print(content)

        # Token 统计
        print(f"\nToken: prompt={usage.get('prompt_tokens', '?')}, "
              f"reasoning={reasoning_tokens}, "
              f"completion={usage.get('completion_tokens', '?')}")

        # 推理 token 占比
        completion = usage.get("completion_tokens", 0)
        if reasoning_tokens and completion:
            print(f"推理占比: {reasoning_tokens / completion * 100:.0f}%")


if __name__ == "__main__":
    main()
