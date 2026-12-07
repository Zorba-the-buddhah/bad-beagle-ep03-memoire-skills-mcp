#!/usr/bin/env python3
"""
Client MCP JSON-RPC 2.0 sur stdio lançant `mcp_compta_server.py` en sous-processus réel.
Mesure séparément la latence locale RPC (`rpc_ms`) afin d'isoler le transport MCP
de la latence API du modèle (exigence Astra Panel #1).
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SERVER_SCRIPT = Path(__file__).resolve().parent / "mcp_compta_server.py"


class StdioMCPClient:
    def __init__(self, dossier: Path, racine: Path, mode: str = "minimal", strict_lock: bool = False) -> None:
        self.dossier = dossier
        self.racine = racine
        self.mode = mode
        self.strict_lock = strict_lock
        self._next_id = 1
        self._proc: subprocess.Popen[str] | None = None
        self.rpc_timings_ms: list[dict[str, Any]] = []

    def __enter__(self) -> "StdioMCPClient":
        cmd = [
            sys.executable,
            str(SERVER_SCRIPT),
            "--dossier",
            str(self.dossier),
            "--racine",
            str(self.racine),
            "--mode",
            self.mode,
        ]
        if self.strict_lock:
            cmd.append("--strict-lock")
        t0 = time.perf_counter()
        self._proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.rpc_timings_ms.append({"method": "spawn", "ms": round((time.perf_counter() - t0) * 1000, 3)})
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._proc is not None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
                self._proc.wait(timeout=3)
            except Exception:
                self._proc.kill()
            self._proc = None

    def request(self, method: str, params: dict[str, Any] | None = None) -> Any:
        assert self._proc is not None and self._proc.stdin is not None and self._proc.stdout is not None
        req_id = self._next_id
        self._next_id += 1
        payload = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            payload["params"] = params
        t0 = time.perf_counter()
        self._proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
        self.rpc_timings_ms.append({"method": method, "ms": elapsed_ms})
        if not line:
            stderr_txt = self._proc.stderr.read() if self._proc.stderr else ""
            raise RuntimeError(f"Serveur MCP fermé sans réponse sur {method}: {stderr_txt[:400]}")
        resp = json.loads(line)
        if "error" in resp:
            raise RuntimeError(f"Erreur JSON-RPC sur {method}: {resp['error']}")
        return resp["result"]

    def list_tools_as_interactions_schema(self) -> list[dict[str, Any]]:
        """Appelle `tools/list` en JSON-RPC (stateless 2026-07-28) et convertit au format API."""
        res = self.request("tools/list")
        out: list[dict[str, Any]] = []
        for t in res.get("tools", []):
            out.append(
                {
                    "type": "function",
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["inputSchema"],
                }
            )
        return out

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        res = self.request("tools/call", {"name": name, "arguments": arguments})
        if "structuredContent" in res:
            return res["structuredContent"]
        content = res.get("content") or []
        if content and "text" in content[0]:
            return json.loads(content[0]["text"])
        return {"erreur": "Réponse MCP vide"}

    @property
    def total_rpc_ms(self) -> float:
        return round(sum(float(x["ms"]) for x in self.rpc_timings_ms), 3)
