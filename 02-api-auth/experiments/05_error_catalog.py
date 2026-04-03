"""
实验 05 — API 错误目录

主动触发各种常见 API 错误，建立错误处理的直觉。
真正开发时遇到这些错误，你就能快速定位原因。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 不同错误对应什么 HTTP 状态码
- 错误响应的 JSON 结构
- 哪些错误可以重试，哪些不行
- Rate limit header 里有什么信息
"""

import json
import os
import sys
import time

import requests

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("错误：请设置环境变量 DEEPSEEK_API_KEY")
    sys.exit(1)

URL = "https://api.deepseek.com/v1/chat/completions"
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}",
}


def try_request(description, url=URL, headers=None, payload=None):
    """发送请求并详细打印结果"""
    if headers is None:
        headers = HEADERS
    if payload is None:
        payload = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 5,
        }

    print(f"\n{'─' * 55}")
    print(f"  {description}")
    print(f"{'─' * 55}")

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)

        print(f"  Status: {resp.status_code}")

        # 打印和限流相关的 header
        rl_headers = {
            k: v for k, v in resp.headers.items()
            if "ratelimit" in k.lower() or "retry" in k.lower()
        }
        if rl_headers:
            print(f"  Rate Limit Headers:")
            for k, v in rl_headers.items():
                print(f"    {k}: {v}")

        try:
            data = resp.json()
            if resp.status_code == 200:
                text = data["choices"][0]["message"]["content"]
                print(f"  回答: {text}")
            else:
                print(f"  错误响应:")
                print(f"  {json.dumps(data, indent=4, ensure_ascii=False)}")
        except Exception:
            print(f"  响应体: {resp.text[:300]}")

        return resp.status_code

    except requests.exceptions.Timeout:
        print(f"  超时！（timeout 触发）")
        return "timeout"
    except requests.exceptions.ConnectionError as e:
        print(f"  连接失败: {e}")
        return "connection_error"


def main():
    print("=" * 55)
    print("  API 错误目录 — 主动触发各种错误")
    print("=" * 55)

    # ── 0. 基准：正常请求 ─────────────────────────────
    try_request("✓ 基准：正常请求（应该成功）")

    # ── 1. 认证错误 (401) ─────────────────────────────
    try_request(
        "✗ 错误的 API key → 期望 401",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer sk-wrong-key",
        },
    )

    # ── 2. 不存在的模型 (404 或 400) ──────────────────
    try_request(
        "✗ 不存在的模型名 → 期望 404 或 400",
        payload={
            "model": "gpt-5-ultra-turbo",  # 不存在的模型
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 5,
        },
    )

    # ── 3. 缺少必要字段 (400) ─────────────────────────
    try_request(
        "✗ 缺少 messages 字段 → 期望 400",
        payload={
            "model": "deepseek-chat",
            # 没有 messages
            "max_tokens": 5,
        },
    )

    # ── 4. 无效的参数值 (400) ─────────────────────────
    try_request(
        "✗ temperature 超出范围 → 期望 400",
        payload={
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": "Hi"}],
            "temperature": 99.0,  # 正常范围是 0-2
        },
    )

    # ── 5. 请求体格式错误 ─────────────────────────────
    print(f"\n{'─' * 55}")
    print(f"  ✗ 发送无效 JSON → 期望 400")
    print(f"{'─' * 55}")
    try:
        resp = requests.post(
            URL,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
            data="this is not json{{{",  # 无效 JSON
            timeout=10,
        )
        print(f"  Status: {resp.status_code}")
        print(f"  响应: {resp.text[:300]}")
    except Exception as e:
        print(f"  错误: {e}")

    # ── 6. 超短 timeout ──────────────────────────────
    print(f"\n{'─' * 55}")
    print(f"  ✗ 超短 timeout (0.001秒) → 期望 timeout")
    print(f"{'─' * 55}")
    try:
        resp = requests.post(
            URL,
            headers=HEADERS,
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": "写一篇1000字的文章"}],
                "max_tokens": 1000,
            },
            timeout=0.001,  # 极短 timeout
        )
        print(f"  Status: {resp.status_code}")
    except requests.exceptions.Timeout:
        print(f"  ✓ 触发 timeout（客户端超时，不是服务器错误）")
    except requests.exceptions.ConnectionError:
        print(f"  ✓ 连接超时（还没来得及建立连接）")

    # ── 总结 ──────────────────────────────────────────
    print(f"\n{'=' * 55}")
    print("  错误处理速查表")
    print(f"{'=' * 55}")
    print("""
  状态码  含义              可重试？  怎么处理
  ─────  ────────────────  ────────  ──────────────────────
  400    请求格式错误       否        检查请求体、参数值
  401    认证失败          否        检查 API key
  403    权限不足          否        检查 key 的权限范围
  404    资源不存在        否        检查 URL 和 model 名
  429    请求太多 (限流)    是 ✓      等待后重试，看 Retry-After
  500    服务器内部错误     是 ✓      等待后重试
  502    网关错误          是 ✓      等待后重试
  503    服务不可用        是 ✓      等待后重试

  重试策略（429/5xx）：
  1. 读取 Retry-After header，按要求等待
  2. 如果没有 Retry-After，用指数退避：1s → 2s → 4s → 8s
  3. 设置最大重试次数（通常 3-5 次）

  调试步骤：
  1. 先看状态码 → 定位大方向
  2. 读错误响应的 message → 具体原因
  3. 检查请求 → payload、header、URL 是否正确
  4. 查文档 → 确认参数要求
""")


if __name__ == "__main__":
    main()
