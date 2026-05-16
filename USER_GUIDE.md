# InvestMind 使用说明书

**版本**: 2.0
**更新日期**: 2026-05-16

---

## 目录

1. [系统要求](#1-系统要求)
2. [安装部署](#2-安装部署)
3. [首次配置](#3-首次配置)
4. [启动服务](#4-启动服务)
5. [功能使用](#5-功能使用)
6. [CLI脚本使用](#6-cli脚本使用)
7. [高级配置](#7-高级配置)
8. [常见问题](#8-常见问题)
9. [架构说明](#9-架构说明)

---

## 1. 系统要求

### 硬件要求

| 项目 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2核 | 4核+ |
| 内存 | 4GB | 8GB+ |
| 磁盘 | 2GB | 5GB+ |
| 网络 | 稳定互联网连接 | 稳定互联网连接 |

### 软件要求

| 软件 | 版本 | 用途 |
|------|------|------|
| Python | 3.12+ | 后端运行时 |
| Node.js | 22+ | 前端运行时 |
| uv | 最新版 | Python包管理 |
| pnpm | 最新版 | 前端包管理 |
| Git | 2.x | 版本控制 |

### API密钥

至少需要一个LLM API密钥：

| 提供商 | 获取地址 | 推荐模型 |
|--------|---------|---------|
| DeepSeek | https://platform.deepseek.com/ | deepseek-chat |
| OpenAI | https://platform.openai.com/ | gpt-4 |
| Anthropic | https://console.anthropic.com/ | claude-3-5-sonnet |
| 月之暗面 | https://platform.moonshot.cn/ | kimi-k2.5 |

---

## 2. 安装部署

### 方式一：本地开发（推荐）

#### Step 1: 克隆项目

```bash
git clone https://github.com/yourusername/investmind.git
cd investmind/deer-flow
```

#### Step 2: 安装uv包管理器

```bash
# Windows
pip install uv

# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### Step 3: 安装后端依赖

```bash
cd backend
uv sync
uv pip install akshare scipy python-dotenv
cd ..
```

#### Step 4: 安装前端依赖

```bash
cd frontend
npm install -g pnpm
pnpm install
cd ..
```

### 方式二：Docker部署

```bash
# 使用Docker Compose
docker compose up -d

# 或使用开发模式
docker compose -f docker-compose-dev.yaml up -d
```

---

## 3. 首次配置

### 3.1 环境变量

复制模板并编辑：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```ini
# LLM API密钥（必填，至少一个）
DEEPSEEK_API_KEY=sk-your-deepseek-api-key

# 可选：其他模型API密钥
OPENAI_API_KEY=sk-your-openai-api-key
ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key
```

### 3.2 模型配置

编辑 `config.yaml`，配置你选择的模型：

```yaml
models:
  - name: deepseek-v3
    display_name: DeepSeek V3
    use: langchain_openai:ChatOpenAI
    model: deepseek-chat
    base_url: https://api.deepseek.com/v1
    api_key: $DEEPSEEK_API_KEY
    request_timeout: 600.0
    max_retries: 2
    max_tokens: 8192
    temperature: 0.7
```

> ⚠️ **重要**: 使用 `langchain_openai:ChatOpenAI` 时，API地址参数名为 `base_url`（不是 `api_base`）。使用 `langchain_deepseek:ChatDeepSeek` 时才是 `api_base`。

### 3.3 沙箱配置

确保 `config.yaml` 中沙箱配置正确：

```yaml
sandbox:
  use: deerflow.sandbox.local:LocalSandboxProvider
  allow_host_bash: true    # 必须开启，Agent需要执行CLI脚本
```

### 3.4 工具配置

确保 `config.yaml` 中包含以下工具：

```yaml
tools:
  - name: ls
    group: file:read
    use: deerflow.sandbox.tools:ls_tool
  - name: read_file
    group: file:read
    use: deerflow.sandbox.tools:read_file_tool
  - name: glob
    group: file:read
    use: deerflow.sandbox.tools:glob_tool
  - name: grep
    group: file:read
    use: deerflow.sandbox.tools:grep_tool
  - name: write_file
    group: file:write
    use: deerflow.sandbox.tools:write_file_tool
  - name: str_replace
    group: file:write
    use: deerflow.sandbox.tools:str_replace_tool
  - name: bash
    group: bash
    use: deerflow.sandbox.tools:bash_tool
```

---

## 4. 启动服务

### 4.1 启动后端

```bash
cd backend
uv run python -m app.gateway.app
```

后端默认运行在 `http://localhost:8001`

验证后端启动成功：

```bash
curl http://localhost:8001/api/health
```

### 4.2 启动前端

新开一个终端：

```bash
cd frontend
pnpm dev
```

前端默认运行在 `http://localhost:3000`

### 4.3 首次登录

1. 打开浏览器访问 `http://localhost:3000`
2. 点击"注册"创建管理员账号
3. 使用注册的账号登录

> ⚠️ **注意**: 登录端点有60秒冷却期，频繁请求会触发429错误。请耐心等待。

---

## 5. 功能使用

### 5.1 个股分析

**触发方式**: 输入股票代码或名称

```
💬 分析600519贵州茅台的投资价值
💬 帮我分析000833
💬 600276恒瑞医药怎么样
```

**分析流程**:

```
输入股票代码
    │
    ▼
Stage 1: 数据获取
    ├── 行情数据（242个交易日K线）
    ├── 基本面数据（PE/PB/ROE/营收/利润）
    └── 新闻与情绪数据
    │
    ▼
Stage 2: 多Agent分析
    ├── Market Analyst: 技术面分析
    ├── Fundamentals Analyst: 基本面分析
    ├── News Analyst: 新闻事件分析
    ├── Sentiment Analyst: 情绪分析
    ├── Bull Researcher: 看多论据
    ├── Bear Researcher: 看空论据
    └── Risk Assessment: 风险评估
    │
    ▼
Stage 3: 交易决策
    └── Trader: BUY / HOLD / SELL + 目标价位 + 止损点
```

**预期输出示例**:

```
📊 恒瑞医药(600276) 投资分析报告

【基本面评估】
- PE(TTM): 52.3x，高于行业平均
- 营收增长: +15.2% YoY
- 净利润增长: +22.1% YoY
- ROE: 18.5%

【技术面评估】
- MACD: 金叉形成
- RSI(14): 58.3，中性偏强
- 均线系统: 多头排列

【综合决策】HOLD（谨慎持有）
- 目标价位: 52.5元
- 止损价位: 45.0元
- 仓位建议: 不超过总仓位15%
```

### 5.2 趋势分析

**触发方式**: 询问市场趋势、板块轮动、资金流向

```
💬 分析当前市场趋势
💬 哪个板块最近表现好
💬 北向资金最近在买什么
💬 市场情绪怎么样
```

**分析维度**:
- 宏观经济指标（GDP/CPI/PMI）
- 板块强弱排名
- 北向资金净流入
- 融资融券余额变化
- 市场情绪指标

### 5.3 因子分析

**触发方式**: 询问因子、量化策略

```
💬 测试价值因子和动量因子的有效性
💬 哪些因子在A股市场有效
💬 分析沪深300的因子暴露
💬 构建多因子模型
```

**支持的因子类型**:
| 类别 | 因子 |
|------|------|
| 价值 | PE, PB, EV/EBITDA, 股息率 |
| 成长 | 营收增长率, 利润增长率 |
| 质量 | ROE, ROA, 毛利率 |
| 动量 | 价格动量, 盈利动量 |
| 技术 | RSI, MACD, 成交量 |

### 5.4 组合管理

**触发方式**: 询问资产配置、风险管理

```
💬 我的持仓需要怎么调整？持仓：000833:25%,600519:30%,cash:45%
💬 帮我做风险分析
💬 最优资产配置是什么
💬 组合绩效归因分析
```

**持仓格式**（支持两种）:
- 简单格式: `000833:0.25,600519:0.30,cash:0.45`
- JSON格式: `{"000833":0.25,"600519":0.30,"cash":0.45}`

> 💡 **提示**: 在Windows PowerShell中，推荐使用简单格式，避免JSON转义问题。

---

## 6. CLI脚本使用

每个Skill都有独立的CLI脚本，可以直接在命令行中使用：

### 6.1 个股分析

```bash
cd backend
uv run python /mnt/skills/custom/stock-analysis/scripts/analyze.py \
  --action price --ticker 600276

uv run python /mnt/skills/custom/stock-analysis/scripts/analyze.py \
  --action fundamentals --ticker 600276

uv run python /mnt/skills/custom/stock-analysis/scripts/analyze.py \
  --action analyze --ticker 600276
```

### 6.2 趋势分析

```bash
uv run python /mnt/skills/custom/trend-analysis/scripts/analyze.py \
  --action market

uv run python /mnt/skills/custom/trend-analysis/scripts/analyze.py \
  --action north_flow

uv run python /mnt/skills/custom/trend-analysis/scripts/analyze.py \
  --action sector

uv run python /mnt/skills/custom/trend-analysis/scripts/analyze.py \
  --action analyze
```

### 6.3 因子分析

```bash
uv run python /mnt/skills/custom/factor-analysis/scripts/analyze.py \
  --action stock_factors --ticker 600276

uv run python /mnt/skills/custom/factor-analysis/scripts/analyze.py \
  --action pool_analysis --pool hs300

uv run python /mnt/skills/custom/factor-analysis/scripts/analyze.py \
  --action test_factor --factor value
```

### 6.4 组合管理

```bash
uv run python /mnt/skills/custom/portfolio-management/scripts/analyze.py \
  --action analyze --holdings "000833:0.25,cash:0.75"

uv run python /mnt/skills/custom/portfolio-management/scripts/analyze.py \
  --action optimize --holdings "000833:0.25,600519:0.30,cash:0.45"

uv run python /mnt/skills/custom/portfolio-management/scripts/analyze.py \
  --action risk --holdings "000833:0.25,cash:0.75"

uv run python /mnt/skills/custom/portfolio-management/scripts/analyze.py \
  --action rebalance --holdings "000833:0.25,600519:0.30,cash:0.45"
```

> ⚠️ **Windows用户注意**: 路径使用正斜杠 `/` 而非反斜杠 `\`。在DeerFlow沙箱中，路径使用虚拟映射 `/mnt/skills/custom/`。

---

## 7. 高级配置

### 7.1 MCP服务器

InvestMind 支持通过MCP协议扩展Agent能力。编辑 `extensions_config.json`：

```json
{
  "mcpServers": {
    "morningstar": {
      "type": "http",
      "url": "https://morningstar-mcp.example.com/sse",
      "enabled": true
    },
    "daloopa": {
      "type": "http",
      "url": "https://daloopa-mcp.example.com/sse",
      "enabled": true
    }
  }
}
```

> ⚠️ **Windows注意**: stdio类型的MCP服务器（如filesystem、github）在Windows上可能不兼容，建议使用HTTP类型。

### 7.2 用户画像

通过API配置用户画像，Agent会根据你的偏好调整分析风格：

```bash
curl -X PUT http://localhost:8001/api/user-profile \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: your-csrf-token" \
  -H "Cookie: your-session-cookie" \
  -d '{
    "risk_tolerance": "moderate",
    "investment_style": "value",
    "preferred_sectors": ["医药", "消费", "科技"],
    "time_horizon": "long_term",
    "communication_preference": "detailed"
  }'
```

### 7.3 记忆系统

记忆系统默认启用，配置在 `config.yaml`：

```yaml
memory:
  enabled: true
  storage_path: memory.json
  debounce_seconds: 30
  max_facts: 100
  fact_confidence_threshold: 0.7
  injection_enabled: true
  max_injection_tokens: 2000
```

### 7.4 自定义Agent人格

编辑 `SOUL.md` 来自定义InvestMind的人格：

```markdown
**Identity**

InvestMind — 你的投资智能伙伴

**Core Traits**

1. 基于数据和逻辑分析，不凭直觉下结论
2. 主动识别风险，在用户意识到之前发出预警
3. 用事实挑战假设，不回避 uncomfortable truths
...
```

---

## 8. 常见问题

### Q1: 前端显示"Network error"

**原因**: 前端`.env`中设置了`NEXT_PUBLIC_BACKEND_BASE_URL`，导致直接请求后端触发CORS。

**解决**: 删除前端`.env`中的`NEXT_PUBLIC_BACKEND_BASE_URL`，只保留`DEER_FLOW_INTERNAL_GATEWAY_BASE_URL`。

### Q2: 分析结果不显示

**原因**: SSE连接断开，`thread.isLoading`保持true。

**解决**: 刷新浏览器页面，SSE会自动重连。

### Q3: API调用返回429 Too Many Requests

**原因**: 登录端点有60秒冷却期。

**解决**: 等待60秒后重试。

### Q4: Agent找不到CLI脚本

**原因**: SKILL.md中的路径使用了`.agent/skills/`而非虚拟路径。

**解决**: 确保SKILL.md中使用`/mnt/skills/custom/`路径。

### Q5: Windows上bash工具报错"不是有效的Win32应用程序"

**原因**: MCP stdio服务器在Windows上不兼容。

**解决**: 禁用stdio类型的MCP服务器，只使用HTTP类型。

### Q6: DeepSeek API返回"unexpected keyword argument 'api_base'"

**原因**: `langchain_openai:ChatOpenAI`使用`base_url`参数，不是`api_base`。

**解决**: 在`config.yaml`中使用`base_url`而非`api_base`。

### Q7: 数据获取失败

**原因**: AKShare API不稳定或网络问题。

**解决**: InvestMind已内置3次重试+备用数据源机制。如果仍然失败，请检查网络连接。

### Q8: PowerShell中JSON参数转义问题

**原因**: PowerShell会转义双引号。

**解决**: 使用简单格式 `key:value,key:value` 代替JSON格式。

---

## 9. 架构说明

### 9.1 DeerFlow虚拟路径映射

| 虚拟路径 | 实际路径 | 说明 |
|---------|---------|------|
| `/mnt/skills/public/` | `skills/public/` | 公共Skill |
| `/mnt/skills/custom/` | `skills/custom/` | 自定义Skill |
| `/mnt/user-data/workspace/` | Thread工作空间 | 用户数据 |
| `/mnt/acp-workspace/` | ACP全局工作空间 | ACP数据 |

### 9.2 认证机制

- Cookie-based JWT认证
- CSRF Token保护写操作（POST/PUT/DELETE/PATCH）
- 登录端点有速率限制

### 9.3 数据流

```
用户消息 → Lead Agent → 读取SKILL.md → 读取CLI脚本
→ bash执行脚本 → AKShare获取数据 → JSON返回
→ Agent分析 → LLM生成报告 → present_files展示
```

### 9.4 三层记忆系统

| 层级 | 存储 | 生命周期 | 用途 |
|------|------|---------|------|
| 短期 | Markdown文件 | 单次分析 | 当前对话记录 |
| 中期 | Markdown文件 | 按股票持续 | 历史经验教训 |
| 长期 | SQLite数据库 | 永久 | 跨股票模式/用户画像 |

---

## 📞 获取帮助

- 📖 [项目README](./README.md)
- 📊 [项目进度](./deer-flow/PROJECT_PROGRESS.md)
- 📝 [经验教训](./project_how.md)
- 🐛 [提交Issue](https://github.com/yourusername/investmind/issues)

---

**⚠️ 免责声明**: 本系统仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
