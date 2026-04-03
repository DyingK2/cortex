"""
实验 04 — Streaming 实战

用 raw HTTP 实现 streaming（Server-Sent Events），在终端看到 token 逐个到达。
对比 streaming 和非 streaming 的体验差异。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- stream=true 时，响应格式变成了什么（text/event-stream）
- 每个 chunk 的结构是什么样的（data: {...}）
- 第一个 token 到达的时间 vs 全部完成的时间
- streaming 时 token 统计在哪里（最后一个 chunk）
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

PROMPT = "写一首关于代码的五言绝句（四行，每行五个字）"


def print_section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


# ═════════════════════════════════════════════════════════════
#  非 Streaming 调用
# ═════════════════════════════════════════════════════════════

def call_normal():
    print_section("普通模式（非 Streaming）")

    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": 200,
        "temperature": 0.8,
        "stream": False,  # 默认就是 false
    }

    print(f"发送请求...")
    t0 = time.time()
    resp = requests.post(URL, headers=HEADERS, json=payload, timeout=30)
    t1 = time.time()

    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    usage = data["usage"]

    print(f"（等了 {t1 - t0:.2f} 秒，一次性收到全部内容）\n")
    print(f"回答:\n{text}")
    print(f"\nTokens: input={usage['prompt_tokens']}, output={usage['completion_tokens']}")

    return t1 - t0


# ═════════════════════════════════════════════════════════════
#  Streaming 调用
# ═════════════════════════════════════════════════════════════

def call_streaming():
    print_section("Streaming 模式（逐 token 到达）")

    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": 200,
        "temperature": 0.8,
        "stream": True,  # ← 开启 streaming
    }

    print("发送请求...\n")
    print("─── 实时输出 ───")

    t0 = time.time()
    t_first = None
    chunk_count = 0
    full_text = ""

    # stream=True 告诉 requests 不要等整个响应下载完
    resp = requests.post(URL, headers=HEADERS, json=payload, timeout=30, stream=True)

    # 逐行读取 SSE 流
    for line in resp.iter_lines(decode_unicode=True):
        if not line:
            continue  # 空行是 SSE 的 chunk 分隔符

        # SSE 格式：每行以 "data: " 开头
        if not line.startswith("data: "):
            continue

        data_str = line[6:]  # 去掉 "data: " 前缀

        # 流结束标志
        if data_str == "[DONE]":
            break

        try:
            chunk = json.loads(data_str)
            chunk_count += 1

            # 第一个 chunk 到达的时间
            if t_first is None:
                t_first = time.time()

            delta = chunk["choices"][0].get("delta", {})
            content = delta.get("content", "")

            if content:
                print(content, end="", flush=True)  # 实时打印，不换行
                full_text += content

        except json.JSONDecodeError:
            pass

    t1 = time.time()

    print("\n─── 输出结束 ───\n")

    print(f"统计:")
    print(f"  首个 token 到达: {t_first - t0:.2f} 秒（TTFT — Time To First Token）")
    print(f"  全部完成:       {t1 - t0:.2f} 秒")
    print(f"  收到 {chunk_count} 个 chunk")

    return t1 - t0, t_first - t0 if t_first else 0


# ═════════════════════════════════════════════════════════════
#  对比分析
# ═════════════════════════════════════════════════════════════

def show_raw_chunks():
    """显示原始 SSE chunk 结构"""
    print_section("原始 SSE Chunk 结构（前 3 个）")

    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": "说三个字"}],
        "max_tokens": 20,
        "stream": True,
    }

    resp = requests.post(URL, headers=HEADERS, json=payload, timeout=30, stream=True)

    count = 0
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue

        data_str = line[6:]
        if data_str == "[DONE]":
            print(f"\nChunk: data: [DONE]")
            print("  → 流结束标志")
            break

        print(f"Chunk {count + 1}: {line}")
        try:
            chunk = json.loads(data_str)
            print(f"  解析: {json.dumps(chunk, indent=4, ensure_ascii=False)}")
        except json.JSONDecodeError:
            pass

        count += 1
        if count >= 3:
            print(f"\n  ... (后续 chunk 结构相同，省略)")
            # 读完剩余的流
            for _ in resp.iter_lines():
                pass
            break


def main():
    # 1. 先看原始 chunk 结构
    show_raw_chunks()

    # 2. 普通模式
    normal_time = call_normal()

    # 3. Streaming 模式
    stream_time, ttft = call_streaming()

    # 4. 对比
    print_section("对比总结")
    print(f"""
  普通模式总耗时:   {normal_time:.2f} 秒（用户看到的是空白等待）
  Streaming TTFT:   {ttft:.2f} 秒（用户开始看到文字的时间）
  Streaming 总耗时: {stream_time:.2f} 秒

  关键概念：
  - TTFT (Time To First Token): 用户等多久才看到第一个字
  - 普通模式的 TTFT ≈ 总耗时（必须等全部生成完）
  - Streaming 模式的 TTFT 通常 < 1 秒，用户体验好得多

  什么时候用 Streaming：
  ✓ 交互式聊天界面 → 必须用 streaming
  ✓ 长文本生成 → streaming 让用户能边看边等
  ✗ 后台批处理 → 不需要，普通模式更简单
  ✗ 需要先验证完整输出再显示 → 用普通模式
""")


if __name__ == "__main__":
    main()
