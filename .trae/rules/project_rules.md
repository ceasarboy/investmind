## ACP 软件开发流程 - TradingAgents 项目规则

本项目采用 ACP（Agile, Collaborative, Progressive）软件开发方式。

---

## 1. 项目文档索引

### 1.1 架构文档
| 文档 | 路径 | 说明 |
|------|------|------|
| 系统架构设计 | `docs/architecture/personal_investment_advisor_architecture.md` | 个人投资顾问系统完整架构 |
| 实施计划 | `docs/plan/implementation_plan.md` | 分阶段实施计划 |
| 项目架构说明 | `PROJECT_ARCHITECTURE.md` | 原项目架构说明 |

### 1.2 开发日志
| 文档 | 路径 | 说明 |
|------|------|------|
| 经验教训 | `project_how.md` | 每日经验教训总结（ACP要求） |

### 1.3 配置文件
| 文件 | 路径 | 说明 |
|------|------|------|
| 用户画像 | `config/user_profile.json` | 用户风险偏好等配置 |
| 默认配置 | `tradingagents/default_config.py` | 系统默认配置 |

---

## 2. 项目模块说明

### 2.1 核心模块
```
tradingagents/
├── agents/                     # Agent系统
│   ├── analysts/               # 分析师Agent（市场、基本面、新闻、社交）
│   ├── researchers/            # 研究员Agent（牛熊、研究经理）
│   ├── traders/                # 交易员Agent
│   ├── risk/                   # 风险分析Agent
│   └── utils/                  # 工具模块
│       ├── memory/             # 记忆系统（新增）
│       │   ├── short_term.py   # 短期记忆（MD文件）
│       │   ├── medium_term.py  # 中期记忆（MD文件）
│       │   └── long_term.py    # 长期记忆（SQLite）
│       ├── conversation/       # 对话管理（新增）
│       │   ├── manager.py      # ConversationManager
│       │   └── safety_words.py # 安全词配置
│       ├── review/             # 复盘管理（新增）
│       │   ├── scheduler.py    # 自动复盘
│       │   └── manual.py       # 手动复盘
│       ├── user_profile/       # 用户画像（新增）
│       │   └── manager.py      # UserProfileManager
│       ├── market_tools.py     # 市场分析工具
│       ├── data_validator.py   # 数据验证
│       └── risk_constraints.py # 风险约束
├── graph/                      # 工作流图
│   ├── trading_graph.py        # 主流程（修改：集成对话）
│   ├── setup.py                # 图设置（修改：增加对话节点）
│   ├── conditional_logic.py    # 条件逻辑
│   └── reflection.py           # 反思模块
├── dataflows/                  # 数据流
│   ├── akshare_data.py         # A股数据获取
│   ├── market_data.py          # 市场数据
│   └── interface.py            # 数据接口
└── llm_clients/                # LLM客户端
    └── factory.py              # LLM工厂
```

### 2.2 记忆存储目录
```
memory/
├── short/                      # 短期记忆（MD文件）
│   └── {date}_{ticker}_{agent}_dialogue.md
├── medium/                     # 中期记忆（MD文件）
│   └── {ticker}_lessons.md
└── long/                       # 长期记忆（SQLite）
    └── investment_wisdom.db
```

---

## 3. 开发流程检查清单

### 3.1 需求分析阶段
- [ ] 理解用户需求
- [ ] 编写架构文档
- [ ] 编写实施计划
- [ ] 用户确认设计

### 3.2 开发阶段
- [ ] 按实施计划分阶段开发
- [ ] 每阶段完成后自测
- [ ] 记录开发日志到 `project_how.md`

### 3.3 测试阶段
- [ ] 单元测试
- [ ] 集成测试
- [ ] 端到端测试

### 3.4 验收阶段
- [ ] 功能验收
- [ ] 性能验收
- [ ] 用户体验验收

---

## 4. 记忆系统使用规范

### 4.1 短期记忆
- **用途**：记录当前分析流程的对话
- **格式**：Markdown文件
- **命名**：`{date}_{ticker}_{agent}_dialogue.md`
- **生命周期**：单次分析，结束后归档到中期记忆

### 4.2 中期记忆
- **用途**：股票的历史经验教训，供Agent学习
- **格式**：Markdown文件
- **命名**：`{ticker}_lessons.md`
- **生命周期**：按股票持续累积

### 4.3 长期记忆
- **用途**：跨股票的模式识别、用户画像、Agent信任度
- **格式**：SQLite数据库
- **路径**：`memory/long/investment_wisdom.db`
- **生命周期**：永久保存

---

## 5. 对话安全词列表（达成共识标志）

**安全词含义**：表示用户与Agent已就分析意见达成共识，没有任何异议，可以进入下一步。

默认安全词（可配置）：
- `我们达成一致了` ⭐ **推荐**
- `同意你的分析`
- `没有异议`
- `继续`
- `下一个`

**注意**：安全词不是简单的"结束对话"，而是**双方达成共识的确认**。如果用户仍有疑问，应继续讨论，不应使用安全词强行结束。

---

## 6. 代码规范

### 6.1 命名规范
- 类名：PascalCase（如 `ConversationManager`）
- 函数名：snake_case（如 `start_dialogue`）
- 常量：UPPER_CASE（如 `DEFAULT_SAFETY_WORDS`）

### 6.2 文档规范
- 所有公共类和方法必须有docstring
- 复杂逻辑需要注释说明
- 架构变更需要更新架构文档

### 6.3 测试规范
- 新模块必须有单元测试
- 集成测试覆盖主要流程
- 测试用例命名清晰

---

## 7. 风险管控

| 风险 | 应对措施 |
|------|---------|
| LLM API不稳定 | 实现重试机制 |
| 记忆数据量大 | 定期归档，限制数量 |
| 对话流程复杂 | 分阶段实现，保持模块化 |
| 用户需求变更 | 保持接口稳定，便于扩展 |

---

## 8. 版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-05-04 | 初始版本，个人投资顾问架构 |

---

**维护人**: AI Assistant
**更新日期**: 2026-05-04
