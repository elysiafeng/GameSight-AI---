# GameSight AI - 游戏舆情智能分析平台

> **声明**：本项目仅供个人学习研究使用。受限于网络环境和平台反爬机制，无法大规模采集真实数据，分析结果仅供参考，不可用于商业决策。

## 功能概述

- 多源爬虫引擎（TapTap / Bilibili / NGA）
- NLP 文本处理（情感分析、关键词提取、主题聚类）
- LLM 深度洞察（支持 DeepSeek / OpenAI）
- 可视化图表（情感饼图、趋势图、词云、话题分布）
- Streamlit Web 操作台

## 快速开始

### 环境要求

- Python 3.10+
- Windows / macOS / Linux

### 安装

```bash
pip install -r requirements.txt

# 可选：安装 Playwright 浏览器（B 站爬虫需要）
playwright install chromium
```

### 配置 LLM（可选）

复制 `.env.example` 为 `.env`，填入 API Key：

```
LLM_API_KEY=your_key_here
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

> 不配置 API Key 也可使用，平台会自动降级为 NLP 模板化分析。

### 启动

```bash
python run.py
# 或
streamlit run gamesight_ai/ui/app.py
```

访问 `http://localhost:8501`

## 技术路线

```
用户输入 → Streamlit 前端
              │
     ┌───────┴────────┐
     │  项目管理模块    │
     │  分析配置模块    │
     └───────┬────────┘
              │
     ┌───────▼────────────────────────────┐
     │          核心分析流水线 (Pipeline)   │
     │                                    │
     │  ┌──────────┐   ┌───────────────┐  │
     │  │ 数据采集  │   │ requests + BS4│  │
     │  │ (Crawler) │   │ + Playwright  │  │
     │  └────┬─────┘   └───────────────┘  │
     │       │                             │
     │  ┌────▼─────────────────────────┐  │
     │  │ 文本处理 (Processing)         │  │
     │  │ jieba + SnowNLP + gensim LDA │  │
     │  └────┬─────────────────────────┘  │
     │       │                             │
     │  ┌────▼─────────────────────────┐  │
     │  │ AI 分析 (Analysis)            │  │
     │  │ LLM 深度分析 / NLP 降级       │  │
     │  └────┬─────────────────────────┘  │
     │       │                             │
     │  ┌────▼─────────────────────────┐  │
     │  │ 报告生成 (Reporting)          │  │
     │  │ matplotlib 图表 + Jinja2 模板 │  │
     │  └──────────────────────────────┘  │
     └────────────────────────────────────┘
              │
     ┌───────▼────────┐
     │  SQLite 持久化  │
     └────────────────┘
```

### 技术栈明细

| 模块 | 技术选型 | 说明 |
|------|---------|------|
| 爬虫 | requests + BeautifulSoup + Playwright | 三渠道并行采集 |
| 数据库 | SQLite + SQLAlchemy ORM | 轻量级本地存储 |
| 分词 | jieba | 中文分词 + TF-IDF |
| 情感分析 | SnowNLP | 基于贝叶斯的轻量情感模型 |
| 主题建模 | gensim LDA | 无监督文本聚类 |
| LLM | OpenAI SDK (DeepSeek/GPT) | 自然语言深度洞察 |
| 可视化 | matplotlib + wordcloud | PNG 静态图表 |
| 报告 | Jinja2 + markdown | 模板化 Markdown 输出 |
| 前端 | Streamlit | 极简 Python Web UI |

## 已知局限与问题

### 数据采集

- **TapTap**：API 接口偶发性限流，大面积爬取可能被暂时封禁
- **Bilibili**：依赖 Playwright 模拟浏览器，需要额外安装 Chromium；API 接口有频率限制
- **NGA**：论坛反爬机制较严格，成功率偏低

> 当所有渠道爬取失败时，系统会自动生成模拟样本数据用于演示流程。模拟数据标注为 `sample_user` 来源，内容为固定模板，不具备真实分析价值。

### NLP 分析

- SnowNLP 基于通用语料训练，对游戏领域黑话（如"抽卡"、"保底"、"长草"等）的识别存在偏差
- LDA 主题聚类结果受数据量影响，少量数据下主题划分可能不准确

### LLM 分析

- 依赖 DeepSeek / OpenAI 等第三方 API，需要有效的 API Key
- API 调用失败时自动降级为 NLP 模板化输出

### 可视化

- 图表为静态 PNG，不支持 pyecharts 交互式图表
- Windows 下需要系统中存在中文字体（微软雅黑/宋体）

## 项目结构

```
gamesight_ai/
├── config.py              # 全局配置 (.env 加载)
├── core/
│   ├── pipeline.py        # 分析流水线编排
│   └── pipeline_state.py  # 状态跟踪
├── project/
│   ├── manager.py         # 项目管理
│   └── generator.py       # ID 生成器
├── crawlers/
│   ├── base.py            # 爬虫抽象基类
│   ├── taptap.py          # TapTap API 爬虫
│   ├── bilibili.py        # Bilibili API + Playwright
│   ├── nga.py             # NGA HTML 爬虫
│   └── registry.py        # 爬虫注册中心
├── storage/
│   ├── database.py        # 数据库引擎
│   ├── models.py          # SQLAlchemy ORM
│   └── repository.py      # 数据访问层
├── processing/
│   ├── cleaner.py         # 文本清洗
│   ├── sentiment.py       # 情感分析
│   ├── keywords.py        # 关键词提取
│   └── topics.py          # LDA 主题聚类
├── analysis/
│   ├── llm_client.py      # OpenAI 兼容客户端
│   ├── prompts.py         # LLM Prompt 模板
│   ├── analyzer.py        # 分析编排器
│   └── comparator.py      # 竞品对比
├── reporting/
│   ├── charts.py          # matplotlib 图表
│   ├── generator.py       # Jinja2 报告生成
│   ├── versioning.py      # 报告版本管理
│   └── templates/         # 报告 Jinja2 模板
└── ui/
    ├── app.py             # Streamlit 入口
    ├── pages/             # 各功能页面
    └── components/        # 可复用 UI 组件
```

## 许可证

本项目仅供个人学习与研究使用。请勿用于商业用途。数据采集请遵守目标平台的 robots.txt 及相关法律法规。
