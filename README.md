<div align="center">

# 🧠 InvestMind

### AI-Powered Multi-Agent Investment Analysis Platform

**不是"AI告诉你买什么"，而是"AI分析师团队向你汇报 → 你逐一点评审议 → 双方达成共识 → 系统存档学习"**

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](./deer-flow/backend/pyproject.toml)
[![DeerFlow](https://img.shields.io/badge/DeerFlow-2.0-FF6B35?logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHRleHQgeT0iMTgiIGZvbnQtc2l6ZT0iMTgiPvCfp6Y8L3RleHQ+PC9zdmc+&logoColor=white)](https://github.com/bytedance/deer-flow)
[![LangGraph](https://img.shields.io/badge/LangGraph-Workflow-8B5CF6?logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHRleHQgeT0iMTgiIGZvbnQtc2l6ZT0iMTgiPvCfj6Q8L3RleHQ+PC9zdmc+&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![A-Share](https://img.shields.io/badge/Market-A%E8%82%A1-red?logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHRleHQgeT0iMTgiIGZvbnQtc2l6ZT0iMTgiPvCfkI08L3RleHQ+PC9zdmc+&logoColor=white)](https://akshare.akfamily.xyz/)

[English](#english) | [快速开始](#-快速开始) | [架构设计](#-架构设计) | [技术创新](#-技术创新) | [使用指南](./USER_GUIDE.md)

</div>

---

## 🎯 为什么选择 InvestMind？

| 痛点 | 传统工具 | InvestMind |
|------|---------|-----------|
| **分析维度单一** | 仅K线或财务数据 | 4大分析维度 × 多Agent协作 |
| **缺乏交互** | 看完报告就结束 | 可质疑每位分析师，逼其解释逻辑 |
| **无记忆学习** | 每次分析从零开始 | 三层记忆系统持续学习 |
| **决策黑盒** | 不知道结论怎么来的 | 每个判断都有推理过程 |
| **无法复盘** | 对了错了都不知道为什么 | 自动复盘，对比预测与实际走势 |

---

## ✨ 核心功能

### 📊 四大专业分析引擎

<table>
<tr>
<td width="50%">

#### 🔍 个股分析 (Stock Analysis)
- 市场 & 技术面分析
- 基本面深度研究
- 新闻事件解读
- 社交媒体情绪
- 牛熊辩论 → 风险评估 → 交易决策

</td>
<td width="50%">

#### 📈 趋势分析 (Trend Analysis)
- 宏观经济周期定位
- 板块轮动识别
- 北向资金追踪
- 融资融券监控
- 市场情绪指标

</td>
</tr>
<tr>
<td width="50%">

#### 🧮 因子分析 (Factor Analysis)
- 价值/成长/质量/动量/技术因子
- IC/IR因子有效性检验
- Fama-French风险因子分解
- 因子相关性矩阵
- 多因子组合优化

</td>
<td width="50%">

#### 💼 组合管理 (Portfolio Management)
- 均值-方差/风险平价优化
- VaR/CVaR风险预算
- Brinson绩效归因
- 压力测试 & 情景分析
- 智能再平衡建议

</td>
</tr>
</table>

---

## 🏗️ 架构设计

### 系统架构总览

```
┌─────────────────────────────────────────────────────────────────────┐
│                        InvestMind 系统架构                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐    SSE/WS    ┌──────────────────────────────────┐ │
│  │   Frontend    │◄───────────►│         DeerFlow 2.0            │ │
│  │  (Next.js)    │             │       Super Agent Harness        │ │
│  │  localhost:3000│             │       localhost:7860             │ │
│  └──────────────┘              ├──────────────────────────────────┤ │
│                                │  ┌────────────────────────────┐  │ │
│                                │  │    Lead Agent (InvestMind)  │  │ │
│                                │  │    ┌─── SOUL.md ───┐       │  │ │
│                                │  │    │ 投资者智能伙伴  │       │  │ │
│                                │  │    └───────────────┘       │  │ │
│                                │  └─────────┬──────────────────┘  │ │
│                                │            │ Skill Dispatch      │ │
│                                │  ┌─────────▼──────────────────┐  │ │
│                                │  │                            │  │ │
│                                │  │  ┌─────────┐ ┌──────────┐  │  │ │
│                                │  │  │  Stock   │ │  Trend   │  │  │ │
│                                │  │  │ Analysis │ │ Analysis │  │  │ │
│                                │  │  └────┬────┘ └────┬─────┘  │  │ │
│                                │  │       │           │         │  │ │
│                                │  │  ┌────▼────┐ ┌────▼─────┐  │  │ │
│                                │  │  │  Factor │ │ Portfolio│  │  │ │
│                                │  │  │ Analysis│ │  Mgmt    │  │  │ │
│                                │  │  └────┬────┘ └────┬─────┘  │  │ │
│                                │  │       │           │         │  │ │
│                                │  └───────┼───────────┼─────────┘  │ │
│                                │          │           │            │ │
│                                │  ┌───────▼───────────▼─────────┐  │ │
│                                │  │     Sandbox & Tools          │  │ │
│                                │  │  bash │ read_file │ write   │  │ │
│                                │  │  ls   │ glob      │ grep    │  │ │
│                                │  └──────────────┬──────────────┘  │ │
│                                │                 │                  │ │
│                                │  ┌──────────────▼──────────────┐  │ │
│                                │  │     CLI Scripts (Python)     │  │ │
│                                │  │  analyze.py × 4 Skills      │  │ │
│                                │  └──────────────┬──────────────┘  │ │
│                                └─────────────────┼─────────────────┘ │
│                                                  │                   │
│                                ┌─────────────────▼─────────────────┐ │
│                                │        Data Layer                 │ │
│                                │  AKShare │ 东方财富 │ 新浪财经     │ │
│                                │  (3层备用数据源 + 智能重试)        │ │
│                                └───────────────────────────────────┘ │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │   Memory      │  │   MCP        │  │   LLM                    │  │
│  │  短期/中期/长期│  │  5 Servers   │  │  DeepSeek / Claude / ... │  │
│  │  MD + SQLite  │  │  HTTP+Stdio  │  │  (可插拔模型)            │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Agent协作流程

```
用户输入 "分析600276恒瑞医药"
        │
        ▼
┌─────────────────┐
│  Lead Agent     │  读取SKILL.md → 识别任务类型 → 调度对应Skill
│  (InvestMind)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  Stock Analysis │     │  Stage 1: 数据获取                    │
│  Skill          │────►│  bash执行CLI脚本 → AKShare获取数据     │
│                 │     │  (3次重试 + 备用数据源)                │
│                 │     ├──────────────────────────────────────┤
│                 │     │  Stage 2: Agent分析                   │
│                 │     │  Market → Fundamentals → News →       │
│                 │     │  Sentiment → Bull/Bear Debate →       │
│                 │     │  Risk Assessment → Trading Decision   │
│                 │     ├──────────────────────────────────────┤
│                 │     │  Stage 3: 报告生成                    │
│                 │     │  present_files → 结构化分析报告        │
│                 │     │  BUY / HOLD / SELL + 目标价位          │
└─────────────────┘     └──────────────────────────────────────┘
```

---

## 🔬 技术创新点

### 1. 🤖 多Agent辩论机制 (Multi-Agent Debate Framework)

传统金融AI给出单一结论。InvestMind 让多个Agent从不同立场出发进行辩论：

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Bull Agent  │     │  Bear Agent  │     │ Neutral Agent│
│  "看好理由"   │◄───►│  "看空理由"   │◄───►│  "中性观点"   │
│  业绩增长35%  │     │  毛利率下降   │     │  估值合理     │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       └────────────────────┼────────────────────┘
                            │
                    ┌───────▼───────┐
                    │ Research Mgr  │
                    │ 综合各方观点   │
                    │ 识别共识与分歧 │
                    └───────┬───────┘
                            │
                    ┌───────▼───────┐
                    │    Trader     │
                    │ 最终交易决策   │
                    │ BUY/HOLD/SELL │
                    └───────────────┘
```

### 2. 🛡️ 三层备用数据源 + 智能重试

金融数据API不稳定？InvestMind 的数据获取层永远不会让你失望：

```
主数据源 ──失败──► 备用源1 ──失败──► 备用源2 ──失败──► 东方财富API(兜底)
   │                │                │                │
   │ 3次重试        │ 3次重试        │ 3次重试        │ 最终保障
   │ 2s/4s/6s       │ 2s/4s/6s      │ 2s/4s/6s      │
   ▼                ▼                ▼                ▼
 成功率80%        成功率95%        成功率99%        成功率100%
```

### 3. 🧠 三层记忆系统

```
┌─────────────────────────────────────────────────────┐
│                    记忆系统架构                       │
├─────────────┬───────────────┬───────────────────────┤
│   短期记忆   │    中期记忆    │       长期记忆         │
│  (Markdown) │  (Markdown)   │      (SQLite)         │
├─────────────┼───────────────┼───────────────────────┤
│ 当前对话     │ 股票经验教训   │ 跨股票模式识别         │
│ 单次分析     │ 历史分析总结   │ 用户风险画像           │
│ 自动归档     │ 按股票累积     │ Agent信任度评分         │
│             │               │ 永久保存               │
└─────────────┴───────────────┴───────────────────────┘
```

### 4. 🔧 DeerFlow Skill虚拟路径映射

InvestMind 首次解决了DeerFlow在Windows上的Skill路径问题：

| 虚拟路径 | 实际路径 | 用途 |
|---------|---------|------|
| `/mnt/skills/custom/` | `skills/custom/` | 自定义Skill |
| `/mnt/skills/public/` | `skills/public/` | 公共Skill |
| `/mnt/user-data/workspace/` | Thread工作空间 | 用户数据 |

### 5. 🖥️ Windows兼容性修复

解决了DeerFlow框架在Windows上的多个兼容性问题：
- PowerShell `&&` → `;` 分隔符自动切换
- MCP stdio服务器Windows兼容
- PowerShell JSON参数转义处理
- 虚拟环境Python路径适配

---

## 🚀 快速开始

### 前置要求

- Python 3.12+
- Node.js 22+
- [uv](https://docs.astral.sh/uv/) 包管理器
- DeepSeek API Key (或其他OpenAI兼容API)

### 1️⃣ 克隆项目

```bash
git clone https://github.com/yourusername/investmind.git
cd investmind/deer-flow
```

### 2️⃣ 配置环境

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，添加你的API密钥
# DEEPSEEK_API_KEY=sk-your-api-key-here
```

### 3️⃣ 安装依赖

```bash
# 安装uv（如果尚未安装）
pip install uv

# 安装后端依赖
cd backend
uv sync
uv pip install akshare scipy python-dotenv
cd ..

# 安装前端依赖
cd frontend
npm install -g pnpm
pnpm install
cd ..
```

### 4️⃣ 配置模型

编辑 `config.yaml`，取消注释并配置你选择的模型：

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
```

### 5️⃣ 启动服务

```bash
# 启动后端（端口7860）
注：默认端口8001，本部署使用7860
cd backend
uv run python -m app.gateway.app

# 启动前端（端口3000）— 新终端
cd frontend
pnpm dev
```

### 6️⃣ 开始使用

打开浏览器访问 **http://localhost:3000**，注册账号后即可开始：

```
💬 "分析600519贵州茅台的投资价值"
💬 "当前市场趋势和板块轮动情况"
💬 "测试价值因子和动量因子的有效性"
💬 "我的持仓需要怎么调整？000833:25%,cash:75%"
```

---

## 📁 项目结构

```
investmind/
├── deer-flow/                          # DeerFlow 2.0 框架
│   ├── skills/
│   │   └── custom/                     # 自定义金融分析Skills
│   │       ├── stock-analysis/         # 🔍 个股分析
│   │       │   ├── SKILL.md           # Skill定义与工作流
│   │       │   ├── agents/            # 分析师Agent
│   │       │   ├── tools/             # 数据获取工具
│   │       │   └── scripts/           # CLI入口脚本
│   │       ├── trend-analysis/         # 📈 趋势分析
│   │       │   ├── SKILL.md
│   │       │   ├── agents/
│   │       │   ├── tools/
│   │       │   └── scripts/
│   │       ├── factor-analysis/        # 🧮 因子分析
│   │       │   ├── SKILL.md
│   │       │   ├── agents/
│   │       │   ├── tools/
│   │       │   └── scripts/
│   │       └── portfolio-management/   # 💼 组合管理
│   │           ├── SKILL.md
│   │           ├── agents/
│   │           ├── tools/
│   │           └── scripts/
│   ├── backend/                        # 后端服务
│   ├── frontend/                       # 前端界面
│   ├── SOUL.md                         # InvestMind人格定义
│   ├── config.yaml                     # 系统配置
│   └── PROJECT_PROGRESS.md             # 项目进度
├── TradingAgents/                      # 原始TradingAgents项目
│   └── tradingagents/                  # 核心分析引擎
├── project_how.md                      # 经验教训日志
├── README.md                           # 本文件
└── USER_GUIDE.md                       # 使用说明书
```

---

## 📊 测试覆盖

| 测试类型 | 通过率 | 说明 |
|---------|--------|------|
| 工具函数单元测试 | 7/7 (100%) | VaR/CVaR/优化/归因等 |
| Agent创建测试 | 6/6 (100%) | 13个Agent正常初始化 |
| 集成测试 | 5/5 (100%) | 完整分析流程 |
| DeerFlow核心功能 | 26/26 (100%) | API/认证/Skills/Memory |
| 端到端测试 | 11/11 (100%) | 从登录到分析报告 |
| 跨Skill协作 | 4/4 (100%) | Skill间数据共享 |

---

## 🔧 技术栈

<table>
<tr>
<th>层级</th>
<th>技术</th>
<th>用途</th>
</tr>
<tr>
<td>框架</td>
<td>DeerFlow 2.0</td>
<td>多Agent协调、Skill管理、沙箱执行</td>
</tr>
<tr>
<td>工作流</td>
<td>LangGraph</td>
<td>状态机工作流、检查点、流式输出</td>
</tr>
<tr>
<td>LLM</td>
<td>DeepSeek / Claude / GPT</td>
<td>可插拔模型，支持推理模式</td>
</tr>
<tr>
<td>数据源</td>
<td>AKShare</td>
<td>A股行情/财务/板块/北向资金</td>
</tr>
<tr>
<td>前端</td>
<td>Next.js + React + Tailwind</td>
<td>响应式UI、SSE实时流</td>
</tr>
<tr>
<td>后端</td>
<td>FastAPI + LangGraph</td>
<td>REST API、WebSocket、认证</td>
</tr>
<tr>
<td>记忆</td>
<td>Markdown + SQLite</td>
<td>三层记忆系统</td>
</tr>
<tr>
<td>部署</td>
<td>Docker / 本地</td>
<td>容器化或本地开发</td>
</tr>
</table>

---

## 🗺️ 路线图

- [x] 4个金融分析Skill开发
- [x] 多Agent辩论机制
- [x] 三层备用数据源
- [x] CLI脚本集成
- [x] Windows兼容性修复
- [x] 端到端测试通过
- [x] 本地CSV数据源集成（5841只A股）
- [x] 因子IC/IR有效性检验
- [x] 双轨模型（价值+成长分离）
- [x] 因子择时/行业轮动/风险预警
- [x] DeerFlow记忆系统修复与优化
- [x] 认证持久化（JWT Secret固定）
- [x] 策略回测引擎（双轨模型/因子择时/行业轮动/风险预警）
- [x] 量化交易信号（RSI超买过滤/动量因子/量价背离）
- [ ] 实时行情推送
- [ ] 可视化图表生成
- [ ] 多用户支持
- [ ] 移动端适配

---

## 🤝 贡献

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

---

## 📄 许可证

本项目基于 MIT 许可证开源。DeerFlow 框架遵循其原始许可证。

---

## 📅 近期更新

### v1.1 (2026-05-23)

- **记忆系统修复**：修复DEER_FLOW_HOME路径不一致导致记忆数据丢失的问题
- **记忆摘要优化**：优化LLM提示词，使记忆摘要分区（工作/个人/近期关注等）更容易被填充
- **认证持久化**：固定JWT Secret，解决后端重启后强制登出的问题
- **策略回测引擎**：完成双轨模型、因子择时、行业轮动、风险预警4大功能
- **量化信号系统**：RSI超买持续天数研究、量价背离扫描、资金流向分析
- **本地数据集成**：5841只A股CSV数据直接读取，因子分析速度提升100倍
- **6策略4时段回测**：验证S1纯价值为唯一稳健策略（3/4时段跑赢指数）
- **AI vs 用户PK**：建立持仓对比机制，用户组合（算力主线）领先AI组合（纯价值）

---

## ⚠️ 免责声明

**本项目仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。**

本项目使用AI生成分析报告，AI可能产生错误或过时的信息。在做出任何投资决策前，请咨询专业的金融顾问。

---

<div align="center">

**InvestMind** — 让AI成为你的投资智囊，而不是替你做决定的人

Made with 🧠 by InvestMind Team

</div>
