"""Minimal synchronous workflow execution engine for the MVP.

Supports node types:
- manual_trigger: entry point, outputs the trigger payload.
- http_request: performs an HTTP request from node config.
- condition: evaluates a simple comparison and routes via true/false handles.

This is intentionally small and synchronous so the product works without a
broker/worker. The service layer records durable execution rows around it.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

MAX_HTTP_BODY_CHARS = 10000
DEFAULT_TIMEOUT = 10


class NodeExecutionError(Exception):
    pass


def _get_path(data: Any, path: str):
    current = data
    for part in path.split("."):
        if isinstance(current, dict):
            if part not in current:
                return None
            current = current[part]
        else:
            return None
    return current


def _coerce_literal(value: Any):
    return value


def resolve_value(spec: Any, context: dict):
    """Resolve a value spec.

    Supported forms:
    - {"from": "input.foo"} / {"path": "input.foo"}
    - {"literal": <value>}
    - plain scalar/list/dict (treated as literal)
    """
    if isinstance(spec, dict):
        if "literal" in spec:
            return spec["literal"]
        if "from" in spec:
            return _get_path(context, str(spec["from"]))
        if "path" in spec:
            return _get_path(context, str(spec["path"]))
    return spec


def eval_condition(config: dict, context: dict) -> bool:
    # Preferred explicit shape
    if "left" in config or "right" in config:
        left = resolve_value(config.get("left"), context)
        right = resolve_value(config.get("right"), context)
        op = str(config.get("operator", "==")).lower()
    else:
        # Convenience shape: {field, operator, value}
        field = config.get("field", "")
        left = _get_path(context, str(field)) if field else context.get("input")
        op = str(config.get("operator", "==")).lower()
        right = config.get("value")

    if op in ("==", "eq", "equals"):
        return left == right
    if op in ("!=", "ne", "not_equals"):
        return left != right
    if op in (">", "gt"):
        return left > right
    if op in (">=", "gte"):
        return left >= right
    if op in ("<", "lt"):
        return left < right
    if op in ("<=", "lte"):
        return left <= right
    if op in ("contains",):
        return right in left if left is not None else False
    if op in ("not_contains",):
        return right not in left if left is not None else True
    if op in ("exists",):
        return left is not None
    if op in ("truthy",):
        return bool(left)
    raise NodeExecutionError(f"Unsupported condition operator: {op}")


def run_http_request(config: dict, context: dict) -> dict:
    method = str(config.get("method", "GET")).upper()
    url = resolve_value(config.get("url"), context)
    if not url or not isinstance(url, str):
        raise NodeExecutionError("HTTP node requires a string url.")

    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise NodeExecutionError("Only http/https URLs are allowed.")

    headers = resolve_value(config.get("headers", {}), context) or {}
    if not isinstance(headers, dict):
        raise NodeExecutionError("HTTP headers must be an object.")
    headers = {str(k): str(v) for k, v in headers.items()}

    body = resolve_value(config.get("body"), context)
    data = None
    if body is not None and method not in ("GET", "HEAD"):
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = json.dumps(body).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

    timeout = config.get("timeout", DEFAULT_TIMEOUT)
    try:
        timeout = float(timeout)
    except (TypeError, ValueError):
        timeout = DEFAULT_TIMEOUT
    timeout = max(1.0, min(timeout, 30.0))

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_HTTP_BODY_CHARS + 1)
            truncated = len(raw) > MAX_HTTP_BODY_CHARS
            raw = raw[:MAX_HTTP_BODY_CHARS]
            text = raw.decode("utf-8", errors="replace")
            content_type = resp.headers.get("Content-Type", "")
            parsed_body: Any = text
            if "application/json" in content_type:
                try:
                    parsed_body = json.loads(text)
                except Exception:
                    parsed_body = text
            return {
                "ok": 200 <= resp.status < 400,
                "status": resp.status,
                "headers": dict(resp.headers.items()),
                "body": parsed_body,
                "truncated": truncated,
            }
    except urllib.error.HTTPError as exc:
        raw = exc.read(MAX_HTTP_BODY_CHARS + 1)
        truncated = len(raw) > MAX_HTTP_BODY_CHARS
        raw = raw[:MAX_HTTP_BODY_CHARS]
        text = raw.decode("utf-8", errors="replace")
        body_out: Any = text
        try:
            body_out = json.loads(text)
        except Exception:
            pass
        return {
            "ok": False,
            "status": exc.code,
            "headers": dict(exc.headers.items()) if exc.headers else {},
            "body": body_out,
            "truncated": truncated,
            "error": str(exc),
        }
    except Exception as exc:
        raise NodeExecutionError(str(exc)) from exc


def execute_node(node, context: dict) -> dict:
    node_type = node.node_type
    config = node.configuration or {}
    if node_type == "manual_trigger":
        payload = config.get("payload", {})
        # merge runtime input over configured payload
        if isinstance(payload, dict) and isinstance(context.get("input"), dict):
            merged = {**payload, **context["input"]}
        else:
            merged = context.get("input") if context.get("input") is not None else payload
        return {"triggered": True, "payload": merged}
    if node_type == "http_request":
        return run_http_request(config, context)
    if node_type == "condition":
        result = eval_condition(config, context)
        return {"result": bool(result)}
    raise NodeExecutionError(f"Unsupported node type: {node_type}")
