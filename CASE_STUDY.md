# 完整案例：F606 跨文档数量核对

[返回首页](README.md) · [完整 SSE 原始记录](artifacts/gpu-20261007/F606-audit.sse)

## 输入与问题

本案例使用同一项目组的三份虚构文档：

| 文档 | 类型 | 作用 |
|---|---|---|
| [F606-contract.pdf](samples/F606-contract.pdf) | 原生 PDF | 合同数量与采购约定 |
| [F606-order.pdf](samples/F606-order.pdf) | 原生 PDF | 订单数量与合同引用 |
| [F606-acceptance.pdf](samples/F606-acceptance.pdf) | 扫描 PDF | 验收数量与订单引用 |

用户问题：

> 项目 Fern（F606）的合同数量、订单数量和验收数量是否一致。分别列出三者数量，指出差异并引用各份文档。

跨文档核对技能显式限定上述三份文档，因此本案例**不用于证明全库自主发现相关文档的能力**。

## Agent 执行过程

原始事件保留了完整运行过程：

| 事件 ID | 阶段 | 观察点 |
|---:|---|---|
| 809 | `workflow.selected` | 选择 `cross_document_audit` 1.0.0，记录工具白名单和预算 |
| 810—813 | LangGraph 阶段 | Supervisor、Planner、Document Analyst、Document Operator |
| 815—819 | `search_knowledge` | 检索 8 个来源块，无审批要求 |
| 820—824 | `compare_documents` | 在限定的三份文档内检索可比证据 |
| 825 | `critic.completed` | 通过答案类型和引用约束检查 |
| 826 | `citation` | 返回 9 个带来源的引用 ID |
| 827 | `run.completed` | 保存最终回答 |
| 828—829 | Critic／ReportWriter | 完成最外层阶段审计 |

主要模型—工具循环位于 Operator；LangGraph 的其他节点负责阶段控制与审计，不代表多个独立推理智能体。

## 结果与来源

| 字段 | 数值 | 主要引用 |
|---|---:|---|
| Contract quantity | 60 件 | `src_e6612756e6a89eb2`，F606-contract.pdf，第 1 页 |
| Order quantity | 54 件 | `src_f84fc6f20feac455`，F606-order.pdf，第 1 页 |
| Accepted quantity | 50 件 | `src_2377ee78353b356b`，F606-acceptance.pdf，第 1 页 |

最终回答指出：合同比订单多 6 件，订单比验收多 4 件，三者数量不一致。

引用记录同时保存 `document_id`、文件名、页码、`bbox`、块类型和文本摘录。扫描验收单的主证据块类型为 `figure`，说明该结果经过了实际 OCR／文档分析链路，而不是直接把参考答案发送给模型。

## 这个案例能证明什么

- 一次真实本地 Qwen 模型运行完成了检索、跨文档工具调用、引用校验与回答；
- 工具调用、来源和最终状态可以从同一 `trace_id` 追踪；
- 引用能映射回本次运行保存的来源，而不是任意生成的文档名称。

它**不能证明**每句话都具有正确的事实支持，也不能外推到大型语料、复杂开放域问题或生产并发场景。其他运行的来源归属问题见[复核记录](artifacts/gpu-20261007/review.json)，完整评测口径见[EVALUATION.md](EVALUATION.md)。
