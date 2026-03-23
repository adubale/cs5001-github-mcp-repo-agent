from typing import Any, Dict
import requests
from config import MCP_PORT


class MCPClient:
    def __init__(self, port: int = MCP_PORT) -> None:
        self.base = f"http://127.0.0.1:{port}"

    def call(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base}/mcp/call",
            json={"tool": tool, "args": args},
            timeout=120,
        )
        try:
            resp.raise_for_status()
        except requests.HTTPError as e:
            try:
                detail = resp.json()
            except ValueError:
                detail = resp.text
            raise RuntimeError(f"MCP call failed for tool '{tool}': {detail}") from e
        return resp.json()