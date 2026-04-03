"""
实验 02 — API 格式对比

同一个问题分别发给 DeepSeek（OpenAI 兼容格式）和 Gemini（Google AI 格式），
对比请求结构、响应结构、认证方式的差异。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY, GEMINI_API_KEY

观察要点：
- 两种格式的 endpoint URL 结构差异
- 认证方式的不同（Bearer header vs query param）
- 消息角色的命名差异（assistant vs model）
- 响应中提取回答和 token 统计的路径差异
- 另外附上 Anthropic 格式的结构说明（对照阅读）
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
if not GEMINI_KEY:
    print("警告：未设置 GEMINI_API_KEY，将跳过 Gemini 实验")

QUESTION = "用一句话解释什么是 API"


def print_section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


# ═════════════════════════════════════════════════════════════
#  DeepSeek — OpenAI 兼容格式
# ═════════════════════════════════════════════════════════════

def call_deepseek():
    print_section("DeepSeek (OpenAI 兼容格式)")

    url = "https://api.deepseek.com/v1/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_KEY}",    # ← Bearer token
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "用中文简洁回答。"},     # ← system 在 messages 里
            {"role": "user", "content": QUESTION},
        ],
        "max_tokens": 100,
        "temperature": 0.7,
    }

    print("请求结构:")
    print(f"  POST {url}")
    print(f"  认证: Authorization: Bearer sk-***")
    print(f"  消息角色: system, user, assistant")
    print()
    print("Payload:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    data = resp.json()

    print(f"\n响应 (status {resp.status_code}):")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    if resp.status_code == 200:
        # 提取回答的路径
        answer = data["choices"][0]["message"]["content"]
        usage = data["usage"]
        print(f"\n提取路径:")
        print(f"  回答: choices[0].message.content")
        print(f"  → {answer}")
        print(f"  Token: usage.prompt_tokens={usage['prompt_tokens']}, "
              f"usage.completion_tokens={usage['completion_tokens']}")

    return data if resp.status_code == 200 else None


# ═════════════════════════════════════════════════════════════
#  Gemini — Google AI 格式
# ═════════════════════════════════════════════════════════════

def call_gemini():
    print_section("Gemini (Google AI 格式)")

    if not GEMINI_KEY:
        print("跳过：未设置 GEMINI_API_KEY")
        return None

    model = "gemini-2.0-flash"
    # 注意：key 在 URL query parameter 里，不在 header 里
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"

    headers = {
        "Content-Type": "application/json",
        # ← 没有 Authorization header！
    }

    payload = {
        "system_instruction": {                              # ← system prompt 是单独的字段
            "parts": [{"text": "用中文简洁回答。"}],
        },
        "contents": [                                        # ← 不叫 messages，叫 contents
            {
                "role": "user",                              # ← 角色只有 user 和 model
                "parts": [{"text": QUESTION}],               # ← 内容包在 parts 数组里
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 100,                          # ← 驼峰命名
            "temperature": 0.7,
        },
    }

    print("请求结构:")
    print(f"  POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key=***")
    print(f"  认证: URL query parameter (?key=xxx)")
    print(f"  消息角色: user, model（注意不是 assistant）")
    print()
    print("Payload:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    data = resp.json()

    print(f"\n响应 (status {resp.status_code}):")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    if resp.status_code == 200:
        # 提取回答的路径 —— 比 OpenAI 格式更深
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        print(f"\n提取路径:")
        print(f"  回答: candidates[0].content.parts[0].text")
        print(f"  → {answer}")
        print(f"  Token: usageMetadata.promptTokenCount={usage.get('promptTokenCount', 'N/A')}, "
              f"usageMetadata.candidatesTokenCount={usage.get('candidatesTokenCount', 'N/A')}")

    return data if resp.status_code == 200 else None


# ═════════════════════════════════════════════════════════════
#  Anthropic 格式说明（无需 key，仅结构对照）
# ═════════════════════════════════════════════════════════════

def show_anthropic_format():
    print_section("Anthropic 原生格式（结构说明）")

    print("Anthropic 的格式和 OpenAI 有几个关键区别：")
    print()

    example_request = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 100,
        "system": "用中文简洁回答。",           # ← system 是顶层字段，不在 messages 里
        "messages": [
            {"role": "user", "content": QUESTION},
        ],
    }

    example_response = {
        "id": "msg_xxx",
        "type": "message",
        "role": "assistant",
        "content": [                             # ← content 是数组，不是字符串
            {"type": "text", "text": "API 是..."},
        ],
        "model": "claude-sonnet-4-20250514",
        "usage": {
            "input_tokens": 25,                  # ← input 不叫 prompt
            "output_tokens": 30,                 # ← output 不叫 completion
        },
    }

    print("请求结构:")
    print(f"  POST https://api.anthropic.com/v1/messages")
    print(f"  认证: x-api-key: sk-ant-***（不是 Bearer token！）")
    print(f"  额外 header: anthropic-version: 2023-06-01")
    print()
    print("请求 payload 示例:")
    print(json.dumps(example_request, indent=2, ensure_ascii=False))
    print()
    print("响应示例:")
    print(json.dumps(example_response, indent=2, ensure_ascii=False))
    print()
    print("关键区别:")
    print("  1. system prompt 是顶层字段，不在 messages 数组里")
    print("  2. 认证用 x-api-key header，不是 Authorization: Bearer")
    print("  3. 响应的 content 是数组（为了支持多模态，文本+图片混排）")
    print("  4. token 统计叫 input_tokens/output_tokens（不是 prompt/completion）")
    print("  5. 必须指定 max_tokens（没有默认值）")


# ═════════════════════════════════════════════════════════════
#  对比总结
# ═════════════════════════════════════════════════════════════

def summary():
    print_section("格式对比总结")
    print("""
┌──────────────┬─────────────────────┬─────────────────────┬─────────────────────┐
│              │ OpenAI 兼容         │ Anthropic            │ Google AI           │
│              │ (DeepSeek 等)       │                      │ (Gemini)            │
├──────────────┼─────────────────────┼─────────────────────┼─────────────────────┤
│ 认证         │ Bearer token        │ x-api-key header    │ URL query param     │
│ System       │ messages 里的 role  │ 顶层 system 字段    │ system_instruction  │
│ 消息角色     │ user / assistant    │ user / assistant     │ user / model        │
│ 回答路径     │ choices[0].message  │ content[0].text      │ candidates[0]       │
│              │   .content          │                      │   .content.parts[0] │
│ Token 命名   │ prompt / completion │ input / output       │ prompt / candidates │
└──────────────┴─────────────────────┴─────────────────────┴─────────────────────┘

实用结论：
1. 如果你只学一种格式，学 OpenAI 兼容格式 —— 大多数厂商都支持
2. 写通用代码时，把「提取回答」和「提取 token 统计」封装成函数
3. Anthropic 和 Google 的格式各有特点，切换时要注意细节
""")


def main():
    call_deepseek()
    call_gemini()
    show_anthropic_format()
    summary()


if __name__ == "__main__":
    main()
