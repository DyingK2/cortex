"""
实验 01 — 认证机制解剖

拆解 API 认证的工作方式：正确的 key、错误的 key、没有 key。
让你直观看到认证在 HTTP 层面是怎么工作的。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- Authorization header 的格式是什么
- 没有 key / 错误 key 时，API 返回什么状态码和错误信息
- 不同认证方式（Bearer token vs x-api-key）的区别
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

URL = "https://api.deepseek.com/v1/chat/completions"

# 一个简单的测试 payload，用最少的 token
PAYLOAD = {
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "Hi"}],
    "max_tokens": 5,
}


def try_request(description, headers):
    """发送请求并打印结果"""
    print(f"\n{'─' * 50}")
    print(f"测试: {description}")
    print(f"{'─' * 50}")

    # 显示认证 header（脱敏）
    safe = {}
    for k, v in headers.items():
        if "authorization" in k.lower() or "api-key" in k.lower() or "key" in k.lower():
            safe[k] = v[:15] + "***" if len(v) > 15 else "***"
        else:
            safe[k] = v
    print(f"Headers: {json.dumps(safe, indent=2)}")

    try:
        resp = requests.post(URL, headers=headers, json=PAYLOAD, timeout=10)
        print(f"Status:  {resp.status_code}")

        # 解析响应
        try:
            data = resp.json()
            if resp.status_code == 200:
                text = data["choices"][0]["message"]["content"]
                print(f"回答:    {text}")
            else:
                # 错误响应通常有 error.message
                err = data.get("error", {})
                print(f"错误类型: {err.get('type', 'N/A')}")
                print(f"错误信息: {err.get('message', json.dumps(data, ensure_ascii=False))}")
        except Exception:
            print(f"响应体:  {resp.text[:200]}")

    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")


def main():
    print("=" * 50)
    print("API 认证方式实验")
    print("=" * 50)

    # ── 实验 1：正确的 Bearer Token ──────────────────
    try_request(
        "正确的 Bearer Token（标准方式）",
        {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
    )

    # ── 实验 2：没有认证 header ────────────────────
    try_request(
        "没有 Authorization header",
        {
            "Content-Type": "application/json",
        },
    )

    # ── 实验 3：错误的 key ─────────────────────────
    try_request(
        "错误的 API key",
        {
            "Content-Type": "application/json",
            "Authorization": "Bearer sk-fake-key-12345",
        },
    )

    # ── 实验 4：Bearer 前缀写错 ────────────────────
    try_request(
        "少了 Bearer 前缀（直接放 key）",
        {
            "Content-Type": "application/json",
            "Authorization": API_KEY,
        },
    )

    # ── 总结 ──────────────────────────────────────
    print(f"\n{'=' * 50}")
    print("总结")
    print(f"{'=' * 50}")
    print("""
认证要点：
1. 绝大多数 LLM API 用 Authorization: Bearer <key> 格式
2. Anthropic 是例外，用 x-api-key: <key> header
3. Google Gemini 也是例外，key 放在 URL query parameter 里
4. 认证失败通常返回 401 Unauthorized 或 403 Forbidden
5. API key 就像密码 —— 泄露了要立即重新生成

安全清单：
✓ 从环境变量读取 key，不要硬编码
✓ .env 文件加入 .gitignore
✓ 日志中脱敏显示 key（只显示前几位）
✗ 不要把 key 放在 URL 参数里（除非 API 要求）
✗ 不要把 key 提交到 git
""")


if __name__ == "__main__":
    main()
