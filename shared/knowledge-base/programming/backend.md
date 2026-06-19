# 🖥️ 编程 - 后端领域 (Backend)

> 最后更新: 2026-06-19

---

## ⚙️ 后端架构演进

```
单体 → SOA → 微服务 → 服务网格 → 无服务器 → 边缘计算
                          ↓
                    云原生 + AI 原生
```

### 现代后端架构模式

- **BFF (Backend For Frontend)**: 每个前端一个专属后端
- **GraphQL Federation**: 多个子图合成统一入口
- **Event Sourcing + CQRS**: 事件溯源 + 读写分离
- **Saga Pattern**: 分布式事务编排
- **Sidecar Pattern**: 通用逻辑旁路（日志/监控/鉴权）
- **Strangler Fig**: 渐进式系统重构

---

## 🚀 语言选型深度对比

### 性能基准（大致参考）

| 语言 | 请求/秒 | 内存/请求 | 启动时间 | 二进制大小 |
|------|---------|-----------|---------|-----------|
| Rust (Axum) | 250K+ | ~2KB | ~0ms | ~5MB |
| Go (Fiber) | 180K+ | ~5KB | ~2ms | ~10MB |
| Zig | 200K+ | ~3KB | ~1ms | ~3MB |
| Java (Spring Boot 3 GraalVM) | 80K+ | ~10KB | ~50ms | ~40MB |
| Node (Hono) | 60K+ | ~8KB | ~100ms | ~30MB |
| Python (FastAPI) | 15K+ | ~20KB | ~500ms | ~50MB+ |
| Ruby (Rails 8) | 5K+ | ~50KB | ~2s | ~100MB+ |

### 后端语言选择决策树

```
需要极致性能? ──是──→ 系统编程? ──是──→ Rust
                      │           否──→ Go
                     否
需要快速迭代? ──是──→ AI相关? ──是──→ Python
                      │           否──→ TypeScript (Hono/NestJS)
                     否
企业级/团队大? ──是──→ Java (Spring Boot / Quarkus)
                     否
新兴/个人项目? ──────→ Zig / Elixir / Kotlin
```

---

## 🗄️ 数据库深度指南

### 关系型 (PostgreSQL 优先)

```sql
-- PostgreSQL 16+ 关键特性
-- 1. JSON 查询（原生）
SELECT * FROM users WHERE data->>'email' LIKE '%@example.com';

-- 2. 全文检索
CREATE INDEX idx_articles_fts ON articles 
  USING GIN(to_tsvector('simple', title || ' ' || body));
SELECT * FROM articles 
  WHERE to_tsvector('simple', title || ' ' || body) @@ plainto_tsquery('simple', 'search query');

-- 3. 时序分区
CREATE TABLE metrics (
  ts TIMESTAMPTZ NOT NULL,
  data JSONB
) PARTITION BY RANGE (ts);

-- 4. 逻辑复制 (CDC)
CREATE PUBLICATION my_pub FOR TABLE users, orders;
CREATE SUBSCRIPTION my_sub CONNECTION 'host=other-db' PUBLICATION my_pub;

-- 5. pgvector 向量搜索
CREATE INDEX ON items USING hnsw (embedding vector_cosine_ops);
SELECT * FROM items ORDER BY embedding <=> '[0.1, 0.2, ...]' LIMIT 10;
```

**ORM 选择**:

| 语言 | ORM | 特点 |
|------|-----|------|
| Go | GORM / sqlc / Ent | sqlc 类型安全最推荐 |
| Python | SQLAlchemy 2.0 / Tortoise ORM | 异步选 Tortoise |
| TypeScript | Prisma / Drizzle | Drizzle 更轻量、类型更安全 |
| Rust | Diesel / SeaORM | Diesel 同步，SeaORM 异步 |
| Java | JPA / jOOQ / MyBatis | jOOQ 类型安全 |
| Kotlin | Exposed | JetBrains 出品 |

### NoSQL 选型

```
文档: MongoDB 8 — JSON 灵活存储
键值: Redis 8 / Valkey — 缓存/会话/限流
时序: InfluxDB / TimescaleDB (PG扩展) — 监控/IoT
图: Neo4j / Dgraph — 社交/推荐/权限
搜索: Meilisearch / Elasticsearch — 全文搜索
向量: Qdrant / pgvector / Milvus — AI/相似度
列式: ClickHouse — OLAP/大数据分析
文档型: SurrealDB / Couchbase — 多模型
```

---

## 🔗 API 设计规范

### RESTful 最佳实践

```
# URL 命名
GET    /api/v2/users           # 列表
POST   /api/v2/users           # 创建
GET    /api/v2/users/:id       # 详情
PUT    /api/v2/users/:id       # 全量更新
PATCH  /api/v2/users/:id       # 部分更新
DELETE /api/v2/users/:id       # 删除

# 查询参数
?page=1&limit=20              # 分页
?sort=-created_at             # 排序（-降序）
?fields=id,name,email        # 字段选择
?include=posts,comments      # 关联加载
?filter[status]=active       # 过滤

# 状态码
200 OK       — 成功
201 Created  — 创建成功
204 No Content — 删除成功
400 Bad Request — 参数错误
401 Unauthorized — 未登录
403 Forbidden   — 无权限
404 Not Found   — 资源不存在
409 Conflict    — 冲突（重复/版本）
422 Unprocessable — 校验失败
429 Too Many   — 限流
500 Internal   — 服务器错误
```

### GraphQL 最佳实践

```graphql
# Schema
type Query {
  user(id: ID!): User
  users(limit: Int, offset: Int): [User!]!
}

type User {
  id: ID!
  name: String!
  email: String!
  posts(limit: Int = 10): [Post!]!
}

# 推荐工具: Apollo Server / Yoga / Pothos
# 安全: 查询复杂度分析 + 深度限制 + DataLoader
```

### gRPC / Protobuf

```protobuf
service UserService {
  rpc GetUser (GetUserRequest) returns (User);
  rpc ListUsers (ListUsersRequest) returns (stream User);
}
message User {
  string id = 1;
  string name = 2;
  string email = 3;
  google.protobuf.Timestamp created_at = 4;
}

// 场景: 微服务内部通信 / 流式传输 / 低延迟
// 工具: Connect-go / Tonic(Rust) / grpc-gateway(REST转码)
```

---

## 🔄 消息队列 & 事件驱动

### 选型矩阵

| 工具 | 模型 | 持久化 | 吞吐 | 延迟 | 适合场景 |
|------|------|--------|------|------|---------|
| Kafka | 流/日志 | ✅ | 最高 | 毫秒 | 事件溯源/CDC/大数据 |
| Redis Stream | 流 | ⚠️ (AOF) | 很高 | 微秒 | 实时/轻量 |
| RabbitMQ | 队列/交换 | ✅ | 高 | 毫秒 | 任务队列/路由 |
| NATS | 发布订阅 | ❌ | 最高 | 亚毫秒 | 微服务通信 |
| Pulsar | 流+队列 | ✅ | 高 | 毫秒 | 统一消息 |
| ZeroMQ | 无中间件 | ❌ | 最高 | 微秒 | 极低延迟内部通信 |

### 事件模式

```
# 事件携带通知 (Event Notification)
OrderCreated → 通知服务发邮件 / 通知库存扣减

# 事件携带状态 (Event Carried State Transfer)
OrderCreated { orderId, items, total, userId } → 订阅方直接获取所需数据

# CQRS + Event Sourcing
命令: POST /orders { items } → 事件存储 Append-only
查询: GET /orders/:id → 从事件投影重建状态
```

---

## 🔐 认证与授权

### 方案对比

| 方案 | 复杂度 | 状态 | 适合场景 |
|------|--------|------|---------|
| Session-Cookie | 低 | 有状态 | 传统Web、SSR |
| JWT | 中 | 无状态 | API、移动端 |
| OAuth 2.1 | 高 | 第三方 | 社交登录、开放平台 |
| Passkey (WebAuthn) | 中 | 无密码 | 现代登录 |
| OpenID Connect | 高 | 身份层 | 企业SSO |

### JWT 安全实践

```typescript
// 推荐: Access Token (15min) + Refresh Token (7 days)
// Access Token 用对称签名 (HS256)
// Refresh Token 用非对称签名 (RS256) + 旋转

// 不应该放 JWT 里: 密码、敏感信息、大对象
// 应该放 JWT 里: user_id, role, scopes, exp, iat

// 关键安全措施
✅ 短过期时间 (15-30分钟)
✅ Refresh Token 旋转 (每次刷新生成新的)
✅ Token 吊销列表 (Redis黑名单)
✅ 签名算法验证 (拒接 none 算法攻击)
✅ 不信任未加密的 payload
```

---

## ⚡ 性能优化清单

```
□ 数据库: 索引覆盖/连接池/读写分离/分表
□ 缓存: 多级缓存 (L1:本地/L2:Redis/L3:CDN)
□ 异步: 耗时操作队列化 (邮件/生成/通知)
□ 并发: 连接池/协程/Work Pool
□ 限流: Token Bucket / Sliding Window / Leaky Bucket
□ 熔断: Circuit Breaker (过载保护)
□ 重试: Exponential Backoff + Jitter
□ 压缩: Brotli/gzip 响应压缩
□ 连接复用: HTTP/2 / HTTP/3
□ 预计算: 定时预热热点数据
□ 池化: 对象池/协程池/数据库连接池
□ 零拷贝: sendfile / 共享内存
```
