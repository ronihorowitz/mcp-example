# MCP Search Chatbot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Colab notebook: LangGraph chatbot + Gradio UI whose tools (`tavily_search`, `tavily_extract`) come from Tavily's hosted MCP server.

**Architecture:** Notebook 3 of `chatbot/` (StateGraph, InMemorySaver, `gr.ChatInterface`, `thread_id = request.session_hash`) plus: `MCPAdapter(url).list_tools()` filtered to two tools, `model.bind_tools`, `ToolNode` + `tools_condition`, async nodes.

**Tech Stack:** Python 3.12, `langgraph`, `langchain[mcp]` (`langchain.mcp.MCPAdapter`), `langchain-openai`, `gradio`.

**Spec:** `docs/2026-12-05-mcp-search-chatbot-design.md`

## Global Constraints
- Model `openai:gpt-6-luna` via `init_chat_model`.
- Server URL `https://mcp.tavily.com/mcp/?tavilyApiKey=<key>`; the URL/key is never printed.
- Keys from Colab secrets `OPENAI_API_KEY`, `TAVILY_API_KEY`.
- Notebook outputs cleared; all code inline (no repo imports).

## Review Focus
- MCP tool returns an error (bad key, quota) → model gets an error ToolMessage and tells the user; app does not crash.
- Question needing no lookup ("What is a cold front?") → answered without a tool call, no tool note shown.
- Two browser sessions → separate conversations.
- Follow-up referencing an earlier search ("and the day after?") → uses checkpointed history.
- Relative dates ("tomorrow") → today's date is in the system prompt.

---

### Task 1: Verify the connector API locally
- [ ] In a scratch venv, `pip install langgraph "langchain[mcp]" langchain-openai gradio`; confirm `from langchain.mcp import MCPAdapter` imports and `list_tools()` exists; record installed versions.
- [ ] If a Tavily key is available, list the server's tool names and confirm `tavily_search`, `tavily_extract` exist.

### Task 2: Build `mcp-search-chatbot.ipynb` and `README.md`
**Files:** Create `scripts/build_notebook.py` (writes the notebook from cell sources), `mcp-search-chatbot.ipynb`, `README.md`.

**Interfaces (notebook globals):** `tools: list[BaseTool]`, `graph` (compiled, async), `async def chat(message: str, history, request: gr.Request) -> list[gr.ChatMessage] | str`, `tool_notes(messages) -> list[gr.ChatMessage]`.

- [ ] Cells: intro markdown → `%pip install` → secrets → MCP connect + print tool names/descriptions → markdown on MCP → graph → markdown on Gradio → Gradio app.
- [ ] `chat` returns tool notes (`gr.ChatMessage(role="assistant", content=args, metadata={"title": "Used <tool>"})`) for tool calls made this turn, followed by the final answer.
- [ ] Run `python scripts/build_notebook.py`.

### Task 3: Validate
- [ ] `nbformat.validate`, outputs empty, every code cell (except `%pip`/Colab cells) compiles.
- [ ] Local smoke run of the graph code (Colab cells stubbed with env vars) if keys are available: one tool question, one no-tool question, check tool notes.
- [ ] Commit and push.
