from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class BenchResult:
    profile: str
    protocol: str
    model: str
    status: str
    ttft: float
    total_time: float
    output_tokens: int
    tps: float
    error: str = ""


async def _bench_openai(
    client: httpx.AsyncClient,
    name: str,
    profile: dict[str, Any],
    model: str,
    prompt: str,
) -> BenchResult:
    base = (profile.get("openai_base_url") or profile.get("base_url", "")).rstrip("/")
    url = f"{base}/chat/completions"
    headers = {
        "Authorization": f"Bearer {profile.get('api_key', '')}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    start = time.perf_counter()
    first_token: float | None = None
    output_tokens = 0
    chunk_count = 0

    try:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", errors="ignore")[:120]
                return BenchResult(name, "openai", model, str(resp.status_code), 0, 0, 0, 0, body)

            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw or raw == "[DONE]":
                    continue
                event = json.loads(raw)
                usage = event.get("usage")
                if isinstance(usage, dict) and usage.get("completion_tokens"):
                    output_tokens = int(usage["completion_tokens"])
                choices = event.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    if delta.get("content"):
                        if first_token is None:
                            first_token = time.perf_counter()
                        chunk_count += 1
    except Exception as exc:
        return BenchResult(name, "openai", model, "ERR", 0, 0, 0, 0, str(exc)[:120])

    end = time.perf_counter()
    ttft = (first_token - start) if first_token else 0.0
    total = end - start
    gen_time = max(end - (first_token or start), 1e-6)
    tokens = output_tokens or chunk_count
    return BenchResult(name, "openai", model, "200", ttft, total, tokens, tokens / gen_time)


async def _bench_anthropic(
    client: httpx.AsyncClient,
    name: str,
    profile: dict[str, Any],
    model: str,
    prompt: str,
) -> BenchResult:
    base = profile.get("base_url", "").rstrip("/")
    url = f"{base}/v1/messages"
    headers = {
        "x-api-key": profile.get("api_key", ""),
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 256,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
    }

    start = time.perf_counter()
    first_token: float | None = None
    output_tokens = 0
    chunk_count = 0

    try:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", errors="ignore")[:120]
                return BenchResult(name, "anthropic", model, str(resp.status_code), 0, 0, 0, 0, body)

            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw:
                    continue
                event = json.loads(raw)
                etype = event.get("type")
                if etype == "content_block_delta":
                    if first_token is None:
                        first_token = time.perf_counter()
                    chunk_count += 1
                elif etype == "message_start":
                    usage = (event.get("message") or {}).get("usage") or {}
                    if usage.get("output_tokens"):
                        output_tokens = int(usage["output_tokens"])
                elif etype == "message_delta":
                    usage = event.get("usage") or {}
                    if usage.get("output_tokens"):
                        output_tokens = int(usage["output_tokens"])
    except Exception as exc:
        return BenchResult(name, "anthropic", model, "ERR", 0, 0, 0, 0, str(exc)[:120])

    end = time.perf_counter()
    ttft = (first_token - start) if first_token else 0.0
    total = end - start
    gen_time = max(end - (first_token or start), 1e-6)
    tokens = output_tokens or chunk_count
    return BenchResult(name, "anthropic", model, "200", ttft, total, tokens, tokens / gen_time)


async def run_benchmarks(
    targets: list[tuple[str, dict[str, Any]]],
    model_override: str | None,
    prompt: str,
    timeout: float = 60.0,
) -> list[BenchResult]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        tasks = []
        for name, profile in targets:
            model = model_override or profile.get("default_model", "claude-sonnet-4-5")
            proto = profile.get("protocol", "openai").lower()
            if proto == "anthropic":
                tasks.append(_bench_anthropic(client, name, profile, model, prompt))
            else:
                tasks.append(_bench_openai(client, name, profile, model, prompt))
        return await asyncio.gather(*tasks)


def format_markdown(results: list[BenchResult]) -> str:
    lines = [
        "| 渠道 | 协议 | 模型 | 状态 | 首字延迟 (TTFT) | 真实速度 (TPS) | 输出 Token | 总耗时 |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for r in results:
        if r.status == "200":
            lines.append(
                f"| {r.profile} | {r.protocol} | `{r.model}` | OK | {r.ttft:.2f}s | {r.tps:.1f}/s | {r.output_tokens} | {r.total_time:.2f}s |"
            )
        else:
            lines.append(
                f"| {r.profile} | {r.protocol} | `{r.model}` | {r.status} | - | - | - | {r.error} |"
            )
    return "\n".join(lines)
