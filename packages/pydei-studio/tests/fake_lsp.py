"""A fake language server for test_lsp.py: logs what it receives; flags change its behavior.

Usage: python fake_lsp.py LOG [--slow-init] [--ignore-shutdown] [--stop-reading] [--fail-init].
LOG may hold "{n}": each run
then logs to the first free number, so restarts are told apart.
"""

import json
import os
import sys
import time

from pylsp_jsonrpc.streams import JsonRpcStreamReader, JsonRpcStreamWriter

log = sys.argv[1]
if "{n}" in log:
    n = 1
    while os.path.exists(log.format(n=n)):
        n += 1
    log = log.format(n=n)
    open(log, "w").close()
flags = set(sys.argv[2:])
writer = JsonRpcStreamWriter(sys.stdout.buffer)


def reply(message: dict, result) -> None:
    writer.write({"jsonrpc": "2.0", "id": message["id"], "result": result})


def consume(message: dict) -> None:
    method = message.get("method")
    with open(log, "a", encoding="utf-8") as file:
        file.write(json.dumps({"method": method, "params": message.get("params")}) + "\n")
    if method == "initialized" and "--stop-reading" in flags:
        time.sleep(3600)  # stuck: stdin is no longer read, so the pipe fills up
    if method == "initialize":
        if "--slow-init" in flags:
            time.sleep(0.5)
        if "--fail-init" in flags:
            error = {"code": -32603, "message": "init failed"}
            writer.write({"jsonrpc": "2.0", "id": message["id"], "error": error})
        else:
            reply(message, {"capabilities": {"textDocumentSync": 2}})
    elif method == "shutdown" and "--ignore-shutdown" not in flags:
        reply(message, None)
    elif method == "exit" and "--ignore-shutdown" not in flags:
        os._exit(0)
    elif method == "test/echo":
        reply(message, message["params"])
    elif method == "textDocument/completion":
        reply(message, [])
    elif method == "textDocument/didOpen" and message["params"]["textDocument"]["uri"].endswith(
        "/crash.py"
    ):
        os._exit(3)
    elif method == "test/publish":
        params = message["params"]
        writer.write(
            {"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics", "params": params}
        )
        reply(message, None)
    elif method == "test/crash":
        os._exit(3)
    # test/hang and anything else: no answer


JsonRpcStreamReader(sys.stdin.buffer).listen(consume)
