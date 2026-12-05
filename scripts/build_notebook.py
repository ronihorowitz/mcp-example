"""Write mcp-search-chatbot.ipynb from the cell sources below (outputs cleared).

Run: python scripts/build_notebook.py
"""

from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "mcp-search-chatbot.ipynb"

CELLS = [
    ("md", """\
# LangGraph chatbot with tools from an MCP server

The Gradio chatbot from the previous notebooks, now with **tools**. The tools are not
written in this notebook. They come from an external **MCP server**: Tavily's hosted
web-search server. We connect to its URL, the server tells us which tools it offers,
and LangChain turns them into ordinary tools the model can call.

The model decides by itself when to use them. Ask "Will it rain in Tel Aviv tomorrow?"
and it searches the web. Ask "What is a cold front?" and it answers directly.

Before running, add two keys to Colab secrets (the key icon in the left sidebar) and
enable notebook access for both:

- `OPENAI_API_KEY`: your OpenAI key.
- `TAVILY_API_KEY`: a free key from [app.tavily.com](https://app.tavily.com).

Run the cells in order, then use the chat interface or the link shown by Gradio."""),
    ("code", """%pip install -q langgraph "langchain[mcp]" langchain-openai gradio"""),
    ("code", """\
import os
from google.colab import userdata

os.environ["OPENAI_API_KEY"] = userdata.get("OPENAI_API_KEY")
os.environ["TAVILY_API_KEY"] = userdata.get("TAVILY_API_KEY")"""),
    ("md", """\
## Connect to the MCP server

`MCPAdapter` is LangChain's MCP connector. Give it the server's URL and call
`list_tools()`: it connects, asks the server which tools it has, and returns each one
as a LangChain tool. When the model calls one of these tools, the call goes over the
network to Tavily's server, which runs it and sends back the result.

Tavily's server offers several tools. We keep two:

- `tavily_search`: search the web (weather, news, anything current).
- `tavily_extract`: read the content of a web page from its URL.

The Tavily key is part of the URL, so never print or share the URL.
Importing `langchain.mcp` shows a `LangChainBetaWarning`: the module is new and its API
may still change. It is safe to ignore here."""),
    ("code", """\
from langchain.mcp import MCPAdapter

TAVILY_MCP_URL = f"https://mcp.tavily.com/mcp/?tavilyApiKey={os.environ['TAVILY_API_KEY']}"

all_tools = await MCPAdapter(TAVILY_MCP_URL).list_tools()
tools = [tool for tool in all_tools if tool.name in {"tavily_search", "tavily_extract"}]

print("The server offers:", [tool.name for tool in all_tools])
for tool in tools:
    print(f"\\n{tool.name}: {tool.description[:200]}...")"""),
    ("md", """\
## The graph

Compared with the previous notebook, the graph gets a second node and a loop:

- `chatbot` calls the model. `bind_tools` tells the model which tools exist, and the
  model may reply with a **tool call** instead of an answer.
- `tools` is LangGraph's prebuilt `ToolNode`. It runs the tool calls (here, by calling
  the MCP server) and adds the results to the conversation as tool messages.
- `tools_condition` routes after `chatbot`: to `tools` if the model asked for a tool,
  otherwise to the end. After `tools`, the graph goes back to `chatbot`, which reads
  the results and writes the answer.

MCP tools are asynchronous, so the node is `async` and we run the graph with
`ainvoke`. Today's date goes into the system message so "tomorrow" means something.
With `handle_tool_errors=True`, a failed tool call (for example a wrong key) becomes a
message the model can explain, instead of an exception."""),
    ("code", """\
from datetime import date
from typing import Annotated
from typing_extensions import TypedDict

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

model = init_chat_model("openai:gpt-6-luna").bind_tools(tools)


def system_message():
    return SystemMessage(
        f"Today is {date.today():%A, %B %d, %Y}. You are a friendly assistant. "
        "For anything current or local, such as weather, forecasts, news, prices or "
        "events, use tavily_search. When the user gives a URL, use tavily_extract to "
        "read it. Answer general knowledge questions directly, without tools. "
        "When you used search results, briefly mention your sources."
    )


class State(TypedDict):
    messages: Annotated[list, add_messages]


async def chatbot(state: State):
    reply = await model.ainvoke([system_message()] + state["messages"])
    return {"messages": [reply]}


builder = StateGraph(State)
builder.add_node("chatbot", chatbot)
builder.add_node("tools", ToolNode(tools, handle_tool_errors=True))
builder.add_edge(START, "chatbot")
builder.add_conditional_edges("chatbot", tools_condition)
builder.add_edge("tools", "chatbot")
graph = builder.compile(checkpointer=InMemorySaver())"""),
    ("md", """\
## Try it without the interface

Before adding Gradio, run one question and print every message the graph produced.
You should see the model's tool call, the tool message with the search results from
the MCP server, and the final answer."""),
    ("code", """\
config = {"configurable": {"thread_id": "test"}}
result = await graph.ainvoke({"messages": [HumanMessage("Will it rain in Tel Aviv tomorrow?")]}, config)

for message in result["messages"]:
    message.pretty_print()"""),
    ("md", """\
## Web chat

As in the previous notebook, Gradio calls `chat(message, history, request)` for each
turn, we send only the new message, and `request.session_hash` is the `thread_id`.

New here: the reply shows the tool calls made in this turn as small collapsible notes
("Used tavily_search (MCP)") above the answer, so you can see when the model went to
the MCP server and with which arguments.

Try a forecast, then a follow-up such as "And the day after?". The checkpointer keeps
the conversation, so the model knows which city you mean. Then try a question that
needs no tools and see that no note appears.

References: [LangChain MCP](https://docs.langchain.com/oss/python/langchain/mcp),
[Tavily MCP](https://docs.tavily.com/documentation/mcp) and
[Gradio ChatInterface](https://www.gradio.app/docs/gradio/chatinterface)."""),
    ("code", """\
import json

import gradio as gr
from langchain_core.messages import AIMessage


def this_turn(messages):
    \"\"\"The messages added after the user's latest message.\"\"\"
    turn = []
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break
        turn.insert(0, message)
    return turn


def tool_notes(messages):
    \"\"\"One collapsible note for each tool call the model made.\"\"\"
    notes = []
    for message in messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                notes.append(gr.ChatMessage(
                    content=json.dumps(call["args"], ensure_ascii=False),
                    metadata={"title": f"🔎 Used {call['name']} (MCP)"},
                ))
    return notes


async def chat(message, history, request: gr.Request):
    config = {"configurable": {"thread_id": request.session_hash}}
    result = await graph.ainvoke({"messages": [HumanMessage(message)]}, config)
    answer = gr.ChatMessage(content=result["messages"][-1].text)
    return tool_notes(this_turn(result["messages"])) + [answer]


demo = gr.ChatInterface(
    fn=chat,
    title="Search Chatbot (MCP)",
    description="I can search the web through Tavily's MCP server: weather, news, or any web page. I remember our conversation in this session.",
    examples=[
        "Will it rain in Tel Aviv tomorrow?",
        "What's in the news about AI today?",
        "Summarize this page: https://en.wikipedia.org/wiki/Model_Context_Protocol",
        "What is a cold front?",
    ],
    cache_examples=False,
)

demo.launch()"""),
]


def build():
    notebook = new_notebook()
    notebook.cells = [
        new_markdown_cell(source) if kind == "md" else new_code_cell(source)
        for kind, source in CELLS
    ]
    notebook.metadata = {
        "colab": {"provenance": []},
        "kernelspec": {"display_name": "Python 3", "name": "python3"},
        "language_info": {"name": "python"},
    }
    nbformat.validate(notebook)
    nbformat.write(notebook, NOTEBOOK)
    print(f"Wrote {NOTEBOOK.name} ({len(notebook.cells)} cells)")


if __name__ == "__main__":
    build()
