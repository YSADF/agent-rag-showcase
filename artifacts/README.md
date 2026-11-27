# 公开证据目录

[返回首页](../README.md) · [实测口径](../EVALUATION.md)

## 推荐入口

| 证据 | 内容 | 阅读建议 |
|---|---|---|
| [F606 完整案例](../CASE_STUDY.md) | 将原始事件整理为问题、工具调用、结果和来源 | 先读案例，再按需打开原始 SSE |
| [复测 scores.json](gpu-20261007/scores.json) | 任务、字段、引用、延迟和四种检索策略评分 | 查看指标及逐题统计 |
| [复测 benchmark.json](gpu-20261007/benchmark.json) | 文档入库、逐次检索响应和运行记录 | 用于核对文档 ID、来源与检索配置 |
| [F606-audit.sse](gpu-20261007/F606-audit.sse) | 一次完整真实模型运行的有序事件 | 查看 LangGraph 阶段、工具调用和引用 |
| [review.json](gpu-20261007/review.json) | AI 辅助复核发现的来源归属问题 | 理解字段通过不等于语义完全正确 |
| [environment.json](gpu-20261007/environment.json) | 硬件、依赖、配置和源模块哈希 | 核对运行环境，不视为通用安装锁文件 |
| [model-manifest.json](model-manifest.json) | 三个本地模型的文件清单与 SHA-256 | 核对模型版本与权重 |

## 两轮对照

- [baseline-unconstrained/](baseline-unconstrained/)：仅在提示词中要求 JSON，保留 5 次结构失败。
- [gpu-20261007/](gpu-20261007/)：补齐模型端点 JSON 对象约束后，使用同一语料和索引完整重跑 24 题。

两轮均保留原始记录，不删除失败。可运行以下命令重新评分：

```bash
python tools/score_results.py
python tools/score_results.py --run-dir baseline-unconstrained
```

## 受控可靠性测试

[reliability.xml](gpu-20261007/reliability.xml)记录 6 项完整项目测试：引用约束、写操作审批、重复写复用、重排降级、租户隔离、SSE 续传与产物路径边界。

这些测试使用**受控测试替身**，不是额外 6 次真实模型问答；完整测试源码未公开，不能仅凭展示仓库原样重跑。

本轮 24 道真实模型题只要求问答，没有产生经人工批准的写操作。因此：

- 审批与幂等由公开 SQLite 示例和完整项目受控测试共同验证；
- SSE 文件是普通完整运行的原始事件，不是中断恢复过程录像；
- SSE 续传能力以受控测试记录为证据，不与真实模型准确率混算。

## 原始证据的边界

公开语料规模小、模板相似，且跨文档核对题显式指定相关文档。引用 ID 有效只说明 ID 能映射到本次运行来源，不保证文本支持每个主张。完整限制见[EVALUATION.md](../EVALUATION.md)。
