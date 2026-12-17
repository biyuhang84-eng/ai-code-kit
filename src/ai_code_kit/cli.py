from __future__ import annotations

import asyncio

import typer
from rich.console import Console
from rich.table import Table

from .bench import format_markdown, run_benchmarks
from .claude_settings import apply_claude_settings
from .config import get_profile, init_config, load_config, save_config
from .doctor import run_doctor

app = typer.Typer(help="Claude Code / Cursor / Codex 多渠道切换、并发测速与排错 CLI")
console = Console()


@app.command()
def init(force: bool = typer.Option(False, "--force", help="覆盖已有配置文件")) -> None:
    """初始化 ~/.ai-code-kit/profiles.json"""
    path = init_config(force=force)
    console.print(f"[green]配置文件已就绪:[/green] {path}")


@app.command("list")
def list_profiles() -> None:
    """列出所有已配置的渠道"""
    cfg = load_config()
    active = cfg.get("active")
    table = Table(title="已配置渠道列表")
    for col in ("名称", "协议", "Base URL", "默认模型", "状态"):
        table.add_column(col)

    for name, p in cfg.get("profiles", {}).items():
        mark = "当前默认" if name == active else ""
        table.add_row(name, p.get("protocol", ""), p.get("base_url", ""), p.get("default_model", ""), mark)
    console.print(table)


@app.command()
def use(
    name: str,
    claude: bool = typer.Option(False, "--claude", help="同步备份并写入 ~/.claude/settings.json"),
) -> None:
    """切换默认渠道"""
    cfg = load_config()
    if name not in cfg.get("profiles", {}):
        console.print(f"[red]未找到渠道: {name}[/red]")
        raise typer.Exit(code=1)
    cfg["active"] = name
    save_config(cfg)
    console.print(f"[green]已切换默认渠道为:[/green] {name}")

    if claude:
        p = cfg["profiles"][name]
        path, bak = apply_claude_settings(p.get("base_url", ""), p.get("api_key", ""))
        console.print(f"[green]已更新 Claude Code 配置:[/green] {path}")
        if bak:
            console.print(f"[dim]原配置已自动备份至: {bak}[/dim]")


@app.command()
def env(
    name: str | None = typer.Argument(None, help="渠道名称，默认使用当前激活渠道"),
    shell: str = typer.Option("bash", "--shell", help="输出格式: bash / zsh / powershell"),
) -> None:
    """输出环境变量赋值语句，供 eval 或 Invoke-Expression 安全执行"""
    _, p = get_profile(name)
    base = p.get("base_url", "")
    openai_base = p.get("openai_base_url") or base
    key = p.get("api_key", "")

    if shell.lower() in ("powershell", "ps", "pwsh"):
        print(f'$env:ANTHROPIC_BASE_URL="{base}"')
        print(f'$env:ANTHROPIC_AUTH_TOKEN="{key}"')
        print(f'$env:OPENAI_BASE_URL="{openai_base}"')
        print(f'$env:OPENAI_API_KEY="{key}"')
    else:
        print(f'export ANTHROPIC_BASE_URL="{base}"')
        print(f'export ANTHROPIC_AUTH_TOKEN="{key}"')
        print(f'export OPENAI_BASE_URL="{openai_base}"')
        print(f'export OPENAI_API_KEY="{key}"')


@app.command()
def bench(
    profiles: str = typer.Option("", "--profiles", help="逗号分隔的渠道名，留空则测全部"),
    model: str | None = typer.Option(None, "--model", help="统一指定测试模型 ID"),
    prompt: str = typer.Option("请用三句话简洁说明流式输出的优势。", "--prompt"),
    md: bool = typer.Option(False, "--md", help="输出可直接粘贴到论坛的 Markdown 表格"),
) -> None:
    """并发测试多渠道的 TTFT 与真实 TPS"""
    cfg = load_config()
    all_profiles = cfg.get("profiles", {})
    names = [x.strip() for x in profiles.split(",") if x.strip()] if profiles else list(all_profiles.keys())
    targets = [(n, all_profiles[n]) for n in names if n in all_profiles]

    if not targets:
        console.print("[red]没有可测试的有效渠道。[/red]")
        raise typer.Exit(code=1)

    results = asyncio.run(run_benchmarks(targets, model, prompt))
    if md:
        print(format_markdown(results))
        return

    table = Table(title="多渠道并发测速结果")
    for col in ("渠道", "协议", "模型", "状态", "TTFT", "真实 TPS", "Token", "总耗时"):
        table.add_column(col)
    for r in results:
        table.add_row(
            r.profile,
            r.protocol,
            r.model,
            r.status,
            f"{r.ttft:.2f}s" if r.status == "200" else "-",
            f"{r.tps:.1f}/s" if r.status == "200" else "-",
            str(r.output_tokens) if r.status == "200" else "-",
            f"{r.total_time:.2f}s" if r.status == "200" else r.error,
        )
    console.print(table)


@app.command()
def doctor(name: str | None = typer.Argument(None, help="要体检的渠道名称")) -> None:
    """检查代理冲突、Base URL 规范性与接口连通性"""
    target_name, p = get_profile(name)
    for line in run_doctor(target_name, p):
        console.print(line)
