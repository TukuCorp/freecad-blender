"""MCP handshake probe for the SolidCraft headless server.

Spawns `solidcraft-cli mcp --headless`, sends initialize + tools/list +
tools/call version + a solid.box execute + measure, prints each reply.
Usage: python mcp_probe.py <path-to-solidcraft-cli.exe> <allow-dir>
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    cli, allow_dir = sys.argv[1], sys.argv[2]
    proc = subprocess.Popen(
        [cli, "mcp", "--headless", "--allow-path", allow_dir],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )

    def read_msg() -> dict:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError(f"server closed stdout; stderr: {proc.stderr.read()[:2000]}")
        return json.loads(line)

    def send(msg: dict) -> None:
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    def request(rid: int, method: str, params: dict) -> dict:
        send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        while True:
            msg = read_msg()
            if msg.get("id") == rid:
                return msg

    init = request(1, "initialize", {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "freecad-blender-solidcraft-probe", "version": "0.1.0"},
    })
    print("initialize.serverInfo:", json.dumps(init.get("result", {}).get("serverInfo", {})))
    send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

    tools = request(2, "tools/list", {})
    names = [t["name"] for t in tools.get("result", {}).get("tools", [])]
    print(f"tools/list ({len(names)}):", ", ".join(names))

    ver = request(3, "tools/call", {"name": "version", "arguments": {}})
    print("version:", ver.get("result", {}).get("content", [{}])[0].get("text", "")[:200])

    box = request(4, "tools/call", {"name": "execute", "arguments": {
        "command": "solid.box",
        "params": {"length": 50, "width": 40, "height": 30, "body_name": "ProbeBox"},
        "verbose": False,
    }})
    print("execute solid.box isError:", box.get("result", {}).get("isError", False))

    meas = request(5, "tools/call", {"name": "measure", "arguments": {}})
    text = meas.get("result", {}).get("content", [{}])[0].get("text", "")
    total = json.loads(text).get("total", {})
    print(f"measure total.volume_mm3={total.get('volume_mm3')} (expect 60000)")

    out = Path(allow_dir) / "mcp-probe-box.step"
    exp = request(6, "tools/call", {"name": "export", "arguments": {"path": str(out)}})
    print("export isError:", exp.get("result", {}).get("isError", False), "exists:", out.exists(), out.stat().st_size if out.exists() else 0)

    proc.stdin.close()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
    return 0 if total.get("volume_mm3") == 60000 else 1


if __name__ == "__main__":
    raise SystemExit(main())
