"""
Raw OpenAI-SDK + MCP agent for agent-browser, driven by NVIDIA-hosted
Nemotron. No LangChain.

MCP (the protocol agent-browser's `mcp` command speaks) doesn't know or care
which model is driving the loop -- it just exposes tools (open, snapshot,
click, fill, ...) over stdio. This script:
  1. Launches `agent-browser mcp` as a subprocess (stdio transport).
  2. Lists its tools and converts them into the OpenAI-style
     {"type": "function", "function": {...}} schema Nemotron expects.
  3. Runs a loop: send messages + tools to Nemotron -> if it returns
     tool_calls, execute them against the real MCP server -> feed results
     back -> repeat until Nemotron returns a final text answer.

Requirements:
  uv sync        (see pyproject.toml / uv.lock)

Prerequisites:
  npm install -g agent-browser
  agent-browser install

Setup:
  Put your key in .env (copy .env.example -> .env and fill it in):
    NVIDIA_API_KEY=nvapi-...

Usage:
  uv run python agent.py "go to example.com and tell me the page title"
"""

import asyncio
import sys
import os
import json
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()  # reads NVIDIA_API_KEY from a local .env file, if present

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "log.txt")


def log(line: str = "", also_print: bool = False):
    """Append one line to logs/log.txt, with a timestamp. Creates logs/ on first use."""
    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {line}\n")
    if also_print:
        print(line)


# NVIDIA's OpenAI-compatible endpoint. Any other OpenAI-compatible Nemotron
# deployment (self-hosted NIM, enterprise gateway, vLLM, etc.) works the same
# way -- just change NVIDIA_BASE_URL and MODEL.
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
MODEL = os.getenv("MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
MAX_TURNS = int(os.getenv("MAX_TURNS", 20))


def mcp_tools_to_openai_format(mcp_tools):
    """Convert MCP tool definitions into the OpenAI `tools` schema Nemotron expects.

    Different versions of the `mcp` SDK have named this field `inputSchema`
    (camelCase, matching the wire protocol) or `input_schema` (snake_case,
    matching Python convention). Try both so this doesn't break on a
    dependency upgrade.
    """
    converted = []
    for t in mcp_tools:
        schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None)
        converted.append(
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": schema,
                },
            }
        )
    return converted


async def run_agent(task: str):
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        print("ERROR: set NVIDIA_API_KEY (in your environment or in a .env file).")
        sys.exit(1)

    client = OpenAI(base_url=NVIDIA_BASE_URL, api_key=api_key)

    server_params = StdioServerParameters(
        command="agent-browser",
        args=["mcp"],
    )

    log("=" * 70)
    log(f"NEW RUN", also_print=False)
    log(f"USER TASK: {task}", also_print=False)

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            openai_tools = mcp_tools_to_openai_format(tools_result.tools)
            print(f"Loaded {len(openai_tools)} tools from agent-browser MCP server.\n")
            log(f"Loaded {len(openai_tools)} tools: "
                f"{[t['function']['name'] for t in openai_tools]}")

            messages = [{"role": "user", "content": task}]

            for turn in range(MAX_TURNS):
                log(f"--- Turn {turn + 1} ---")
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=openai_tools,
                    stream=False,  # this endpoint defaults to stream=True server-side;
                                    # force non-streaming so the OpenAI client parses
                                    # a plain JSON response instead of an SSE stream
                )

                choice = response.choices[0]
                msg = choice.message

                # Record the assistant turn (text and/or tool calls).
                messages.append(msg.model_dump(exclude_unset=True))

                if msg.content:
                    print(f"[nemotron] {msg.content}")
                    log(f"MODEL TEXT: {msg.content}")

                if not msg.tool_calls:
                    # Final answer, no more tool calls requested.
                    log(f"FINAL ANSWER: {msg.content}")
                    break

                for tool_call in msg.tool_calls:
                    name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments or "{}")

                    print(f"[tool call] {name}({args})")
                    log(f"TOOL CALL: {name}")
                    log(f"  INPUT: {json.dumps(args, ensure_ascii=False)}")
                    try:
                        result = await session.call_tool(name, args)
                        output_text = "\n".join(
                            c.text for c in result.content if hasattr(c, "text")
                        )
                    except Exception as e:
                        output_text = f"ERROR calling tool: {e}"

                    print(f"[tool result] {output_text[:500]}")
                    log(f"  OUTPUT: {output_text}")

                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": output_text,
                        }
                    )
            else:
                print("\n[stopped: hit MAX_TURNS safety cap]")
                log("STOPPED: hit MAX_TURNS safety cap")

    log(f"RUN COMPLETE. Full log at: {LOG_FILE}")
    log("=" * 70 + "\n")
    print(f"\n--- done --- (full log written to {LOG_FILE})")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: uv run python agent.py "your browsing task in plain english"')
        sys.exit(1)

    task_text = " ".join(sys.argv[1:])
    asyncio.run(run_agent(task_text))
