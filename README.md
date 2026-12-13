# Terminal MCP Server

A local FastMCP terminal workspace server with restricted file operations and command execution.

## Features

- List, read, and write files inside the workspace
- Run approved `python`, `git`, and `pytest` commands
- MCP over Streamable HTTP
- CORS and bearer authentication middleware support
- Optional Cloudflare tunnel via `cloudflared.exe`

## Requirements

- Python 3.9+
- `fastmcp`
- `fastapi`
- `starlette`
- `uvicorn`

## Installation

```powershell
python -m venv venv
venv\Scripts\activate
pip install fastmcp fastapi starlette uvicorn