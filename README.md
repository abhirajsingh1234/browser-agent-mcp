<p align="center">
  <img src="./assets/header.svg" alt="Browser Agent MCP" width="100%" />
</p>

<h1 align="center">Browser Agent MCP</h1>

<p align="center">
  An autonomous agent that uses a <b>Browser MCP (Model Context Protocol)</b> server to navigate,
  interact with, and crawl live websites in real time.
</p>

<p align="center">
  <img alt="status" src="https://img.shields.io/badge/status-active-success">
  <img alt="protocol" src="https://img.shields.io/badge/protocol-MCP-38BDF8">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-informational">
</p>

---

## Overview

**Browser Agent MCP** connects an LLM-driven agent to a Browser MCP server, giving it the ability to control a real (or headless) browser through standardized MCP tool calls — navigating pages, clicking elements, filling forms, scrolling, and extracting content — without any site-specific scraping code.

The agent reasons about a given task, decides which MCP tools to invoke (e.g. `navigate`, `click`, `extract_text`, `screenshot`), and uses the results to decide its next action, continuing autonomously until the task is complete.

## Key Capabilities

| Capability | Description |
|---|---|
| **Live navigation** | Opens and interacts with real, rendered web pages |
| **Autonomous crawling** | Follows links across pages/domains based on the task goal |
| **Content extraction** | Retrieves text, tables, links, and structured data |
| **Tool-based control** | All browser actions are exposed as discrete MCP tools |
| **Model-agnostic** | Works with any MCP-compatible agent/LLM runtime |

## Architecture

```
 ┌──────────────┐        MCP Protocol        ┌───────────────────┐
 │    Agent      │ ─────────────────────────▶ │   Browser MCP      │
 │ (LLM-driven)  │ ◀───────────────────────── │   Server             │
 └──────────────┘        Tool calls/results   └───────────────────┘
                                                        │
                                                        ▼
                                              ┌──────────────────┐
                                              │  Browser Instance │
                                              │ (headless / real) │
                                              └──────────────────┘
```

1. The agent receives a natural-language task.
2. It selects and calls the appropriate MCP tool exposed by the Browser MCP server.
3. The server executes the action in a real browser and returns the result.
4. The agent incorporates the result and repeats until the task is complete.

## Getting Started

### Prerequisites

- Node.js 18+ (or your agent runtime's required version)
- An MCP-compatible agent/client framework
- A running Browser MCP server instance

### Installation

```bash
git clone https://github.com/<your-username>/browser-agent-mcp.git
cd browser-agent-mcp
npm install
```

### MCP Configuration

Register the Browser MCP server with your agent's MCP configuration:

```json
{
  "mcpServers": {
    "browser": {
      "command": "npx",
      "args": ["-y", "@your-org/browser-mcp-server"]
    }
  }
}
```

### Running the Agent

```bash
npm run agent -- "Go to example.com and summarize the homepage"
```

## Project Structure

```
browser-agent-mcp/
├── assets/
│   └── header.svg          # README banner
├── src/
│   ├── agent.ts             # Core agent orchestration logic
│   ├── mcp-client.ts         # MCP server connection handling
│   └── tasks/                 # Example task definitions
├── config/
│   └── mcp.config.json
├── README.md
└── package.json
```

## Example Use Cases

- Summarizing content from one or more web pages
- Monitoring a site for changes
- Extracting structured data (pricing, listings, tables) from a target site
- Automated QA of a web flow (navigate → fill form → submit → verify)

## Roadmap

- [ ] Configurable crawl depth and domain scoping
- [ ] Rate limiting / politeness delays between requests
- [ ] Structured export to JSON/CSV
- [ ] Session persistence and retry handling for flaky pages
- [ ] Pluggable extraction strategies per site type

## Responsible Use

This project is intended for legitimate automation and research use cases. When crawling:

- Respect each site's `robots.txt` and terms of service
- Apply reasonable rate limits to avoid overloading target servers
- Avoid collecting personal or sensitive data without authorization

## Contributing

Contributions are welcome. Please open an issue to discuss significant changes before submitting a pull request.

## License

Distributed under the [MIT License](./LICENSE).