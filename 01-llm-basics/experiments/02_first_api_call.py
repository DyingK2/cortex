"""
实验 02 — 第一次 Raw HTTP API 调用

用 requests 直接发 HTTP POST 到 DeepSeek API（OpenAI 兼容格式），
不用任何 SDK，看清 API 通信的完整结构。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- API 请求的结构：endpoint、headers、body 各有什么
- messages 数组的 role 和 content 是怎么组织的
- 响应里 choices 和 usage 分别告诉你什么
- prompt_tokens vs completion_tokens 的区别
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


def main():
    url = f"{BASE_URL}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "你是一个简洁的助手。用一两句话回答问题。",
            },
            {
                "role": "user",
                "content": "什么是 token？在 LLM 的语境下解释。",
            },
        ],
        "temperature": 0.7,
        "max_tokens": 200,
    }

    # ── 打印请求 ─────────────────────────────────────────
    print("=" * 60)
    print("REQUEST")
    print("=" * 60)
    print(f"POST {url}")
    print()
    print("Headers:")
    safe_headers = {**headers, "Authorization": "Bearer sk-***"}
    print(json.dumps(safe_headers, indent=2))
    print()
    print("Body:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print()

    # ── 发送请求 ─────────────────────────────────────────
    print("发送请求中...")
    response = requests.post(url, headers=headers, json=payload, timeout=30)

    # ── 打印响应 ─────────────────────────────────────────
    print()
    print("=" * 60)
    print("RESPONSE")
    print("=" * 60)
    print(f"Status: {response.status_code}")
    print()

    if response.status_code != 200:
        print(f"错误: {response.text}")
        sys.exit(1)

    data = response.json()
    print("完整响应:")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    # ── 解读关键字段 ─────────────────────────────────────
    print()
    print("=" * 60)
    print("关键字段解读")
    print("=" * 60)

    choice = data["choices"][0]
    usage = data["usage"]

    print(f"模型:            {data['model']}")
    print(f"回答:            {choice['message']['content']}")
    print(f"结束原因:         {choice['finish_reason']}")
    print()
    print(f"Prompt tokens:   {usage['prompt_tokens']}  (你发送的)")
    print(f"Complete tokens:  {usage['completion_tokens']}  (模型生成的)")
    print(f"Total tokens:     {usage['total_tokens']}")
    print()

    # finish_reason 解释
    reason = choice["finish_reason"]
    reasons = {
        "stop": "模型自然结束（生成了结束符）",
        "length": "达到 max_tokens 限制被截断",
        "content_filter": "内容被安全过滤",
    }
    print(f"finish_reason='{reason}': {reasons.get(reason, '未知原因')}")
    print()
    print("思考：如果 finish_reason 是 'length'，说明回答被截断了，")
    print("可能需要增加 max_tokens 或让 prompt 更具体。")


if __name__ == "__main__":
    main()
