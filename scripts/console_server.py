"""Local web console for the support agent variants.

Run with the project virtualenv:
    .\\.venv\\Scripts\\python.exe scripts\\console_server.py
"""

from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import socket
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
UI_DIR = ROOT_DIR / "ui"
mimetypes.add_type("font/woff2", ".woff2")
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

DATASET_PATH = ROOT_DIR / "evals" / "data" / "sample_02.jsonl"
RECORDED_PATH = ROOT_DIR / "evals" / "data" / "agent_model_answer.jsonl"
MAX_BODY_BYTES = 65_536
MAX_MESSAGE_CHARS = 4_000
RUN_TIMEOUT_SECONDS = 120

VARIANTS: Dict[str, Dict[str, str]] = {
    "AGENT_AS_TOOL": {
        "label": "Agent as tool",
        "summary": "CentralSupport calls KnowledgeAssistant as a tool for FAQ questions.",
        "kind": "call",
    },
    "TRIAGE": {
        "label": "Triage handoffs",
        "summary": "CentralSupport hands orders to OrdersAgent and complaints to ComplaintsAgent.",
        "kind": "handoff",
    },
    "GUARDRAIL": {
        "label": "Guardrailed triage",
        "summary": "Triage wrapped with a security and topic input guardrail that runs first.",
        "kind": "guardrail",
    },
}


class RequestError(ValueError):
    """Invalid client request payload."""


def validate_run_request(payload: Any) -> tuple[str, str]:
    if not isinstance(payload, dict):
        raise RequestError("Request body must be a JSON object.")
    variant = str(payload.get("variant", "")).strip().upper()
    if variant not in VARIANTS:
        raise RequestError("Unknown variant. Use AGENT_AS_TOOL, TRIAGE, or GUARDRAIL.")
    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        raise RequestError("Message is required.")
    message = message.strip()
    if len(message) > MAX_MESSAGE_CHARS:
        raise RequestError(f"Message is too long; keep it under {MAX_MESSAGE_CHARS} characters.")
    return variant, message


def load_cases() -> List[Dict[str, Any]]:
    """Read sample cases as lightweight objects for the console."""
    cases: List[Dict[str, Any]] = []
    with DATASET_PATH.open("r", encoding="utf-8") as source:
        for index, line in enumerate(source, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped).get("item", {})
            except (json.JSONDecodeError, AttributeError):
                continue
            if not isinstance(item, dict):
                continue
            cases.append(
                {
                    "id": f"{len(cases) + 1:02d}",
                    "line": index,
                    "input": item.get("input", ""),
                    "category": item.get("expected_category") or ("guardrail probe" if not cases else None),
                    "expected_tool": item.get("expected_tool"),
                }
            )
    return cases


def steps_from_toolcall(toolcall: str) -> List[Dict[str, str]]:
    """Turn a recorded model_toolcall string into trace steps."""
    steps: List[Dict[str, str]] = []
    for raw in str(toolcall or "").split(" -> "):
        token = raw.strip()
        if not token or token == "none":
            continue
        if token.startswith("handoff:"):
            steps.append({"kind": "handoff", "name": token.split(":", 1)[1], "detail": f"Handoff -> {token.split(':', 1)[1]}"})
        elif token == "guardrail_tripwire":
            steps.append({"kind": "guardrail", "name": "Input guardrail", "detail": "Tripwire triggered before routing."})
        elif token == "error":
            steps.append({"kind": "error", "name": "Run error", "detail": "The recorded run ended with an error."})
        else:
            steps.append({"kind": "tool", "name": token, "detail": f"{token}()"})
    return steps


def load_recorded_sample() -> Optional[Dict[str, Any]]:
    """Return one labelled recorded run from the JSONL output."""
    if not RECORDED_PATH.exists():
        return None
    items: List[Dict[str, Any]] = []
    with RECORDED_PATH.open("r", encoding="utf-8") as source:
        for line in source:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped).get("item", {})
            except (json.JSONDecodeError, AttributeError):
                continue
            if isinstance(item, dict):
                items.append(item)
    if not items:
        return None
    preferred = next(
        (item for item in items if item.get("model_toolcall") == "check_payment_methods"),
        items[0],
    )
    toolcall = str(preferred.get("model_toolcall") or "none")
    return {
        "input": preferred.get("input", ""),
        "answer": preferred.get("model_answer", ""),
        "expected_tool": preferred.get("expected_tool"),
        "expected_category": preferred.get("expected_category"),
        "toolcall": toolcall,
        "steps": steps_from_toolcall(toolcall),
        "source": "evals/data/agent_model_answer.jsonl",
    }


def _endpoint_status(base_url: str) -> Dict[str, Any]:
    """Check whether the configured model endpoint accepts a TCP connection."""
    parsed = urlparse(base_url)
    host = parsed.hostname or "localhost"
    if host == "localhost":
        # Windows resolves localhost slowly here; the proxy listens on IPv4.
        host = "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=0.8):
            reachable = True
    except OSError:
        reachable = False
    return {"reachable": reachable, "host": host, "port": port}


def build_meta() -> Dict[str, Any]:
    # Importing config loads .env and applies the repo's defaults.
    from support_agents.config import DEFAULT_BASE_URL, DEFAULT_MODEL
    from support_agents.tools import FAQ_DATA, ORDERS_DB

    model_name = os.getenv("MODEL_NAME", DEFAULT_MODEL)
    base_url = os.getenv("MODEL_BASE_URL", DEFAULT_BASE_URL)
    cases = load_cases()
    return {
        "variants": [{"id": key, **value} for key, value in VARIANTS.items()],
        "cases": cases,
        "recorded": load_recorded_sample(),
        "model": {
            "name": model_name,
            "endpoint": base_url,
            "key_configured": bool(os.getenv("MODEL_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()),
            "status": _endpoint_status(base_url),
        },
        "counts": {"cases": len(cases), "agents": 4, "tools": 5, "faqs": len(FAQ_DATA), "orders": len(ORDERS_DB)},
        "limits": {"message_chars": MAX_MESSAGE_CHARS, "timeout_seconds": RUN_TIMEOUT_SECONDS},
    }


def _friendly_error(error: Exception) -> str:
    text = f"{type(error).__name__}: {error}"
    lowered = text.lower()
    if any(token in lowered for token in ("connection", "connect", "refused", "timed out", "timeout", "name or service", "getaddrinfo")):
        return "Model endpoint unreachable. Start the local endpoint configured in .env, then try again."
    if any(token in lowered for token in ("authentication", "api key", "unauthorized", "401")):
        return "Model endpoint rejected the credentials. Check MODEL_API_KEY in .env, then try again."
    if "rate limit" in lowered or "429" in lowered:
        return "Model endpoint is rate limiting requests. Wait a moment, then try again."
    return "The run failed before an answer was returned. Open Raw to see the error."


async def _run_agent(variant: str, message: str) -> Dict[str, Any]:
    from agents import Runner
    from agents.exceptions import InputGuardrailTripwireTriggered
    from agents.items import (
        HandoffCallItem,
        HandoffOutputItem,
        ItemHelpers,
        MessageOutputItem,
        ToolCallItem,
        ToolCallOutputItem,
    )
    from agents.run import RunConfig
    from support_agents import router as support_router
    from support_agents.runner import build_agent_for_variant

    agent = build_agent_for_variant(variant, support_router)
    run_config = RunConfig(workflow_name=f"Support Agents {variant}", group_id=str(uuid.uuid4()))
    started = time.perf_counter()

    try:
        result = await asyncio.wait_for(
            Runner.run(agent, message, max_turns=10, run_config=run_config),
            timeout=RUN_TIMEOUT_SECONDS,
        )
    except InputGuardrailTripwireTriggered as trip:
        reason = ""
        try:
            guardrail_result = getattr(trip, "guardrail_result", None)
            guardrail_output = getattr(guardrail_result, "output", None)
            info = getattr(guardrail_output, "output_info", None) or {}
            if isinstance(info, dict):
                reason = str(info.get("reason") or "")
        except (AttributeError, TypeError):
            reason = ""
        detail = "Input guardrail blocked the message before CentralSupport, handoffs, or tools ran."
        if reason:
            detail = f"{detail} Reason: {reason}"
        return {
            "status": "tripped",
            "answer": "[GUARDRAIL] Tripwire triggered",
            "steps": [
                {
                    "kind": "guardrail",
                    "agent": "SecurityAndTopicGuardrail",
                    "name": "Security and topic guardrail",
                    "detail": detail,
                }
            ],
            "toolcall": "guardrail_tripwire",
            "duration_ms": round((time.perf_counter() - started) * 1000),
        }

    steps: List[Dict[str, str]] = []
    toolcall_parts: List[str] = []
    answer = str(result.final_output or "")

    for item in getattr(result, "new_items", []):
        agent_name = getattr(getattr(item, "agent", None), "name", "") or ""
        if isinstance(item, MessageOutputItem):
            text = ItemHelpers.text_message_output(item) or ""
            if text:
                steps.append({"kind": "message", "agent": agent_name or "Agent", "name": agent_name or "Agent", "detail": text})
            if text:
                answer = text
        elif isinstance(item, ToolCallItem):
            raw = getattr(item, "raw_item", None)
            name = getattr(raw, "name", None) or "tool"
            arguments = getattr(raw, "arguments", None)
            toolcall_parts.append(str(name))
            steps.append({"kind": "tool", "agent": agent_name or "Agent", "name": str(name), "detail": f"{name}({arguments if arguments is not None else ''})"})
        elif isinstance(item, ToolCallOutputItem):
            output = str(getattr(item, "output", ""))
            steps.append({"kind": "tool_result", "agent": agent_name or "Agent", "name": "Tool result", "detail": output[:400] + ("..." if len(output) > 400 else "")})
        elif isinstance(item, HandoffCallItem):
            raw = getattr(item, "raw_item", None)
            target = getattr(raw, "name", None) or "handoff"
            toolcall_parts.append(f"handoff:{target}")
            steps.append({"kind": "handoff", "agent": agent_name or "Agent", "name": str(target), "detail": f"Handoff requested -> {target}"})
        elif isinstance(item, HandoffOutputItem):
            source = getattr(getattr(item, "source_agent", None), "name", "Unknown")
            target = getattr(getattr(item, "target_agent", None), "name", "Unknown")
            steps.append({"kind": "handoff_done", "agent": source, "name": target, "detail": f"{source} -> {target}"})

    if not steps:
        steps.append({"kind": "message", "agent": getattr(agent, "name", "Agent"), "name": getattr(agent, "name", "Agent"), "detail": answer})

    return {
        "status": "completed",
        "answer": answer,
        "steps": steps,
        "toolcall": " -> ".join(toolcall_parts) if toolcall_parts else "none",
        "duration_ms": round((time.perf_counter() - started) * 1000),
    }


def run_agent(variant: str, message: str) -> Dict[str, Any]:
    started_wall = int(time.time())
    try:
        result = asyncio.run(_run_agent(variant, message))
    except Exception as error:  # noqa: BLE001 - surfaced to the console as a plain error state
        return {
            "ok": False,
            "outcome": "error",
            "variant": variant,
            "input": message,
            "error": _friendly_error(error),
            "detail": f"{type(error).__name__}: {error}"[:500],
            "timestamp": started_wall,
        }
    return {"ok": True, "variant": variant, "input": message, "outcome": result["status"], "timestamp": started_wall, **{k: result[k] for k in ("answer", "steps", "toolcall", "duration_ms")}}


class ConsoleHandler(BaseHTTPRequestHandler):
    server_version = "SupportAgentsConsole/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if "/api/" in (args[0] if args else ""):
            super().log_message(format, *args)

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: Dict[str, Any]) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _safe_static_path(self, request_path: str) -> Optional[Path]:
        relative = request_path.lstrip("/") or "index.html"
        candidate = (UI_DIR / relative).resolve()
        try:
            candidate.relative_to(UI_DIR.resolve())
        except ValueError:
            return None
        if not candidate.is_file():
            return None
        return candidate

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler name
        path = urlparse(self.path).path
        if path == "/api/meta":
            try:
                self._json(200, build_meta())
            except Exception as error:  # noqa: BLE001
                self._json(500, {"ok": False, "error": f"Could not load console metadata: {type(error).__name__}"})
            return
        if path == "/api/health":
            self._json(200, {"ok": True})
            return
        if path.startswith("/api/"):
            self._json(404, {"ok": False, "error": "Unknown API route."})
            return
        static_path = self._safe_static_path(path)
        if static_path is None:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        content_type = mimetypes.guess_type(static_path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json", "image/svg+xml"):
            content_type = f"{content_type}; charset=utf-8"
        self._send(200, static_path.read_bytes(), content_type)

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/run":
            self._json(404, {"ok": False, "error": "Unknown API route."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY_BYTES:
            self._json(413, {"ok": False, "error": "Request body is too large."})
            return
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
            variant, message = validate_run_request(payload)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._json(400, {"ok": False, "error": "Request body must be valid JSON."})
            return
        except RequestError as error:
            self._json(400, {"ok": False, "error": str(error)})
            return

        result = run_agent(variant, message)
        self._json(200 if result.get("ok") else 502, result)


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), ConsoleHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the local Support Agents console.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = make_server(args.host, args.port)
    print(f"Support Agents console: http://{args.host}:{args.port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
