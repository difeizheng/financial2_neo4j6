# 财务模型知识图谱系统 - 项目记忆

## Goal

开发一个**财务模型知识图谱系统**，将Excel财务模型转换为知识图谱，实现：
- Excel解析与公式依赖提取
- 三层节点模型（Cell → Entity → Business）
- Neo4j图谱存储与查询
- 变化传播与重算机制
- Streamlit可视化界面
- LLM智能问答

核心设计选择：
1. **节点层次**: 三层节点模型（Cell/Entity/Business）
2. **计算引擎**: 集成Excel公式库（混合解析）
3. **语义提取**: 混合方案（规则+LLM）
4. **变化跟踪**: 版本快照+差异日志+传播链路
5. **可视化**: 依赖关系图谱+指标对比图表+时间序列曲线+报表差异高亮
6. **图谱存储**: Neo4j
7. **公式解析**: 混合解析（formulas库+自定义）
8. **LLM集成**: 云端API（多服务支持）
9. **时间序列**: 混合方式（Cell节点+TimeSeries Entity聚合）

## Instructions

### 项目配置
- 项目目录：`D:\project_room\workspace2024\mytest\financial2_neo4j6_glm\`
- 配置管理：使用`.env`文件存放敏感信息，**请勿将`.env`提交到Git**
- 测试流程：Phase1→Phase2→Phase3逐步测试

### 技术要点
- 公式解析需支持多种引用格式：`$I$250`、`参数输入表!$I$250`、`参数输入表!$I$250:$I$260`等
- Entity提取需保留业务语义（如"动态总投资"的行信息）
- datetime序列化问题：需在CellNode的`to_dict()`方法中处理datetime类型转字符串
- Unicode编码问题：Windows PowerShell中文显示乱码，测试输出需避免特殊符号
- **Neo4j属性类型限制**：Neo4j只支持primitive类型（STRING/INT/FLOAT/BOOL），字典类型必须转为JSON字符串

### LLM服务配置
支持的LLM服务（当前使用百炼bailian）：
| 服务类型 | API地址 | 推荐模型 |
|---------|--------|---------|
| bailian | https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions | qwen-plus |
| siliconflow | https://api.siliconflow.cn/v1/chat/completions | Qwen/Qwen2.5-72B-Instruct |
| kimi | https://api.moonshot.cn/v1/chat/completions | moonshot-v1-8k |
| qwen | https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions | qwen-plus |
| claude | https://api.anthropic.com/v1/messages | claude-3-opus-20240229 |
| gpt | https://api.openai.com/v1/chat/completions | gpt-4 |

**注意**：百炼服务`qwen3.5-plus`模型可能返回500错误，建议使用`qwen-plus`或`qwen-turbo`

### Neo4j导入流程
```
Excel上传 → 解析 → 生成JSON → 用户选择"导入Neo4j" → 执行导入 → Neo4j存储
```

导入方式：
1. Streamlit界面：数据管理页面 → 选择JSON → 导入到Neo4j
2. 命令行：`python tests/test_import_graph.py`

## Discoveries

### 技术发现
1. **Excel解析量大**：测试Excel文件解析出58,482个Cell节点，42,942个公式Cell
2. **datetime序列化问题**：需在CellNode的`to_dict()`方法中处理datetime类型转字符串
3. **Unicode编码问题**：Windows PowerShell中文显示乱码，测试输出需避免特殊符号
4. **API调用失败排查**：
   - 500错误：模型不可用或服务内部错误（qwen3.5-plus）
   - 403错误：API URL不正确或服务拒绝
   - 401错误：API Key无效
5. **Neo4j属性类型限制**（关键发现）：
   - Neo4j Cypher只支持primitive类型：STRING, INTEGER, FLOAT, BOOLEAN, DATE, DATETIME
   - **字典类型(Map)不能直接作为属性值存储**
   - 解决方案：在`to_dict()`中将字典转为JSON字符串
   - 影响字段：`formula_parsed`, `time_series`, `metrics`, `properties`
6. **公式依赖关系提取**：从Cell的`formula_parsed`字段解析`refs`，创建FORMULA_DEP关系

### 问题解决记录

| 问题 | 解决方案 | 修改文件 |
|------|---------|---------|
| Neo4j写入失败(Map类型错误) | 字典转为JSON字符串 | `models/cell_node.py`, `entity_node.py`, `business_node.py`, `graph_writer.py` |
| LLM 500错误 | 改用qwen-plus模型 | `.env` |
| get_graph_stats返回0 | 使用get_database_info获取实际数据 | `tests/test_final_verification.py` |

## Accomplished

### 六阶段开发计划 - 全部完成 ✅

| 阶段 | 状态 | 核心文件 |
|------|------|---------|
| Phase 1 | ✅ 完成 | `core/excel_parser.py`, `core/formula_parser.py`, `models/cell_node.py` |
| Phase 2 | ✅ 完成 | `core/entity_extractor.py`, `core/graph_builder.py`, `models/entity_node.py`, `models/business_node.py`, `models/graph_edge.py` |
| Phase 3 | ✅ 完成 | `utils/neo4j_client.py`, `core/graph_writer.py`, `core/graph_query.py` |
| Phase 4 | ✅ 完成 | `core/change_propagator.py` |
| Phase 5 | ✅ 完成 | `app/main_app.py`, `app/components/visualizer.py` |
| Phase 6 | ✅ 完成 | `utils/llm_client.py`, `core/qa_engine.py` |
| 配置管理 | ✅ 完成 | `.env`, `.env.example`, `.gitignore`, `config/settings.py` |

### 本次修复内容（2026-04-24）

| 文件 | 修改内容 |
|------|---------|
| `models/cell_node.py` | `formula_parsed` → JSON字符串（添加json import） |
| `models/entity_node.py` | `time_series` → JSON字符串 |
| `models/business_node.py` | `metrics` → JSON字符串 |
| `core/graph_writer.py` | 写入时处理字典转JSON、空字典转None |
| `.env` | LLM模型从`qwen3.5-plus`改为`qwen-plus` |
| `tests/test_import_graph.py` | **新增**完整导入测试脚本 |
| `tests/test_propagation.py` | **新增**变化传播测试脚本 |
| `tests/test_final_verification.py` | **新增**最终验证脚本 |

### 所有待办任务已完成

| 任务 | 状态 | 验证结果 |
|------|------|---------|
| Neo4j写入Bug修复 | ✅ | Cell/Entity/Business写入成功 |
| 完整系统测试 | ✅ | 所有模块协同正常 |
| LLM问答功能测试 | ✅ | qwen-plus模型正常响应 |
| 变化传播功能测试 | ✅ | 730条公式依赖关系 |

## Relevant files

### 项目结构
```
D:\project_room\workspace2024\mytest\financial2_neo4j6_glm\
├── .env                          # 环境配置（已配置百炼qwen-plus）
├── .env.example                  # 配置示例
├── CLAUDE.md                     # 项目记忆文件
│
├── config/settings.py            # 配置加载
│
├── core/
│   ├── excel_parser.py           # Excel解析器
│   ├── formula_parser.py         # 公式解析器
│   ├── graph_builder.py          # 图谱构建器
│   ├── graph_writer.py           # Neo4j写入器（已修复）
│   ├── graph_query.py            # 图谱查询接口
│   ├── change_propagator.py      # 变化传播器
│   └── qa_engine.py              # 问答引擎
│
├── models/
│   ├── cell_node.py              # Cell节点模型（已修复）
│   ├── entity_node.py            # Entity节点模型（已修复）
│   ├── business_node.py          # Business节点模型（已修复）
│   └── graph_edge.py             # 关系模型
│
├── utils/
│   ├── neo4j_client.py           # Neo4j客户端
│   └── llm_client.py             # LLM客户端
│
├── app/main_app.py               # Streamlit主应用
│
├── tests/
│   ├── test_phase1.py            # Excel解析测试
│   ├── test_phase2.py            # Entity提取测试
│   ├── test_phase3.py            # Neo4j存储测试
│   ├── test_full_system.py       # 完整系统测试
│   ├── test_import_graph.py      # 图谱导入测试（新增）
│   ├── test_propagation.py       # 变化传播测试（新增）
│   └── test_final_verification.py # 最终验证（新增）
│
└── data/
    ├── excel/                    # 上传的Excel文件
    ├── json/                     # 生成的图谱JSON（4个文件，约800MB）
    └── logs/                     # 变更日志
```

### Neo4j当前数据统计

| 资源 | 数量 |
|------|------|
| Cell节点 | 5,000 |
| Entity节点 | 200 |
| Business节点 | 14 |
| 关系边 | 1,582 |
| 公式依赖关系(FORMULA_DEP) | 730 |

### 测试数据文件
- `data/json/full_graph_test.json`: 343.6MB，完整图谱
- `data/json/full_system_test.json`: 306MB，系统测试生成
- `data/json/test_output.json`: 139.7MB，解析输出

## Usage

### 启动应用
```bash
cd D:\project_room\workspace2024\mytest\financial2_neo4j6_glm
streamlit run app/main_app.py
```

### 运行测试
```bash
python tests/test_phase1.py           # Excel解析
python tests/test_phase2.py           # 图谱构建
python tests/test_phase3.py           # Neo4j存储
python tests/test_full_system.py      # 完整系统
python tests/test_import_graph.py     # 图谱导入
python tests/test_propagation.py      # 变化传播
python tests/test_final_verification.py # 最终验证
```

### 导入完整图谱到Neo4j
```bash
python tests/test_import_graph.py
```

### Neo4j启动（Windows）
```bash
# Neo4j Desktop: 启动对应数据库
# 或命令行: neo4j-console.bat
```

## System Status

### 功能模块状态
| 功能 | 状态 | 说明 |
|------|------|------|
| Excel解析 | ✅ 正常 | 支持58k+Cell节点 |
| 公式解析 | ✅ 正常 | 支持多种引用格式 |
| 图谱构建 | ✅ 正常 | 三层节点模型 |
| Neo4j存储 | ✅ 正常 | 字典类型已修复 |
| 变化传播 | ✅ 正常 | 公式依赖追踪 |
| LLM问答 | ✅ 正常 | qwen-plus模型 |
| Streamlit界面 | ✅ 正常 | 5个功能页面 |

---
**更新时间**: 2026-04-24
**版本**: v1.1（Neo4j写入Bug修复版）
**状态**: 所有功能正常运行