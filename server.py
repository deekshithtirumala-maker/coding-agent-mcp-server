
import os
import subprocess
from pathlib import Path
from starlette.middleware.cors import CORSMiddleware

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings


mcp = FastMCP(
    "Laptop Terminal",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)

ROOT = Path(os.environ.get(
    "MCP_WORKSPACE",
    str(Path.home() / "mcp-workspace")
)).resolve()

ROOT.mkdir(parents=True, exist_ok=True)

def get_path(p):
    p = (ROOT / p).resolve()

    if not p.is_relative_to(ROOT):
        raise ValueError("Access outside workspace denied")

    return p


@mcp.tool()
def list_files(path: str = ".") -> list:
    """List files and directories in the workspace."""
    p = get_path(path)

    if not p.is_dir():
        raise ValueError("Not a directory")

    return [
        {
            "name": f.name,
            "is_dir": f.is_dir()
        }
        for f in p.iterdir()
    ]


@mcp.tool()
def read_file(path: str) -> str:
    """Read a text file."""
    p = get_path(path)
    return p.read_text(encoding="utf-8")


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Create or overwrite a file."""
    p = get_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Written: {p.name}"


@mcp.tool()
def run_command(cmd: str, args: list[str] = []) -> str:
    """
    Run approved commands inside the workspace.
    Python scripts must be inside the workspace.
    """
    allowed = {
        "python",
        "python3",
        "git",
        "pytest",
    }

    if cmd not in allowed:
        return "Command not allowed"

    if cmd in ("python", "python3"):
        if not args:
            return "Specify a Python script."

        script = get_path(args[0])

        if not script.is_file() or script.suffix != ".py":
            return "Only existing Python scripts inside workspace are allowed."

        args = [str(script), *args[1:]]

    if cmd == "git":
        if not args or args[0] not in ("status", "diff", "log"):
            return "Only git status, diff and log are allowed."

    if cmd == "pytest" and args:
        for a in args:
            if a.startswith("-") and a not in (
                "-q", "-v", "-x", "--tb=short"
            ):
                return "Unsupported pytest option."

    try:
        res = subprocess.run(
            [cmd, *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            shell=False
        )

        return (
            f"Exit code: {res.returncode}\n"
            f"STDOUT:\n{res.stdout}\n"
            f"STDERR:\n{res.stderr}"
        )

    except subprocess.TimeoutExpired:
        return "Command timed out after 60 seconds."


import hmac
import uvicorn

# TOKEN = os.environ["MCP_TOKEN"]
TOKEN = "test-token"

class AuthApp:
    def __init__(self, app, token):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            hdr = dict(scope.get("headers", []))
            auth = hdr.get(b"authorization", b"").decode()

            if not hmac.compare_digest(
                auth,
                f"Bearer {self.token}"
            ):
                body = b"Unauthorized"
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"text/plain"),
                    ],
                })
                await send({
                    "type": "http.response.body",
                    "body": body,
                })
                return

        await self.app(scope, receive, send)


app = mcp.streamable_http_app()
# app = AuthApp(app, TOKEN)
app = CORSMiddleware(
    app,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"]
)
if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )
