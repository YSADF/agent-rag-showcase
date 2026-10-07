# 文档 Agent 与 RAG 系统

围绕合同、订单和验收文档，完成带来源的问答、跨文档数量核对以及需要审批的工具操作。我负责文档接入、混合检索、Agent 工具编排、持久状态与验证机制，并把这些能力接入已有 OCR 服务。

**Python · FastAPI · LangGraph · SQLite / FTS5 · Qwen · SSE**

[实测方法与原始记录](EVALUATION.md) · [关键代码](examples/README.md) · [公开语料](corpus-manifest.json) · [OCR 项目](https://github.com/YSADF/ocr-document-showcase)

## 公开实测：2026-10-07

单张 RTX 5090 32 GB，本地运行 Qwen2.5-7B-Instruct、Qwen3-Embedding-0.6B 和 Qwen3-Reranker-0.6B，BF16、无量化。测试实际项目的 LangGraph / SQLite 链路，不使用模拟模型回答。

18 份虚构文档组成 6 组合同／订单／验收记录，其中 6 份为扫描 PDF；入库生成 60 个知识块。24 道中文问题覆盖 12 道问答、6 道数量核对、6 道证据不足问题。文档与答案由固定参数生成，规模小且模板相似，**不代表生产准确率或独立人工评测**。

| 检查 | 首轮：提示词约束 | 补齐 JSON 解码约束后 |
|---|---:|---:|
| 任务完成 | 19/24 | 24/24 |
| 格式失败 | 5 | 0 |
| 数值、回答类型及必要文档引用字段检查 | 19/24 | 24/24 |
| 可解析的引用 ID | 72/72 | 73/73 |

复测重用相同文档、索引与题目，完整重跑 24 题，保留[首轮全部记录](artifacts/baseline-unconstrained/)和[复测全部记录](artifacts/gpu-20261007/)。补齐的适配器会执行 `response_format=json_object`，由 LM Format Enforcer 限制输出 token；业务层继续校验字段与引用白名单。

复测端到端 P50 **14.72 秒**，P95 **42.22 秒**。首轮有失败提前结束、冷加载及探测干扰，两轮延迟不能直接作为性能提升对照。本次格式可靠性提高，耗时也增加。

**仍存在来源归属问题。** 例如 A101、D404 的核对回答把合同数量描述为来自订单文件，虽然数值正确且必要合同文档也在引用列表中。因此 24/24 字段通过与 73/73 ID 有效，都不能等同于逐句事实支持正确。[具体观察](artifacts/gpu-20261007/review.json)

![真实测试结果与检索对比](assets/evaluation.png)

## 检索策略对比

同一索引，固定 `top_k=10`、单查询、不扩展相邻块；以下统计 18 道有明确相关文档的问题，证据不足题不计算召回率。

| 策略 | 文档 Recall@5 块 | MRR@10 块 | 检索 P50 |
|---|---:|---:|---:|
| keyword | 1.000 | 0.611 | 14.1 ms |
| vector | 0.981 | 0.806 | 51.8 ms |
| hybrid | 1.000 | 0.722 | 64.7 ms |
| hybrid+rerank | 1.000 | 1.000 | 218.4 ms |

重排改善了这个固定集合的首个相关结果排名；不能从单一语料推断所有场景都受益。这里的 hybrid 包含生产实现的 RRF 与轻量词面补偿，公开 RRF 示例只展示融合核心。

## 重难点与实现

| 问题 | 我的处理方式 | 公开证据 |
|---|---|---|
| OCR 文本进入知识库后丢失位置与来源 | 知识块保留文档、页码、bbox、块类型；引用关联检索出的来源 ID | [逐次检索响应](artifacts/gpu-20261007/benchmark.json) |
| 专有编号适合关键词，语义问法需要向量 | FTS5 + 1024 维向量召回，RRF 融合后可选重排；失败保留降级原因 | [融合片段](examples/rrf.py) |
| 模型可能输出未知引用或不合规结构 | JSON 解码约束、字段校验与来源白名单；语义支持另行核查 | [引用守卫](examples/citation_guard.py) · [真实模型适配器](tools/model_server.py) |
| 重试可能重复生成产物 | 持久审批状态、调用 ID 去重，未批准写操作停在待审批状态 | [审批与去重片段](examples/approval_gate.py) |
| 长任务中断后难以观察与恢复 | 持久事件序号、SSE 游标续传，限定步数、时间与 token 预算 | [SSE 事件样本](artifacts/gpu-20261007/F606-audit.sse) |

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

工作流使用 Supervisor、Planner、Analyst、Operator、Critic、ReportWriter 等节点，但主要模型工具循环位于 Operator，其他节点承担阶段控制与审计；本轮不宣称多个独立推理智能体协作。Critic 使用同一个聊天模型，不视为独立评审。

## 独立运行

Python 3.11+，无需完整业务源码、GPU 或 API Key：

```bash
python -m unittest discover -s tests -v
python examples/rrf.py
python examples/citation_guard.py
python examples/approval_gate.py
python tools/score_results.py
python tools/score_results.py --run-dir baseline-unconstrained
```

7 项公开示例测试通过；完整项目另有 6 项针对审批、重复写、重排降级、租户隔离、引用约束和 SSE 的回归测试通过。后者使用受控测试替身，与上述真实模型评测分开统计。

[复测与模型适配器说明](REPRODUCE.md) · [代码裁剪来源](CODE_PROVENANCE.json) · [许可与第三方归属](LICENSE.md)

完整业务源码、模型权重、生产配置及客户数据不在本仓库中。这里提供可运行的核心片段、模型端点适配器、测试客户端和完整公开证据。
