#!/usr/bin/env python3
"""Recording reverse proxy between any agent harness and an OpenAI/Anthropic-compatible server.

Every request is forwarded unchanged (except optional --inject / --model-override) and
streamed back to the client while a copy is kept. One JSONL record per request:
full request body, full response (SSE streams reassembled), TTFT, latency, usage,
reasoning text, tool calls, and tool-call format checks:

  args_invalid_json  tool call arguments do not parse as JSON
  unknown_tool       tool name not among the tools offered in the request
  missing_required   a required parameter of the offered schema is absent
  tool_call_leak     tool-call syntax appears in plain content/reasoning while no
                     structured tool call was returned (parser miss)
  empty_response     no content, no tool call
  http_error         upstream status >= 400

Usage: recproxy.py --upstream http://127.0.0.1:8000 --port 0 --log run.jsonl [--port-file f]
       [--inject '{"chat_template_kwargs": {...}}'] [--model-override NAME]
"""
import argparse
import asyncio
import json
import os
import re
import socket
import time

import aiohttp
from aiohttp import web

LEAK = re.compile(r"<tool_call>|</tool_call>|<function=|<\|tool|\[TOOL_CALLS\]|<invoke name=|"
                  r"<\|python_tag\|>|\{\s*\"name\"\s*:\s*\"[A-Za-z_][\w.-]*\"\s*,\s*\"(arguments|parameters)\"")
# The only upstream paths a client may reach; agents are untrusted, and raw paths are appended to the upstream URL.
ALLOWED = re.compile(r"/v1/(models(/[\w./:-]+)?|chat/completions|completions|responses(/[\w-]+)?|messages(/count_tokens)?)")
HOP = {"host", "content-length", "transfer-encoding", "connection", "accept-encoding", "content-encoding"}


def deep_merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            deep_merge(a[k], v)
        else:
            a[k] = v
    return a


# ------------------------------------------------------------------ reassembly
def parse_sse(raw):
    events = []
    for block in raw.replace("\r\n", "\n").split("\n\n"):
        data = [ln[5:].lstrip() for ln in block.split("\n") if ln.startswith("data:")]
        if not data:
            continue
        d = "\n".join(data)
        if d == "[DONE]":
            continue
        try:
            events.append(json.loads(d))
        except json.JSONDecodeError:
            events.append({"_unparsed": d})
    return events


def from_chat(obj_or_events, stream):
    out = {"content": "", "reasoning": "", "tool_calls": [], "finish_reason": None, "usage": None}
    if not stream:
        ch = (obj_or_events.get("choices") or [{}])[0]
        m = ch.get("message") or {}
        out["content"] = m.get("content") or ""
        out["reasoning"] = m.get("reasoning") or m.get("reasoning_content") or ""
        for tc in m.get("tool_calls") or []:
            f = tc.get("function") or {}
            out["tool_calls"].append({"name": f.get("name"), "arguments": f.get("arguments")})
        out["finish_reason"] = ch.get("finish_reason")
        out["usage"] = obj_or_events.get("usage")
        return out
    calls = {}
    for e in obj_or_events:
        if e.get("usage"):
            out["usage"] = e["usage"]
        for ch in e.get("choices") or []:
            d = ch.get("delta") or {}
            out["content"] += d.get("content") or ""
            out["reasoning"] += d.get("reasoning") or d.get("reasoning_content") or ""
            for tc in d.get("tool_calls") or []:
                c = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                f = tc.get("function") or {}
                c["name"] += f.get("name") or ""
                c["arguments"] += f.get("arguments") or ""
            if ch.get("finish_reason"):
                out["finish_reason"] = ch["finish_reason"]
    out["tool_calls"] = [calls[k] for k in sorted(calls)]
    return out


def from_responses(obj_or_events, stream):
    out = {"content": "", "reasoning": "", "tool_calls": [], "finish_reason": None, "usage": None}
    resp = obj_or_events
    if stream:
        resp = None
        for e in obj_or_events:
            if e.get("type") in ("response.completed", "response.incomplete", "response.failed"):
                resp = e.get("response")
        if resp is None:  # stream cut: rebuild what we can
            for e in obj_or_events:
                if e.get("type") == "response.output_text.delta":
                    out["content"] += e.get("delta") or ""
                if e.get("type") == "response.output_item.done" and (e.get("item") or {}).get("type") == "function_call":
                    it = e["item"]
                    out["tool_calls"].append({"name": it.get("name"), "arguments": it.get("arguments")})
            return out
    for it in resp.get("output") or []:
        t = it.get("type")
        if t == "message":
            out["content"] += "".join(c.get("text", "") for c in it.get("content") or [])
        elif t == "reasoning":
            out["reasoning"] += "".join(s.get("text", "") for s in (it.get("summary") or []) + (it.get("content") or []))
        elif t in ("function_call", "custom_tool_call"):
            out["tool_calls"].append({"name": it.get("name"), "arguments": it.get("arguments", it.get("input")),
                                      "kind": t})
    out["finish_reason"] = resp.get("status")
    out["usage"] = resp.get("usage")
    return out


def from_messages(obj_or_events, stream):
    out = {"content": "", "reasoning": "", "tool_calls": [], "finish_reason": None, "usage": None}
    if not stream:
        for b in obj_or_events.get("content") or []:
            if b.get("type") == "text":
                out["content"] += b.get("text", "")
            elif b.get("type") == "thinking":
                out["reasoning"] += b.get("thinking", "")
            elif b.get("type") == "tool_use":
                out["tool_calls"].append({"name": b.get("name"), "arguments": json.dumps(b.get("input"))})
        out["finish_reason"] = obj_or_events.get("stop_reason")
        out["usage"] = obj_or_events.get("usage")
        return out
    blocks, usage = {}, {}
    for e in obj_or_events:
        t = e.get("type")
        if t == "message_start":
            usage.update((e.get("message") or {}).get("usage") or {})
        elif t == "content_block_start":
            cb = dict(e.get("content_block") or {})
            cb["_json"] = ""
            blocks[e.get("index", 0)] = cb
        elif t == "content_block_delta":
            b = blocks.setdefault(e.get("index", 0), {"type": "text", "_json": ""})
            d = e.get("delta") or {}
            if d.get("type") == "text_delta":
                b["text"] = b.get("text", "") + d.get("text", "")
            elif d.get("type") == "thinking_delta":
                b["thinking"] = b.get("thinking", "") + d.get("thinking", "")
            elif d.get("type") == "input_json_delta":
                b["_json"] += d.get("partial_json", "")
        elif t == "message_delta":
            out["finish_reason"] = (e.get("delta") or {}).get("stop_reason")
            usage.update(e.get("usage") or {})
    for k in sorted(blocks):
        b = blocks[k]
        if b.get("type") == "text":
            out["content"] += b.get("text", "")
        elif b.get("type") == "thinking":
            out["reasoning"] += b.get("thinking", "")
        elif b.get("type") == "tool_use":
            out["tool_calls"].append({"name": b.get("name"), "arguments": b["_json"] or json.dumps(b.get("input") or {})})
    out["usage"] = usage
    return out


def offered_tools(body):
    tools = {}
    for t in body.get("tools") or []:
        if "function" in t:
            tools[t["function"].get("name")] = t["function"].get("parameters") or {}
        elif "input_schema" in t:
            tools[t.get("name")] = t.get("input_schema") or {}
        elif t.get("name"):
            tools[t["name"]] = t.get("parameters") or {}
    return tools


def check(body, out, status):
    errs = []
    if status >= 400:
        errs.append("http_error")
    tools = offered_tools(body)
    for tc in out["tool_calls"]:
        tc["args_valid_json"] = True
        if tc.get("kind") == "custom_tool_call":
            continue  # freeform grammar tool (e.g. codex apply_patch), not JSON
        args = tc.get("arguments")
        parsed = None
        if isinstance(args, dict):
            parsed = args
        else:
            try:
                parsed = json.loads(args or "{}")
            except (TypeError, json.JSONDecodeError):
                tc["args_valid_json"] = False
                errs.append("args_invalid_json")
        if tools and tc.get("name") not in tools:
            errs.append("unknown_tool")
        elif isinstance(parsed, dict) and tc.get("name") in tools:
            miss = [r for r in (tools[tc["name"]].get("required") or []) if r not in parsed]
            if miss:
                tc["missing_required"] = miss
                errs.append("missing_required")
    if tools and not out["tool_calls"] and LEAK.search((out["content"] or "") + "\n" + (out["reasoning"] or "")[-2000:]):
        errs.append("tool_call_leak")
    if status < 400 and not out["tool_calls"] and not (out["content"] or "").strip():
        errs.append("empty_response")
    return errs


def strip_usage(ev):
    """Drop `usage` from SSE chunks that still carry choices (vLLM --enable-force-include-usage puts it in every
    chunk; some clients, e.g. Continue CLI, treat a usage-bearing chunk as end-of-stream). Final usage chunk kept."""
    if not ev.startswith(b"data:") or b'"usage"' not in ev:
        return ev
    try:
        d = json.loads(ev[5:].strip())
    except json.JSONDecodeError:
        return ev
    if d.get("choices"):
        d.pop("usage", None)
        return b"data: " + json.dumps(d).encode()
    return ev


def merge_tool_deltas(ev):
    """Join tool-call entries that share an index within one SSE chunk. vLLM's qwen4 parser sends a call's name and its
    arguments as two such entries; Goose reads only the first, so every call reaches its tools without arguments."""
    if not ev.startswith(b"data:") or b'"tool_calls"' not in ev:
        return ev
    try:
        d = json.loads(ev[5:].strip())
    except json.JSONDecodeError:
        return ev
    changed = False
    for choice in d.get("choices") or []:
        calls = (choice.get("delta") or {}).get("tool_calls") or []
        merged = {}
        for call in calls:
            old = merged.get(call.get("index"))
            if old is None:
                merged[call.get("index")] = call
                continue
            changed = True
            f, g = old.setdefault("function", {}), call.get("function") or {}
            f["name"] = f.get("name") or g.get("name")
            f["arguments"] = (f.get("arguments") or "") + (g.get("arguments") or "")
            old.update({k: v for k, v in call.items() if k not in ("index", "function") and not old.get(k)})
        if changed:
            choice["delta"]["tool_calls"] = list(merged.values())
    return b"data: " + json.dumps(d).encode() if changed else ev


def kind_of(path):
    if path.endswith("/chat/completions"):
        return "chat"
    if path.endswith("/responses"):
        return "responses"
    if path.endswith("/messages"):
        return "messages"
    return None


# ------------------------------------------------------------------ proxy
async def handle(req):
    app = req.app
    path = req.path_qs
    raw = await req.read()
    body = None
    if not ALLOWED.fullmatch(req.path) or ".." in req.path or req.method not in ("GET", "POST"):
        app["write"]({"ts": time.time(), "method": req.method, "path": path, "kind": None, "status": 403, "blocked": True})
        return web.json_response({"error": {"message": "recproxy: path not allowed"}}, status=403)
    kind = kind_of(req.path) if req.method == "POST" else None
    if kind and raw:
        try:
            body = json.loads(raw)
            if app["inject"]:
                deep_merge(body, json.loads(json.dumps(app["inject"])))
            if app["model_override"]:
                body["model"] = app["model_override"]
            raw = json.dumps(body).encode()
        except json.JSONDecodeError:
            body = None
    headers = {k: v for k, v in req.headers.items() if k.lower() not in HOP}
    url = app["upstream"] + path
    t0 = time.time()
    ttft = None
    rec = {"ts": t0, "method": req.method, "path": path, "kind": kind, "seq": app["seq"]}
    app["seq"] += 1
    try:
        async with app["session"].request(req.method, url, data=raw, headers=headers, allow_redirects=False) as up:
            ctype = up.headers.get("Content-Type", "")
            stream = "text/event-stream" in ctype
            resp = web.StreamResponse(status=up.status,
                                      headers={k: v for k, v in up.headers.items() if k.lower() not in HOP})
            await resp.prepare(req)
            buf = bytearray()
            pend = b""
            fixes = [f for f in app["shims"] if stream and kind == "chat"]
            async for chunk in up.content.iter_any():
                if ttft is None:
                    ttft = time.time() - t0
                buf.extend(chunk)
                if not fixes:
                    await resp.write(chunk)
                    continue
                pend += chunk
                *events, pend = pend.split(b"\n\n")
                for ev in events:
                    for fix in fixes:
                        ev = fix(ev)
                    await resp.write(ev + b"\n\n")
            if fixes and pend:
                await resp.write(pend)
            await resp.write_eof()
            status = up.status
    except (aiohttp.ClientError, asyncio.TimeoutError) as e:
        rec.update(status=599, error=repr(e), latency_s=time.time() - t0)
        app["write"](rec)
        return web.json_response({"error": {"message": f"recproxy upstream error: {e!r}"}}, status=502)
    rec.update(status=status, latency_s=round(time.time() - t0, 4), ttft_s=round(ttft or 0, 4), stream=stream)
    if kind and body is not None:
        rec["request"] = body
        text = buf.decode("utf-8", "replace")
        try:
            payload = parse_sse(text) if stream else json.loads(text)
            fn = {"chat": from_chat, "responses": from_responses, "messages": from_messages}[kind]
            out = fn(payload, stream) if status < 400 else {"content": "", "reasoning": "", "tool_calls": [],
                                                            "finish_reason": None, "usage": None}
        except Exception as e:  # keep raw if anything is odd
            out = {"content": "", "reasoning": "", "tool_calls": [], "finish_reason": None, "usage": None,
                   "parse_error": repr(e)}
        out["errors"] = check(body, out, status)
        rec["response"] = out
        if status >= 400 or out.get("parse_error"):
            rec["raw_response"] = text[:20000]
        if app["keep_raw"]:
            rec["raw_response"] = text
    app["write"](rec)
    return resp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True, help="e.g. http://127.0.0.1:8000 (no /v1)")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--port-file")
    ap.add_argument("--unix", help="listen on this unix socket instead of TCP (sandboxed clients)")
    ap.add_argument("--log", required=True)
    ap.add_argument("--inject", default=None, help="JSON deep-merged into chat/responses/messages bodies")
    ap.add_argument("--model-override", default=None)
    ap.add_argument("--keep-raw", action="store_true")
    ap.add_argument("--strip-chunk-usage", action="store_true",
                    help="remove usage from non-final chat stream chunks (client-compat shim, logged as such)")
    ap.add_argument("--merge-tool-deltas", action="store_true",
                    help="join tool-call entries with the same index in one chat stream chunk (client-compat shim, logged as such)")
    a = ap.parse_args()

    port = a.port
    if port == 0 and not a.unix:
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()

    logf = open(a.log, "a", buffering=1)

    async def make():
        app = web.Application(client_max_size=256 * 1024 * 1024)
        app["upstream"] = a.upstream.rstrip("/")
        app["inject"] = json.loads(a.inject) if a.inject else None
        app["model_override"] = a.model_override
        app["keep_raw"] = a.keep_raw
        app["shims"] = [f for f, on in ((strip_usage, a.strip_chunk_usage), (merge_tool_deltas, a.merge_tool_deltas)) if on]
        app["seq"] = 0
        app["write"] = lambda r: logf.write(json.dumps(r, ensure_ascii=False) + "\n")

        async def on_start(app):
            app["session"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_read=1800),
                                                   auto_decompress=True)

        async def on_stop(app):
            await app["session"].close()

        app.on_startup.append(on_start)
        app.on_cleanup.append(on_stop)
        app.router.add_route("*", "/{tail:.*}", handle)
        return app

    if a.port_file:
        with open(a.port_file, "w") as f:
            f.write(str(port))
    if a.unix:
        os.umask(0)  # the sandbox uid must be able to connect; the socket's directory is per run
        web.run_app(make(), path=a.unix, print=None)
    else:
        web.run_app(make(), host="127.0.0.1", port=port, print=None)


if __name__ == "__main__":
    main()
