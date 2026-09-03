---
name: free-api-directory
description: "免费开源 API 数据源目录。本地缓存 4 个数据源（public-apis、public-api-lists、graphql-apis、freellmapi），供用户查询免费 API、LLM API 及 GraphQL API。触发: 免费API/找API/API列表/API推荐/LLM免费/api search"
---

# Free API Directory — 免费开源 API 数据源

本地缓存 4 个开源 API 数据目录，供用户查询免费 API。

## 数据源概览

| 数据源 | GitHub | 本地路径 | 数据量 | 类型 | 安全 |
|---|---|---|---|---|---|
| **public-apis** | public-apis/public-apis | `/var/minis/shared/api-directory/public-apis/README.md` | ~1627 条目 | 通用 REST API 列表 | ✅ |
| **public-api-lists** | public-api-lists/public-api-lists | `/var/minis/shared/api-directory/public-api-lists/README.md` | 1185 行 | 通用 REST API 列表 | ✅ |
| **graphql-apis** | APIs-guru/graphql-apis | `/var/minis/shared/api-directory/graphql-apis/README.md` | 89 行 | GraphQL API 列表 | ✅ |
| **freellmapi** | tashfeenahmed/freellmapi | `/var/minis/workspace/audit/freellmapi` | 358 endpoint | LLM API 路由聚合 | ⚠️ 只读 |

## 安全审计结论

- 前 3 个是**纯 Markdown 数据文件**，零代码执行风险，可直接查阅
- freellmapi 有 SSRF 防护、Ed25519 签名验证、API key AES-GCM 加密。本目录**仅引用其模型列表，不运行其代码**
- 启动同步时默认只发版本查询请求（零敏感数据），Premium 才需要传 license key

## 使用方法

### 1. 查询步骤

用户询问免费 API 时：

1. **用 Python 脚本搜索本地 README 文件**，按关键词匹配
2. **优先从 public-apis 找**（条目最多、维护最久）
3. **GraphQL 请求从 graphql-apis 找**
4. **LLM / AI API 从 freellmapi 数据引用**

### 2. 搜索命令

```bash
# 按关键词搜索 public-apis（大小写不敏感）
grep -i '关键词' /var/minis/shared/api-directory/public-apis/README.md

# 按类别搜索（类别是 ## 标题）
grep -i '^##' /var/minis/shared/api-directory/public-apis/README.md

# 搜索 public-api-lists
grep -i '关键词' /var/minis/shared/api-directory/public-api-lists/README.md

# 搜索 graphql-apis
grep -i '关键词' /var/minis/shared/api-directory/graphql-apis/README.md
```

### 3. 解读 API 条目格式

public-apis 条目格式：
```
| [API名称](链接) | 描述 | Auth | HTTPS | CORS | Postman按钮 |
```

| 字段 | 含义 |
|---|---|
| **Auth** | No = 无需认证；apiKey = 需免费 key；OAuth = 需授权 |
| **HTTPS** | 是否支持 HTTPS（浏览器要求） |
| **CORS** | Yes = 浏览器可直接调；No = 只能服务端调 |

### 4. LLM 免费 API 推荐（来自 freellmapi 目录）

| Provider | 月免费额度 | 最大 Context | 特点 |
|---|---|---|---|
| Google (Gemini) | ~1M tokens/月 | **1M tokens** (gemini-2.5-pro) | 免费层最慷慨，20 RPM |
| Groq | 按模型 | 128K | 速度极快，开源模型 |
| OpenRouter | 多 provider 聚合 | **1M** (Qwen3 Coder / NeMo 3) | 一个 key 用多个免费模型 |
| Mistral | 按模型 | 262K | 欧洲合规 |
| Cloudflare | 免费推理 | 24K | Workers AI |
| Cohere | 有免费层 | - | 嵌入模型强 |
| NVIDIA NIM | 180s timeout | 1M | 大 context |
| Z.ai (智谱) | 有免费层 | - | 国内可用 |
| HuggingFace | Inference API | - | 开源模型 |
| SambaNova | 有免费层 | 32K | DeepSeek-V3.2 |
| Cerebras | 有免费层 | 32K | 极速推理 |

## 获取最新数据

本地缓存可能过期，需要更新时：

```bash
# public-apis
curl -sL --dns-servers 8.8.8.8 "https://api.github.com/repos/public-apis/public-apis/readme" \
  | python3 -c "import sys,json,base64; d=json.load(sys.stdin); print(base64.b64decode(d['content']).decode())" \
  > /var/minis/shared/api-directory/public-apis/README.md

# public-api-lists
curl -sL --dns-servers 8.8.8.8 "https://api.github.com/repos/public-api-lists/public-api-lists/readme" \
  | python3 -c "import sys,json,base64; d=json.load(sys.stdin); print(base64.b64decode(d['content']).decode())" \
  > /var/minis/shared/api-directory/public-api-lists/README.md

# graphql-apis
curl -sL --dns-servers 8.8.8.8 "https://api.github.com/repos/APIs-guru/graphql-apis/readme" \
  | python3 -c "import sys,json,base64; d=json.load(sys.stdin); print(base64.b64decode(d['content']).decode())" \
  > /var/minis/shared/api-directory/graphql-apis/README.md
```

## 注意事项

- 列表中的 API 可能随时停止免费服务，使用前建议验证
- Auth=No 的 API 通常有调用频率限制
- LLM API 提供商可能会用请求数据训练模型（需逐家确认 TOS）
- 不要在生产环境依赖免费 API 的可用性
