# LangGraph chatbot with tools from an MCP server

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ronihorowitz/mcp-example/blob/main/mcp-search-chatbot.ipynb)

A follow-up to the Gradio chatbot in the `chatbot` repository. The chatbot gets its tools
from an external MCP server, [Tavily's hosted server](https://docs.tavily.com/documentation/mcp),
and the model uses them in the middle of a normal conversation:

- `tavily_search` for anything current: weather, forecasts, news.
- `tavily_extract` to read a web page the user pastes.

The notebook connects with LangChain's MCP connector (`from langchain.mcp import MCPAdapter`,
installed with `langchain[mcp]`). It replaces the archived `langchain-mcp-adapters` package
(`MultiServerMCPClient`). The graph is the previous notebook's chatbot plus a `ToolNode`,
`tools_condition` and an in-memory checkpointer. Gradio shows each MCP tool call as a small
collapsible note above the answer.

## Running it

Colab secrets (key icon in the left sidebar), with notebook access enabled:

- `OPENAI_API_KEY`
- `TAVILY_API_KEY`: free at [app.tavily.com](https://app.tavily.com)

Then run the cells in order.

To open it from GitHub in Colab, use the link at the top, or **File → Open notebook → GitHub**,
enter `ronihorowitz/mcp-example`, then choose `mcp-search-chatbot.ipynb`.

## Files

- `mcp-search-chatbot.ipynb`: the Colab notebook (outputs cleared).
- `prompts/mcp-search-chatbot.txt`: the prompt that builds the notebook.
- `AGENTS.md`: guidelines for coding agents working on this repository.
- `docs/`: the design and the implementation plan.
