# 关键代码片段

| 示例 | 体现的问题 | 有意保留的边界 |
|---|---|---|
| [rrf.py](rrf.py) | 合并不同检索器的排名，不直接相加不同尺度的分数 | 生产检索额外有词面补偿、过滤、重排与相邻块 |
| [citation_guard.py](citation_guard.py) | 引用只能来自本次检索；回答类型有一致性约束 | 有效 ID 不保证文本支持答案，测试中包含这个反例 |
| [approval_gate.py](approval_gate.py) | 未审批不得执行，调用 ID 与参数绑定，重复写复用记录 | 只保证同一 SQLite 事务内的报告记录，不保证外部服务 exactly-once |

```bash
python -m unittest discover -s tests -v
python examples/rrf.py
python examples/citation_guard.py
python examples/approval_gate.py
```

3 个片段与 7 个测试仅依赖标准库。[裁剪说明](../CODE_PROVENANCE.json)公开源模块名称和哈希；未包含完整 Agent、客户数据或生产配置。
