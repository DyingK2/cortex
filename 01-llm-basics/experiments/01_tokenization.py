"""
实验 01 — Tokenization 可视化

用 tiktoken（OpenAI 的 BPE tokenizer）对不同类型的文本进行 tokenize，
直观观察 token 是怎么切分的。

依赖：pip install tiktoken

观察要点：
- 同样语义的中文 vs 英文，token 数差多少？
- 代码是怎么被切分的？空格和换行算 token 吗？
- 常见词 vs 罕见词的 token 数差异
- token 数和 API 成本的关系
"""

import tiktoken


def show_tokens(text: str, encoding: tiktoken.Encoding) -> None:
    """可视化一段文本的 tokenization 结果。"""
    tokens = encoding.encode(text)
    decoded = [encoding.decode([t]) for t in tokens]

    print(f"原文: {text!r}")
    print(f"Token 数: {len(tokens)}")
    print(f"Token IDs: {tokens}")
    print(f"Token 拆分: {decoded}")
    print()


def main():
    # cl100k_base 是 GPT-4 / GPT-3.5 使用的 tokenizer
    # 也是 DeepSeek 等 OpenAI 兼容模型常参考的格式
    enc = tiktoken.get_encoding("cl100k_base")

    # ── 1. 中文 vs 英文 ──────────────────────────────────
    print("=" * 60)
    print("1. 中文 vs 英文：同样语义，token 数差异")
    print("=" * 60)

    show_tokens("Large language models are changing the world.", enc)
    show_tokens("大型语言模型正在改变世界。", enc)

    # ── 2. 常见词 vs 罕见词 ──────────────────────────────
    print("=" * 60)
    print("2. 常见词 vs 罕见词")
    print("=" * 60)

    show_tokens("the", enc)
    show_tokens("hello", enc)
    show_tokens("tokenization", enc)
    show_tokens("pneumonoultramicroscopicsilicovolcanoconiosis", enc)

    # ── 3. 代码 ──────────────────────────────────────────
    print("=" * 60)
    print("3. 代码的 tokenization")
    print("=" * 60)

    show_tokens("def hello_world():", enc)
    show_tokens("    print('Hello, World!')", enc)
    show_tokens("import numpy as np", enc)

    # ── 4. 特殊字符和数字 ────────────────────────────────
    print("=" * 60)
    print("4. 特殊字符和数字")
    print("=" * 60)

    show_tokens("12345", enc)
    show_tokens("3.14159265358979", enc)
    show_tokens("🤖🧠💡", enc)
    show_tokens("hello@example.com", enc)

    # ── 5. 成本估算 ──────────────────────────────────────
    print("=" * 60)
    print("5. Token 数 → 成本估算")
    print("=" * 60)

    sample_text = (
        "Explain the transformer architecture in detail, "
        "including self-attention mechanisms, positional encoding, "
        "and how the model processes input sequences in parallel."
    )
    tokens = enc.encode(sample_text)
    print(f"示例 prompt: {sample_text!r}")
    print(f"Token 数: {len(tokens)}")
    print()

    # DeepSeek V3 定价参考 (2024)
    # Input: ¥1 / 1M tokens, Output: ¥2 / 1M tokens
    input_price_per_m = 1.0  # ¥/M tokens
    print("DeepSeek V3 成本估算（参考价）:")
    print(f"  Input:  {len(tokens)} tokens × ¥{input_price_per_m}/M = ¥{len(tokens) * input_price_per_m / 1_000_000:.6f}")
    print(f"  如果发送 1000 次: ¥{len(tokens) * 1000 * input_price_per_m / 1_000_000:.4f}")
    print()
    print("关键直觉：单次调用极其便宜，但高频调用会积累。")
    print("中文比英文 token 数更多 → 中文调用稍贵。")


if __name__ == "__main__":
    main()
