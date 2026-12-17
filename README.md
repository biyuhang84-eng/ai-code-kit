# ai-code-kit ⚡

> **Claude Code / Cursor / Codex 多渠道 API 一键切换 · OpenAI + Anthropic 双协议真实并发测速（TTFT / TPS）· 401 / 404 / 524 一键排错**

面向 **Claude Code / Cursor / Cline / Codex** 开发者的轻量级 CLI 工具：
- **多渠道安全切换**：支持 `eval` 注入环境变量（不杀终端）与 `~/.claude/settings.json` 自动备份原子写入。
- **双协议真实测速**：原生支持 OpenAI `/v1/chat/completions` 与 Anthropic `/v1/messages`，解析真实 `usage` 统计 TTFT 与 TPS，一键导出 Markdown 对比表。
- **一键排错体检**：自动检测大小写代理环境变量冲突、Base URL `/v1` 规范性与 401/403/404/429/502/524 报错原因。

## 安装
```bash
git clone https://github.com/biyuhang84-eng/ai-code-kit.git
cd ai-code-kit
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 快速上手
### 1. 初始化多渠道配置
```bash
ai-code-kit init
```
配置文件生成在 `~/.ai-code-kit/profiles.json`，内置 `official-anthropic`、`openrouter`、`whitewhale`（[白鲸智能](https://whitewhale.chat)，兼容 OpenAI/Anthropic 双协议）等预设模板，填入对应 Key 即可使用，也可自由增删其他渠道。

### 2. 安全切换当前终端环境变量
- **macOS / Linux (bash/zsh)：** `eval "$(ai-code-kit env whitewhale)"`
- **Windows (PowerShell)：** `ai-code-kit env whitewhale --shell powershell | Invoke-Expression`

### 3. 一键写入 Claude Code 配置
自动将 `~/.claude/settings.json` 备份为 `settings.json.bak` 并原子合并写入：
```bash
ai-code-kit use whitewhale --claude
```

### 4. 多渠道并发测速（支持导出 Markdown）
```bash
ai-code-kit bench --profiles official-anthropic,whitewhale --model claude-sonnet-4-5 --md
```

### 5. 一键体检与报错排查
```bash
ai-code-kit doctor whitewhale
```

## 开源协议
MIT
