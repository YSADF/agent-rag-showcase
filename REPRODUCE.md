# 复现范围

## 可直接独立运行

Python 3.11+：

```bash
python -m unittest discover -s tests -v
python tools/score_results.py
python tools/score_results.py --run-dir baseline-unconstrained
```

重新生成语料（会覆盖样本，跨库版本时字节哈希可能变化）：

```bash
python -m pip install -r requirements-demo.txt
python tools/prepare_corpus.py
```

文档与真值由同一组参数生成，推理前冻结，不使用生产文件。请保留当前归档用于核对已发布实测，不把重新生成的数据混入同一轮结果。

## 真实模型端点

先安装适合目标 GPU 的 CUDA PyTorch，再安装 `requirements-models.txt`。将三个 Qwen 模型下载到 `SHOWCASE_MODEL_DIR`，子目录名分别为 `Qwen2.5-7B-Instruct`、`Qwen3-Embedding-0.6B`、`Qwen3-Reranker-0.6B`，校验 [model-manifest.json](artifacts/model-manifest.json)。权重未随仓库分发。

```bash
export SHOWCASE_MODEL_DIR=/path/to/models
python tools/model_server.py
```

仅监听回环地址 `127.0.0.1:8011`，提供 `/v1/chat/completions`、`/v1/embeddings`、`/v1/rerank`。这只是模型接口适配器，不是完整 Agent 服务。单卡串行、BF16、SDPA；聊天输入上限 12288 token、输出上限 1536 token；Embedding / Reranker 输入上限 4096 token。JSON 请求使用 LM Format Enforcer，最大输出长度仍可能导致截断。

开始正式计时前运行：

```bash
python tools/warmup_models.py
```

首轮适配器保留在 [model_server_baseline.py](tools/model_server_baseline.py)，用于理解格式约束修复。其 `json_object` 请求只在提示词中约束，不能作为完整 JSON 模式实现。

## 需要完整业务服务的测试

配置已部署的项目服务：Agent runtime 使用 LangGraph，SQLite 与独立知识目录；三个模型端点指向 `http://127.0.0.1:8011/v1`，模型名与上述目录对应。关闭未配置的外部模型回退。本轮无 Redis / Postgres / MCP。

```bash
python tools/benchmark_service.py --base-url http://127.0.0.1:8091
```

可选 `PPOCR_API_KEY` 通过环境变量传递，不写入仓库。程序上传文档、等待入库、运行四种检索和 24 道题，保留失败。写操作若被模型请求，本评测会拒绝，因为题目只要求问答。跨文档核对题显式指定相关的三份文档，普通问答搜索全部 18 份；因此不能把核对结果当作全库自主发现文档的能力。

做控制对照时，可用 `--reuse-index /path/to/previous/benchmark.json` 复用同一服务中已核验的文档 ID。先归档原输出目录；默认结果会写入 `artifacts/gpu-20261007/`。完整业务服务未公开，展示仓库能独立重跑评分、片段和模型端点，不能单独启动整个 Agent 应用。
