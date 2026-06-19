# 💻 编程全领域知识库

> 最后更新: 2026-06-19

## 子目录

| 子域 | 文件 | 内容 |
|------|------|------|
| 前端 | `frontend.md` | HTML/CSS/JS/TS/React/Vue/SSR/移动端 |
| 后端 | `backend.md` | 语言/框架/API设计/数据库/消息队列 |
| AI/ML | `ai-ml.md` | LLM/CV/NLP/训练/推理/部署 |
| 系统 | `systems.md` | OS/网络/编译器/性能优化 |
| 移动端 | `mobile.md` | Android/iOS/跨平台 |
| 安全 | `security.md` | Web安全/逆向/渗透/加密 |
| DevOps | `devops.md` | CI/CD/容器/云原生/SRE |
| 游戏 | `gamedev.md` | 引擎/图形/物理/Gameplay |
| 数据 | `data.md` | 数据分析/工程/可视化/OLAP |
| Web3 | `web3.md` | 区块链/合约/DApp/NFT |

---

## 🗺️ 编程核心技能树

### 底层思维

```
问题 → 抽象 → 算法 → 数据结构 → 代码 → 测试 → 部署 → 监控
                         ↓
                    架构设计（高内聚/低耦合/可扩展/可维护）
```

### 编程范式

| 范式 | 核心思想 | 适合场景 | 代表语言 |
|------|---------|---------|---------|
| 面向对象 | 封装/继承/多态 | 大型系统/UI框架 | Java/C++/Python/TS |
| 函数式 | 纯函数/不可变/组合 | 数据处理/并发 | Haskell/Elixir/Scala |
| 声明式 | 描述"想要什么" | UI/配置/查询 | SQL/HTML/JSX |
| 响应式 | 数据流/变化传播 | 实时UI/事件驱动 | RxJS/Flutter |
| 面向切面 | 横切关注点分离 | 日志/鉴权/事务 | Spring AOP/AspectJ |

### 设计原则速查

- **SOLID**: 单一职责/开闭/里氏替换/接口隔离/依赖反转
- **DRY**: 不要重复自己
- **KISS**: 保持简单
- **YAGNI**: 不需要的先别做
- **Law of Demeter**: 最少知识原则
- **CQRS**: 命令查询职责分离
- **DDD**: 领域驱动设计

---

## 🎯 各领域核心知识

### 前端 (Frontend)

**三件套**:
- HTML5: 语义化标签/Canvas/SVG/Web Components
- CSS3: Flexbox/Grid/动画/响应式/预处理器(Sass/Less)
- JS/TS: ES6+/异步/模块化/类型系统/装饰器

**框架状态 (2026)**:
- React 20: Server Components/App Router/Actions/Streaming SSR
- Vue 4: Composition API/Vapor Mode/Vite 7
- Svelte 5: Runes/Snippets
- Solid: 细粒度响应式
- Qwik: 可恢复性(Resumability)

**关键方向**:
- Island Architecture / Partial Hydration
- Edge rendering (Cloudflare Workers / Deno)
- WebAssembly 前端应用
- AI 驱动 UI 生成 (Vercel v0 / Bolt.new)
- WebGPU 浏览器端 3D

### 后端 (Backend)

**语言矩阵**:

| 语言 | 框架 | 适合场景 |
|------|------|---------|
| Go | Gin/Fiber/Echo | 微服务/API网关/高并发 |
| Rust | Axum/Actix | 系统级/性能敏感 |
| Python | FastAPI/Django | AI服务/快速迭代 |
| Java | Spring Boot 3/Quarkus | 企业级/云原生 |
| TypeScript | NestJS/Hono | 全栈/边缘计算 |
| Elixir | Phoenix | 实时系统/高可用 |
| Kotlin | Ktor | Android后端/JVM |
| Zig | — | 系统编程/性能 |

**数据库选择**:
```
关系型: PostgreSQL 16+ / MySQL 9+ / SQLite (嵌入式)
文档型: MongoDB 8+
键值: Redis 8+ / Valkey / KeyDB
时序: InfluxDB / TimescaleDB
搜索引擎: Meilisearch / Elasticsearch
图数据库: Neo4j / Dgraph
向量: pgvector / Qdrant / Chroma
NewSQL: CockroachDB / TiDB
```

### AI/ML (大模型时代)

**LLM 关键概念 (2026)**:
- Transformer/MoE/Sparse Attention
- RAG (检索增强生成) / GraphRAG
- Agent (Function Calling / Tool Use / MCP)
- SFT + RLHF / DPO / GRPO
- 量化: GPTQ/AWQ/GGUF
- KV Cache / Speculative Decoding
- LoRA / QLoRA / DoRA 微调
- Token2Token / Vision-Language / Multi-modal

**推理加速**:
- vLLM / TensorRT-LLM / llama.cpp
- ONNX Runtime / OpenVINO
- Groq / Cerebras 专用推理芯片

**AI 编程工具**:
- Claude Code / Cursor / Windsurf
- Copilot / Continue.dev
- Aider / Open Interpreter

**热门模型 (2026年)**:
```
闭源:
  Claude 4 (Anthropic) — 编程推理最强
  GPT-5 (OpenAI) — 全能
  Gemini 2.5 Pro (Google) — 超长上下文
  Grok 4 (xAI) — 实时数据
  DeepSeek V4 (DeepSeek) — 开源级性价比

开源:
  Llama 4 (Meta)
  Qwen 3 (阿里)
  Mistral Large 3
  DeepSeek V4
  Yi-Lightning (零一万物)
```

### 移动端 (Mobile)

**原生开发**:
- Android: Kotlin + Jetpack Compose / AGI (2025+ AI融入Android Studio)
- iOS: Swift + SwiftUI / Swift 6

**跨平台**:
- Flutter 4: Dart 4 / Impeller / Wasm
- React Native: New Architecture / Fabric Renderer
- Kotlin Multiplatform / Compose Multiplatform

**前沿**: 跨端AI推理(on-device MLX/CoreML/TFLite NNAPI)

### DevOps / 云原生

**容器/K8s**:
- Docker / containerd / Podman
- Kubernetes 1.32+ / K3s / MicroK8s
- Helm / Kustomize / ArgoCD
- Istio / Cilium / eBPF

**CI/CD**:
- GitHub Actions / GitLab CI
- Tekton / Dagger
- 现代趋势: Dagger/Temporal/Infra as Code

**可观测性**:
- OpenTelemetry (行业标准)
- Grafana + Prometheus + Loki / Tempo / Mimir
- Datadog / NewRelic / Sentry

### 安全 (Security)

**Web 安全 TOP 10 (2026)**:
1. A1: 大模型注入 (LLM Prompt Injection) ⬆️
2. A2: 供应链攻击 (Supply Chain ⬆️)
3. API 安全 / JWT 攻击
4. SSRF / CSRF / XSS / SQLi (经典)
5. 认证绕过 / OAuth 滥用
6. 权限提升 / IDOR
7. 不安全反序列化
8. SSRF to Cloud Metadata
9. 第三方依赖漏洞
10. AI 生成代码安全风险 ⬆️

**工具链**:
- SAST: Semgrep / CodeQL / SonarQube
- DAST: Burp Suite / ZAP
- SCA: Dependabot / Renovate / Trivy
- 云安全: Checkov / Terrascan

---

## 🔄 技术栈选型建议

### 按项目类型

| 项目 | 推荐栈 |
|------|--------|
| Web App (快) | Next.js + Vercel + Postgres |
| Web App (企业) | Spring Boot + React + K8s |
| API 服务 | Go + Redis + Postgres + Kafka |
| AI 应用 | Python + FastAPI + vLLM + Qdrant |
| 实时系统 | Elixir Phoenix + LiveView |
| 移动端 | Flutter + Supabase |
| 嵌入式 | Rust + Embedded HAL |
| 游戏 | Unity (C#) / Unreal (C++) / Godot |

### 按性能需求

```
极高 (1M QPS+):  Rust / Go + 定制网络栈
高 (100K QPS):  Go / Java / C++ + 水平扩展
中 (10K QPS):   Python/FastAPI + 缓存 + 异步
低 (<1K QPS):   任意语言 + 简单架构
```

---

## 📡 热点追踪

**2026年值得关注**:
- AI Agent (MCP / A2A 协议 / Multi-agent)
- AI 编程助手民主化（免费/开源）
- Edge AI / On-device LLM
- WebGPU + Wasm 打破 JS 垄断
- eBPF 从网络到安全/可观测性全面普及
- Rust 深入内核/驱动/Android
- Web3 → AI Crypto（DePin / 去中心化推理）
- 量子计算实用化苗头
- 碳中和计算 / Green Software
