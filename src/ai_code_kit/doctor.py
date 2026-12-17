from __future__ import annotations

import os
from typing import Any

import httpx

PROXY_KEYS = (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "all_proxy",
)

STATUS_HINTS = {
    401: "鉴权失败：请检查 API Key 是否多粘贴了空格，或是否填错了环境变量名。",
    403: "拒绝访问：常见于地区限制、账号风控或该 Key 无权调用当前模型。",
    404: "路径错误：请检查 Base URL 结尾是否多加或漏加了 /v1（Anthropic 不加 /v1，OpenAI 加 /v1）。",
    429: "触发限流或余额不足：请检查控制台余额，或降低并发频率。",
    502: "上游网关异常：中转站或官方节点瞬时波动，请稍后重试。",
    524: "Cloudflare 超时：长思考模型响应过慢或网关超时，建议换用直连节点。",
}


def run_doctor(name: str, profile: dict[str, Any]) -> list[str]:
    report: list[str] = [f"正在体检渠道: {name}"]

    proxies = {k: os.environ.get(k) for k in PROXY_KEYS if os.environ.get(k)}
    if proxies:
        report.append(f"[警告] 检测到系统代理变量: {proxies}，如遇直连超时请尝试取消代理。")
    else:
        report.append("[通过] 未检测到冲突的系统代理环境变量。")

    proto = profile.get("protocol", "openai").lower()
    base = profile.get("base_url", "").rstrip("/")
    if proto == "anthropic" and base.endswith("/v1"):
        report.append("[警告] Anthropic 协议的 base_url 通常不应以 /v1 结尾，否则 Claude Code 可能报 404。")
    elif proto == "openai" and not base.endswith("/v1"):
        report.append("[提示] OpenAI 协议的 base_url 通常需要以 /v1 结尾。")
    else:
        report.append(f"[通过] Base URL 格式符合 {proto} 协议规范: {base}")

    api_key = profile.get("api_key", "")
    if not api_key or api_key.startswith("YOUR_"):
        report.append("[失败] 尚未填写真实 API Key，请编辑 ~/.ai-code-kit/profiles.json。")
        return report

    try:
        with httpx.Client(timeout=15.0) as client:
            if proto == "anthropic":
                resp = client.post(
                    f"{base}/v1/messages",
                    headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                    json={
                        "model": profile.get("default_model", "claude-sonnet-4-5"),
                        "max_tokens": 8,
                        "messages": [{"role": "user", "content": "hi"}],
                    },
                )
            else:
                resp = client.get(
                    f"{base}/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                )

        if resp.status_code == 200:
            report.append("[通过] 接口连通性与鉴权测试成功 (HTTP 200)。")
        else:
            hint = STATUS_HINTS.get(resp.status_code, "请检查接口文档或联系服务商。")
            report.append(f"[失败] HTTP {resp.status_code} - {hint}")
    except Exception as exc:
        report.append(f"[失败] 网络连接异常: {exc}")

    return report
