"""Run an AssetOpsBench MCP server over HTTP and log every tool call.

Task-local and trusted: it runs in the MCP service containers, which the agent
reaches only through MCP. It wraps the server's tool manager, so it records what
the server actually received and returned, independent of the agent or harness.
The log feeds a diagnostic in the verifier (was the evidence retrieved before the
decision?); the reward does not depend on it.

Usage: same arguments as `python -m servers.http`; MCP_CALL_LOG names the log file.
"""

import importlib
import json
import os
import sys
import time
from pathlib import Path

LOG = Path(os.environ["MCP_CALL_LOG"])
MAX_LINE = 1_000_000


def compact(result):
    """The structured part of a converted FastMCP result; telemetry rows reduced to their timestamps."""
    structured = None
    if isinstance(result, tuple) and len(result) == 2:
        structured = result[1]
    elif isinstance(result, dict):
        structured = result
    else:
        try:
            text = next(getattr(b, "text", None) for b in result)
            structured = json.loads(text) if text else None
        except (StopIteration, TypeError, ValueError):
            structured = None
    if isinstance(structured, dict) and set(structured) == {"result"} and isinstance(structured["result"], dict):
        structured = structured["result"]
    if isinstance(structured, dict) and isinstance(structured.get("observations"), list):
        structured = dict(structured, observations=[o.get("timestamp") for o in structured["observations"]
                                                     if isinstance(o, dict)])
    return structured


def main():
    server = sys.argv[sys.argv.index("--server") + 1]
    manager = importlib.import_module(f"servers.{server}.main").mcp._tool_manager
    original = manager.call_tool
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.touch()  # an empty log then means "no calls", not "no log"

    async def logged(name, arguments, *args, **kwargs):
        record = {"t": time.time(), "server": server, "tool": name, "arguments": arguments}
        try:
            result = await original(name, arguments, *args, **kwargs)
            record["result"] = compact(result)
            return result
        except Exception as exc:
            record["exception"] = f"{type(exc).__name__}: {exc}"[:300]
            raise
        finally:
            line = json.dumps(record, default=str)
            if len(line) > MAX_LINE:
                record["result"] = {"truncated": True}
                line = json.dumps(record, default=str)
            with LOG.open("a") as fh:
                fh.write(line + "\n")

    manager.call_tool = logged
    from servers import http  # same module objects, so the patched tool manager is the one served
    http.main()


if __name__ == "__main__":
    main()
