# MCP search chatbot: design

## Intent
The next course example after `chatbot/3-gradio-interface.ipynb`. Students see that an
**external MCP server's tools plug straight into a LangGraph chatbot**: connect to a URL,
the tools appear, and the model uses them mid-conversation when it needs fresh facts
(weather, news, a web page). Students consume an MCP server; they do not build one.

## Goals
- One Colab notebook, same shape as notebook 3 (one graph, in-memory checkpointer, Gradio
  `ChatInterface`, `thread_id` from `request.session_hash`), plus the MCP tools.
- Tools come from Tavily's hosted MCP server: `tavily_search` and `tavily_extract`.
- Conversation stays natural: the model answers from its own knowledge when it can and
  calls a tool only when it needs current or page-specific information.

## Non-goals
- Writing an MCP server, local (stdio) servers, multiple servers, OAuth.
- Streaming, a database checkpointer, LangSmith.

## Anti-goals
- The Tavily key must never be printed or shown (it travels in the server URL).
- No extra abstraction beyond notebook 3: the MCP part should read as a few new lines.

## Approaches considered
- **A: use a hosted MCP server only (picked).** Tavily's hosted server, no server code.
  Simplest; one lesson: "a URL becomes tools".
- B: hosted Tavily plus a small Open-Meteo weather server written in the notebook.
  Rejected: building a server is out of scope for now.

## Decided
- Connector: Tavily's hosted MCP server at `https://mcp.tavily.com/mcp/?tavilyApiKey=...`.
- Keys from Colab secrets: `OPENAI_API_KEY`, `TAVILY_API_KEY` (free Tavily account).

## Calls (approved)
1. **Connector library: `langchain[mcp]` (`from langchain.mcp import MCPAdapter`).** The older
   `langchain-mcp-adapters` (`MultiServerMCPClient`) was archived in Sep 2026 and LangChain
   moved MCP support into `langchain.mcp`. It's marked beta (a `LangChainBetaWarning` on
   import, which the notebook mentions). Code: `tools = await MCPAdapter(url).list_tools()`
   (`list_tools()` opens and closes its own connection), then keep only `tavily_search` and
   `tavily_extract`.
2. **Tool listing:** a `show_tools(tools, max_lines=2)` function prints every tool the server
   offers, with its description cut to two lines, then the two we keep. Students see the tools
   came from the server and what the model reads to decide when to call them.
3. **Graph:** explicit `StateGraph` (as in the earlier notebooks): `chatbot` node with
   `model.bind_tools(tools)`, a prebuilt `ToolNode`, `tools_condition`, and an edge
   back from `tools` to `chatbot`. Nodes are async (`ainvoke`) because MCP tools are async-only.
   `ToolNode(tools, handle_tool_errors=True)`, so a failed tool call becomes a message the
   model can explain instead of an exception.
4. **Graph drawing:** right after the graph is built, `display(Image(graph.get_graph().draw_mermaid_png()))`
   draws it as a Mermaid diagram (rendered by mermaid.ink, so it needs internet).
5. **Model:** `init_chat_model("openai:gpt-6-luna")`, same as notebook 3.
6. **System prompt:** a general assistant; use search for anything current (weather,
   forecasts, news, prices), use extract when the user gives a URL, mention sources briefly,
   answer simple knowledge questions directly. Today's date goes into the prompt so
   "tomorrow" works.
7. **Test cell:** before Gradio, one question runs through the graph with every message
   pretty-printed: tool call, tool result, answer.
8. **Gradio:** async `chat` function. When tools were used in the turn, the reply shows a
   small collapsible note first (title "🔎 Used tavily_search (MCP)", the call's arguments
   inside), so students can see the MCP
   call happen in the conversation. Examples: "Will it rain in Tel Aviv tomorrow?",
   "What's in the news about AI today?", "Summarize this page: <url>", and one no-tool
   question ("What is a cold front?"). Launched with `demo.launch(share=False)`: in Colab,
   Gradio's default public share link (gradio.live) made the launch cell hang without ever
   showing the app; `share=False` shows it through Colab's own connection.
9. **Files:** `mcp-search-chatbot.ipynb` (outputs cleared, "Open in Colab" badge at the top),
   `README.md`, `prompts/mcp-search-chatbot.txt` (the prompt that builds the notebook, kept in
   step with it), `AGENTS.md` and a `CLAUDE.md` that imports it. Only the notebook holds code:
   no Python helper files. Repo: public `ronihorowitz/mcp-example`.

## Left to the builder
Exact wording of markdown cells and prompt; how the tool note is formatted.

## Changes after the first version
Asked for after the first build, all now in the notebook: notebook-only repo (the generator
script was removed), the "Open in Colab" badge, `share=False` for Gradio in Colab, the
`show_tools` listing, and the Mermaid drawing of the graph.
