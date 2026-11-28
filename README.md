# 文档 Agent 与 RAG 系统

> Document Agent & RAG showcase: LangGraph workflow, hybrid retrieval (FTS5 / vector + RRF + Rerank), cited answers, human approval, idempotent tool calls, resumable SSE. Evaluated end to end with a real local model (Qwen2.5-7B).

面向合同、订单和扫描验收单，完成**带来源的问答、跨文档数量核对，以及需要人工审批的工具操作**。项目接入已有 OCR 服务，把扫描文档转换为可检索、可引用的证据，再由 LangGraph 工作流组织规划、检索、工具执行、质量校验与结果输出。

**Python · FastAPI · LangGraph · SQLite / FTS5 · Qwen · SSE**

> 作者：杨宝山｜大模型应用开发（RAG / Agent）。本项目由我独立建设，代码主要借助 Cursor、Claude、Codex 等 AI 编程工具完成；我负责需求拆解、技术决策与测试验证。

[完整案例](CASE_STUDY.md) · [关键代码](examples/README.md) · [真实模型实测](EVALUATION.md) · [复现说明](REPRODUCE.md) · [OCR 项目](https://github.com/YSADF/ocr-document-showcase)

> 本仓库是精选能力展示，不是完整业务系统。只公开 4 个小型代码片段、模型端点适配器、测试客户端、虚构语料和原始证据；不公开完整工具循环、MCP 服务、存储层、生产配置或客户数据。

## 三分钟验证

Python 3.11+，以下命令仅依赖标准库，无需 GPU、模型或 API Key：

```bash
git clone https://github.com/YSADF/agent-rag-showcase.git
cd agent-rag-showcase
python -m unittest discover -s tests -v   # 8 项公开测试
python examples/rrf.py                    # 多路检索排名融合
python examples/approval_gate.py          # 写操作审批与幂等
python examples/citation_guard.py         # 引用白名单与证据不足
python tools/score_results.py             # 重新计算 24 题真实模型实测指标
```

## 这个项目解决什么问题

| 落地问题 | 做法 | 看哪里 |
|---|---|---|
| 答案无法溯源 | 知识块保留文档、页码、bbox；回答只能引用本次检索来源，证据不足时如实说明 | [citation_guard.py](examples/citation_guard.py)、[F606 案例](CASE_STUDY.md) |
| 工具调用缺少管控 | 技能工具白名单、写操作人工审批、调用 ID 幂等，重复请求复用已有结果 | [approval_gate.py](examples/approval_gate.py) |
| 多路检索如何融合 | 关键词与向量召回按排名做 RRF，再可选 Rerank 与邻块补全 | [rrf.py](examples/rrf.py) |
| 长任务中断丢进度 | 状态、事件、检查点持久化；SSE 断线按游标续传 | [可靠性测试记录](artifacts/gpu-20261007/reliability.xml) |
| 效果如何验证 | 真实本地模型跑 24 题，原始 SSE、评分脚本与人工辅助复核记录全部公开 | [EVALUATION.md](EVALUATION.md) |

## 部署形态

同一套代码按部署规模选择后端，同一请求只在一个后端内完成检索，不跨库融合：

| 形态 | 存储与检索 | 队列 | 本仓库证据 |
|---|---|---|---|
| 单机／开发／演示 | SQLite + FTS5 + 向量召回 | 不使用 Redis | 本仓库实测所用 |
| 多实例生产 | PostgreSQL + pg_trgm（中文宽松召回）+ pgvector | Redis + arq | 完整项目能力，**未纳入本轮公开实测** |

## 核心能力

- **LangGraph 阶段编排**：Supervisor、Planner、Document Analyst、Operator、Critic、ReportWriter；支持 SQLite／PostgreSQL 检查点。
- **混合检索与引用**：FTS5＋向量召回、RRF、可选 Rerank；知识块保留文档、页码、bbox 与块类型，回答引用本次检索来源。
- **工具调用管控**：完整项目注册 8 类文档工具，执行时再次校验技能白名单和参数；写操作等待人工审批，以稳定调用 ID 和幂等键避免重复产物。
- **持久任务**：状态、事件与工具调用持久化，通过 SSE 推送进度；完整项目支持事件游标续传、步数／时间／Token／成本预算和中断恢复。

## 一个完整案例：F606 跨文档核对

输入一份合同、一份订单和一份扫描验收单，问题为：

> 项目 Fern（F606）的合同数量、订单数量和验收数量是否一致？分别列出三者数量，指出差异并引用各份文档。

Agent 实际执行链路：

```text
LangGraph 阶段规划
  → search_knowledge
  → compare_documents（限定 3 份文档）
  → 引用与答案类型校验
  → run.completed
```

| 证据 | 数量 | 来源 |
|---|---:|---|
| 合同数量 | 60 件 | [F606-contract.pdf](samples/F606-contract.pdf) |
| 订单数量 | 54 件 | [F606-order.pdf](samples/F606-order.pdf) |
| 验收数量 | 50 件 | [F606-acceptance.pdf](samples/F606-acceptance.pdf) |

最终回答指出三者不一致，并返回 9 个可解析引用 ID。这里展示的是一次完整运行，**不把单次结果外推为生产准确率**。

[查看案例拆解](CASE_STUDY.md) · [查看完整 SSE 原始记录](artifacts/gpu-20261007/F606-audit.sse)

## 架构与关键代码

```mermaid
flowchart LR
    A[PDF / 扫描文档] --> B[OCR 与结构化分块]
    B --> C[SQLite / FTS5 / 向量]
    D[用户问题] --> E[LangGraph 工作流]
    E --> F[混合检索与重排]
    C --> F
    F --> G[带来源的证据]
    G --> E
    E --> H[引用校验与回答]
    E --> I[写操作审批]
    I --> J[幂等执行与产物]
    E --> K[持久事件 / SSE]
```

只展示 4 个精选片段：

| 片段 | 展示重点 |
|---|---|
| [langgraph_flow.py](examples/langgraph_flow.py) | StateGraph 节点、条件边与检查点接口；不包含私有模型—工具循环 |
| [approval_gate.py](examples/approval_gate.py) | 未审批不得执行、参数绑定、持久审批与重复写复用 |
| [citation_guard.py](examples/citation_guard.py) | 引用白名单、答案类型与证据不足约束 |
| [rrf.py](examples/rrf.py) | 不同检索器的倒数排名融合 |

工作流中的主要模型—工具循环位于 Operator，其他节点承担阶段控制与审计；**不宣称多个独立推理智能体协作**。Critic 使用同一个聊天模型，不视为独立评审。

## 更多运行方式

首轮（无 JSON 约束）的指标可用 `python tools/score_results.py --run-dir baseline-unconstrained` 重算。LangGraph 拓扑片段的可选编译方式见[关键代码说明](examples/README.md)。完整 Agent 服务不能由本展示仓库单独启动；真实模型评测的依赖与边界见[复现说明](REPRODUCE.md)。

## 真实模型可靠性对照

2026-10-07，单张 RTX 5090 32 GB，本地运行 Qwen2.5-7B-Instruct、Qwen3-Embedding-0.6B 和 Qwen3-Reranker-0.6B，BF16、无量化。测试实际项目的 LangGraph／SQLite 链路，不使用模拟模型回答。

18 份虚构文档组成 6 组合同／订单／验收记录，其中 6 份为扫描 PDF；入库生成 60 个知识块。24 道中文问题覆盖问答、数量核对和证据不足场景。文档规模小且模板相似，**不代表生产准确率或独立人工评测**。

| 检查 | 首轮：提示词约束 | 补齐 JSON 解码约束后 |
|---|---:|---:|
| 任务完成 | 19/24 | 24/24 |
| 格式失败 | **5** | **0** |
| 数值、回答类型及必要文档引用字段检查 | 19/24 | 24/24 |
| 可解析的引用 ID | 72/72 | 73/73 |

复测重用相同文档、索引与题目，只补齐模型端点的 JSON 对象约束，并完整重跑 24 题。复测端到端 P50 **14.72 秒**，P95 **42.22 秒**；两轮延迟受失败提前结束、冷加载与约束解码开销影响，不能直接作为性能提升对照。

[实测方法与指标定义](EVALUATION.md) · [首轮记录](artifacts/baseline-unconstrained/) · [复测记录](artifacts/gpu-20261007/)

![真实测试结果与检索对比](assets/evaluation.png)

## 能力与证据等级

| 能力 | 公开证据 | 证据边界 |
|---|---|---|
| LangGraph／SQLite、混合检索、引用问答与跨文档核对 | 真实模型逐题结果、检索响应、SSE 事件 | 18 份小型虚构文档；不是生产准确率 |
| JSON 约束解码 | 同语料、同索引的首轮／复测对照 | 验证结构可靠性，不保证内容正确 |
| RRF、引用白名单、审批与幂等 | 4 个精选片段、8 项公开测试 | 片段有意简化；不包含完整业务服务 |
| 写操作审批、重复写复用、重排降级、租户隔离、SSE 续传 | [6 项完整项目受控测试记录](artifacts/gpu-20261007/reliability.xml) | 使用受控测试替身；完整测试源码未公开 |
| MCP 外部工具、Redis／PostgreSQL、多进程并发 | 完整项目能力说明 | **未纳入本轮公开实测**；不能由本仓库单独复现 |

[证据目录与阅读方式](artifacts/README.md)

## 已知限制

字段通过与引用 ID 有效，不等于逐句事实支持正确。A101、D404 等运行仍存在来源归属问题；少量合成模板也不能证明复杂业务泛化。下一轮应优先增加逐主张来源归属验证、独立标注集和并发／恢复验证。

[查看人工辅助复核记录](artifacts/gpu-20261007/review.json) · [完整未覆盖范围](EVALUATION.md#未覆盖范围)

## 公开范围与许可

完整业务源码、模型权重、生产配置及客户数据不在本仓库中。这里提供可运行的核心片段、模型端点适配器、测试客户端和公开证据。

[代码裁剪来源](CODE_PROVENANCE.json) · [许可与第三方归属](LICENSE.md)
