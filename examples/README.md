# 关键代码片段

本目录只保留 4 个精选片段，用于说明关键设计，不提供完整 Agent 服务。

| 示例 | 体现的问题 | 有意保留的边界 |
|---|---|---|
| [langgraph_flow.py](langgraph_flow.py) | StateGraph 节点、条件边和检查点接口 | 只编译公开拓扑；私有持久运行时和模型—工具循环未公开 |
| [approval_gate.py](approval_gate.py) | 未审批不得执行，调用 ID 与参数绑定，重复写复用记录 | 只保证同一 SQLite 事务内的报告记录，不保证外部服务 exactly-once |
| [citation_guard.py](citation_guard.py) | 引用只能来自本次检索；回答类型有一致性约束 | 有效 ID 不保证文本支持答案，测试中包含这个反例 |
| [rrf.py](rrf.py) | 合并不同检索器的排名，不直接相加不同尺度的分数 | 生产检索额外有词面补偿、过滤、重排与相邻块 |

## 无额外依赖运行

从仓库根目录执行。8 项公开测试和以下 3 个独立示例仅依赖标准库：

```bash
python -m unittest discover -s tests -v
python examples/rrf.py
python examples/citation_guard.py
python examples/approval_gate.py
```

## 可选：编译 LangGraph 拓扑

```bash
python -m pip install -r requirements-langgraph.txt
python examples/langgraph_flow.py
```

该命令只编译图并输出节点，不执行虚构的模型回答，也不代表完整业务服务已经启动。

[裁剪说明](../CODE_PROVENANCE.json)公开源模块名称、源提交和哈希；未包含完整 Agent、客户数据或生产配置。
