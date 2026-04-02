# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Cortex** is an LLM playground — hands-on experimentation with LLM APIs and tools, building mental models from token-level basics to agent architectures. The goal is to understand the full LLM capability stack (prompt → API → tool use → agent → harness) well enough to design original AI use cases, not just follow tutorials.

## Learning Phases

```
Phase 1   LLM Basics             "what it is"
Phase 2   API & Authentication   "how to access it"
Phase 3   Prompt Engineering     "how to instruct it"
Phase 4   Tool Use               "how it calls tools"          ← key turning point
Phase 5   Agent Loop             "how it loops autonomously"
Phase 6   Extended Thinking      "how it reasons"
Phase 7   MCP                    "how tools are standardized"
Phase 8   Harness & Skills       "how to customize AI tools"
Phase 9   Agent SDK              "how to build custom agents"
Phase 10  Interpretability       "what it thinks inside"
```

Phase 1-3 are foundations. Phase 4-6 are core capabilities. Phase 7-9 are engineering practice. Phase 10 is frontier exploration.

### Phase Highlights

- **Phase 2 — API & Authentication:** API key provisioning, session auth → API key conversion, API formats (OpenAI-compatible vs Anthropic native vs Google), rate limits, pricing, model selection.
- **Phase 3 — Prompt Engineering:** System prompts, structured prompting, few-shot, chain-of-thought. How to reliably get the output you want.
- **Phase 8 — Harness & Skills:** Claude Code customization — CLAUDE.md, hooks, skills, settings, memory system. How to shape the AI's behavior to fit your workflow.

## Tech Stack

- **Language:** Python for experiments and scripts, TypeScript for tooling (MCP servers, Claude Code ecosystem)
- **API providers:**
  - DeepSeek — OpenAI-compatible, China mainland direct access, cheap for experimentation (primary)
  - Gemini — via Google AI Studio (Gemini Pro subscription)
  - Claude — via Claude Code / Pro subscription
- **Agent framework:** Qwen-Agent (Phase 9)
- **Conceptual reference:** Anthropic docs / Academy
- **MCP project:** Companion repo [obsidian-mcp-server](related Obsidian-AI-Bridge project) for Phase 7

## Repository Structure

Each phase gets a numbered directory when started. Within each phase:

```
<NN>-<topic>/
├── README.md       # study guide: core questions, concepts, resources
└── experiments/    # runnable code, API call scripts, observations
```

## Content Guidelines

- Experiments must be self-contained and runnable. Each script should include setup instructions if dependencies are needed.
- API keys are loaded from environment variables, never hardcoded.
- Write in Chinese (technical terms in English). Keep code, API fields, and function names in English.
- Every experiment should have a clear "what to observe" note — the point is building mental models, not just getting output.
- No frameworks in early phases (Phase 1-4). Use raw HTTP (`requests` / `curl`) to see the full request/response cycle.

## Commit Style

Conventional Commits: `feat:`, `fix:`, `docs:`, `chore:`. Atomic, one concern per commit.
