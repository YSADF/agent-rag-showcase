# 许可与归属

原创说明文档采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，署名 YSADF 与本仓库；18 份虚构文档、生成参数与题目按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。所有名称与数量都是测试数据。

`examples/`、独立测试、语料生成与实测评分客户端采用 [MIT](CODE_LICENSE.txt)。授权只涵盖公开文件，不扩展至未公开的业务源码。

模型端点中的 Qwen 嵌入池化与重排提示格式参考官方示例，相关适配文件 `tools/model_server.py`、`tools/model_server_baseline.py` 按 Apache-2.0 提供，保留 Qwen 来源归属。权重未分发，使用者须遵循各模型自身许可。

- [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
- [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)
- [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)
- [Apache-2.0 许可证](APACHE-2.0.txt)
- [LM Format Enforcer](https://github.com/noamgat/lm-format-enforcer)：JSON token 约束，MIT，作为依赖安装，不分发其源码。

文档结构参考开源项目将功能、示例、安装、评测与限制分开组织的方式：[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)、[Docling](https://github.com/docling-project/docling)、[MarkItDown](https://github.com/microsoft/markitdown)、[LangGraph](https://github.com/langchain-ai/langgraph)。模型和框架能力不声明为本项目原创。
