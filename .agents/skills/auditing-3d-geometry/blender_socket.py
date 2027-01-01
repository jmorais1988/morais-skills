"""
blender_socket.py - optional fallback client for legacy localhost socket bridges.

Prefer `blender-mcp` (`execute_blender_code`) when Blender is open with the MCP
add-on, or headless `blender -b file.blend --python ...` for batch audits.
Configure target with `BLENDER_SOCKET_HOST` (default `127.0.0.1`) and
`BLENDER_SOCKET_PORT` (default `9876`).
"""
import json
import os
import socket
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DEFAULT_HOST = os.environ.get("BLENDER_SOCKET_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.environ.get("BLENDER_SOCKET_PORT", "9876"))


def run(code, timeout=300, host=DEFAULT_HOST, port=DEFAULT_PORT):
    payload = json.dumps({"type": "execute", "code": code, "strict_json": False}).encode() + b"\0"
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(timeout)
            s.sendall(payload)
            buf = b""
            while b"\0" not in buf:
                chunk = s.recv(1 << 20)
                if not chunk:
                    break
                buf += chunk
    except ConnectionRefusedError as exc:
        raise ConnectionRefusedError(
            f"Could not connect to Blender socket bridge at {host}:{port}. "
            "Prefer `blender-mcp` (`execute_blender_code`) or headless "
            "`blender -b file.blend --python ...`, or start the socket listener first."
        ) from exc
    return json.loads(buf.split(b"\0")[0].decode())


if __name__ == "__main__":
    code = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else sys.stdin.read()
    r = run(code)
    if r.get("stdout"):
        print(r["stdout"])
    if r.get("stderr"):
        print("STDERR:", r["stderr"])
    if r.get("status") != "ok":
        print("ERROR:", r.get("message"))
    elif r.get("result") is not None:
        print(json.dumps(r["result"], indent=1)[:20000])
