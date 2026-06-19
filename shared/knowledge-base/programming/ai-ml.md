# 🔧 编程 - AI/ML 领域专篇

> 最后更新: 2026-06-19

---

## 🤖 LLM 应用开发全栈

### 架构分层

```
┌──────────────────────┐
│    应用层 (App)       │ ← Agent / Chat / RAG / 工具
├──────────────────────┤
│    编排层 (Orch)      │ ← LangChain / LlamaIndex / CrewAI
├──────────────────────┤
│    模型层 (Model)     │ ← API / 本地部署 / vLLM
├──────────────────────┤
│    数据层 (Data)      │ ← 向量库 / 知识库 / 记忆
├──────────────────────┤
│    基础设施           │ ← GPU / K8s / 边缘
└──────────────────────┘
```

### RAG 架构详解

```
用户查询
    ↓
查询处理 → 查询改写 → 查询分解 → HyDE
    ↓
检索 ← 向量检索 + 关键词(BM25) + 混合(Hybrid) + 重排序(Re-rank)
    ↓
增强 ← 上下文组装 + 压缩 + 过滤
    ↓
生成 ← LLM 推理 + 引用来源
    ↓
回答 + 引用
```

**工具选型**:
- 向量库: pgvector / Qdrant / Chroma / Milvus
- 嵌入模型: text-embedding-3-large / BGE / E5
- 重排序: Cohere Rerank / BGE Reranker
- 分块策略: Semantic Chunking / Recursive Split / Agentic Chunking

### Agent 架构

```
┌─────────── 工具调用 ───────────────┐
│                                     │
Agent ──→ 推理(ReAct/Plan&Exec) ──→ 行动
 │                                     │
 └───────── 记忆(RAM/File/DB) ────────┘
```

**Agent 框架对比**:

| 框架 | 语言 | 特点 | 适用 |
|------|------|------|------|
| LangChain | Python/JS | 生态最大 | 通用 |
| CrewAI | Python | 多Agent协作 | 团队仿真 |
| AutoGen | Python | 对话式Agent | 研究/多轮 |
| Smolagents | Python | HuggingFace出品 | 轻量 |
| Semantic Kernel | C#/Python | 微软生态 | 企业 |
| MCP Agent | Python | 官方MCP | 工具集成 |

### 模型部署方案

```bash
# vLLM 部署
docker run --gpus all -p 8000:8000 \
  vllm/vllm-openai:latest \
  --model Qwen/Qwen3-72B-Instruct \
  --tensor-parallel-size 4 \
  --max-model-len 32768

# llama.cpp 本地推理
./llama-cli \
  -m Qwen3-7B-Q4_K_M.gguf \
  -n 2048 \
  --temp 0.7 \
  --ctx-size 8192

# ollama 一键
ollama run qwen3:7b
```

**量化级别速查**:
| 级别 | 精度 | 质量 | 大小(7B) | 大小(70B) |
|------|------|------|----------|----------|
| Q2_K | 2bit | 最低 | 2.7GB | 16GB |
| Q3_K | 3bit | 差 | 3.3GB | 20GB |
| Q4_K | 4bit | 好 ✅ | 4.1GB | 25GB |
| Q5_K | 5bit | 很好 | 4.8GB | 30GB |
| Q6_K | 6bit | 优秀 | 5.6GB | 35GB |
| Q8_0 | 8bit | 接近无损 | 7.7GB | 48GB |
| FP16 | 16bit | 原始 | 14GB | 140GB |

---

## 🧠 机器学习/深度学习

### 常用框架

```
训练: PyTorch 3 / JAX / TensorFlow (衰退中)
微调: Axolotl / Unsloth / TRL
推理: vLLM / Ollama / llama.cpp / TGI
数据: HF Datasets / WebDataset / DALI
实验: MLflow / WandB / DVC
部署: BentoML / Triton / TFServing
调度: Ray / SLURM / K8s + GPU Operator
```

### CV (计算机视觉)

```
分类: ResNet / ConvNeXt / ViT / Swin
检测: YOLO v12 / DETR / Grounding DINO
分割: SAM 2 / Mask2Former / SegFormer
追踪: ByteTrack / DeepSORT / OWLv2
生成: SD 3.5 / Flux / DiT
3D: NeRF / 3DGS / GaussianAnything
视频理解: VideoMAE / InternVideo
视频生成: Sora / CogVideo / Open-Sora
```

### NLP (自然语言处理)

```
分词: tokenizers (HF)
标注: spaCy / Stanza
分类: SetFit / XGBoost / LLM
翻译: NLLB / M2M100
ASR: Whisper / SenseVoice
TTS: CosyVoice / Fish Speech / GPT-SoVITS
OCR: Surya / PaddleOCR / EasyOCR
```

---

## 📈 MLops 最佳实践

### 管线

```
数据采集 → 清洗 → 标注 → 训练 → 评估 → 部署 → 监控
                                              ↓
                                           漂移检测 → 重训触发
```

### 实验追踪

```python
# wandb 示例
import wandb
wandb.init(project="my-project", config={
    "learning_rate": 3e-4,
    "batch_size": 32,
    "epochs": 10,
    "model": "Qwen3-7B",
    "lora_r": 16
})
# ... 训练循环
wandb.log({"loss": loss, "accuracy": acc})
wandb.finish()
```

### 评估指标

```
分类: Accuracy / Precision / Recall / F1 / AUC
生成: Perplexity / BLEU / ROUGE / METEOR
对话: Reward Model / Human Eval / Elo
RAG: Hit Rate / MRR / NDCG / Faithfulness
代码: Pass@k / HumanEval / SWE-bench
安全: Prompt Attack Success Rate / Toxicity
```

---

## 🏗️ 实际技能矩阵

### 各方向技能要求

**LLM 应用工程师**:
```
✅ Prompt Engineering / RAG / Agent
✅ Python / FastAPI / 向量库
✅ 了解 Transformer / 注意力机制
✅ 函数调用 / Tool Use / MCP
✅ LLM 评测 / 安全 / 幻觉
```

**ML 工程师**:
```
✅ PyTorch / 分布式训练
✅ 模型部署 / 推理优化
✅ 数据工程 / 特征工程
✅ 实验追踪 / 模型管理
✅ 性能分析 / Profiling
```

**AI 研究员**:
```
✅ 熟悉前沿论文 (ArXiv/MLSys/CVPR/NeurIPS)
✅ 实验设计 / 消融研究
✅ 数学基础 (线性代数/概率/优化)
✅ 训练大规模模型经验
✅ 论文写作 / 复现能力
```
