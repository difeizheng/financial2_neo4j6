# 财务模型知识图谱系统

## 项目概述

本系统将Excel财务模型转换为知识图谱，支持：
- Excel解析与公式依赖提取
- 三层节点模型（Cell → Entity → Business）
- Neo4j图谱存储
- 变化传播与重算机制
- Streamlit可视化界面

## 快速开始

### 1. 配置环境变量

**重要**: 请先配置 `.env` 文件，避免泄露敏感信息。

```bash
# 复制示例配置文件
cp .env.example .env

# 编辑 .env 文件，填写你的实际配置
# Windows: 使用记事本打开
notepad .env
# Linux/Mac: 使用编辑器
nano .env
```

需要配置的内容：
- Neo4j数据库连接信息
- LLM API密钥（Claude/GPT-4）

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行测试

```bash
# 运行第一阶段测试（Excel解析）
python tests/test_phase1.py

# 运行第二阶段测试（图谱构建）
python tests/test_phase2.py

# 运行第三阶段测试（Neo4j存储，需要Neo4j服务）
python tests/test_phase3.py
```

### 4. 启动界面

```bash
streamlit run app/main_app.py
```

## 配置说明

### .env 文件配置

所有敏感配置信息存放在 `.env` 文件中：

**请勿将 `.env` 文件提交到Git仓库！**

配置项说明：

| 配置项 | 说明 | 示例 |
|------|------|------|
| `NEO4J_URI` | Neo4j连接地址 | `bolt://localhost:7687` |
| `NEO4J_USER` | Neo4j用户名 | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j密码 | `your-password` |
| `LLM_API_TYPE` | API类型 | `cloud` 或 `local` |
| `LLM_API_URL` | API地址 | Claude/GPT地址 |
| `LLM_MODEL` | 模型名称 | `claude-3-opus-20240229` |
| `LLM_API_KEY` | **API密钥** | `your-api-key` |

### Neo4j配置

1. 安装Neo4j: https://neo4j.com/download/
2. 启动服务: `neo4j console`
3. 在 `.env` 中配置连接信息

### LLM配置

支持两种LLM:

**Claude（默认）**:
```
LLM_API_URL=https://api.anthropic.com/v1
LLM_MODEL=claude-3-opus-20240229
LLM_API_KEY=your-claude-key
```

**GPT-4**:
```
LLM_API_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4
LLM_API_KEY=your-openai-key
```

## 项目结构

```
financial_graph/
├── config/           # 配置文件
│   └────settings.py   # 配置加载（读取.env)
├── core/             # 核心模块
│   ├── excel_parser.py
│   ├── formula_parser.py
│   ├── entity_extractor.py
│   ├── graph_builder.py
│   ├── graph_writer.py
│   ├── graph_query.py
│   └── change_propagator.py
├── models/           # 数据模型
│   ├── cell_node.py
│   ├── entity_node.py
│   ├── business_node.py
│   └──── graph_edge.py
├── utils/            # 工具模块
│   └──── neo4j_client.py
│   └──── llm_client.py
├── app/              # Streamlit界面
│   └──── main_app.py
├── tests/            # 测试文件
├── data/             # 数据存储
│   ├── excel/
│   ├── json/
│   └──── logs/
├── .env              # 环境配置（请勿提交）
├── .env.example      # 配置示例
├── .gitignore        # Git忽略配置
├── requirements.txt  # 依赖清单
└── run.py            # 启动脚本
```

## 使用流程

1. 配置 `.env` 文件
2. 上传Excel文件
3. 系统解析生成知识图谱
4. 查看图谱可视化
5. 模拟变化传播
6. 查询财务指标

## 技术栈

- Python 3.8+
- openpyxl (Excel解析)
- Neo4j (图数据库)
- Streamlit (Web界面)
- pyvis/Plotly (可视化)

## 安全提示

- **请勿将 `.env` 文件提交到Git**
- `.gitignore` 已配置忽略 `.env`
- API密钥请使用环境变量而非硬编码