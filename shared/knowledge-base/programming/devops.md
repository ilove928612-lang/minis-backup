# 🐳 编程 - DevOps & 云原生

> 最后更新: 2026-06-19

---

## 🏗️ 现代 DevOps 技能树

```
                         DevOps
         ┌───────────────┼───────────────┐
         │               │               │
       CI/CD          容器/K8s        可观测性
   ┌────┼────┐     ┌────┼────┐     ┌────┼────┐
   │    │    │     │    │    │     │    │    │
 GitHub Docker K8s 监控 日志 追踪
 Actions Compose 1.32+        │
   │    │    │     │    │    │  OpenTelemetry
 GitLab Podman Helm  │  Loki Tempo
 CI    │         Kustomize
       ├───── Terraform/Pulumi (IaC)
       ├───── Ansible/Salt (配置管理)
       ├───── Vault/SOPS (密钥管理)
       └───── ArgoCD/Flux (GitOps)
```

---

## 🐳 容器化最佳实践

### Dockerfile 优化

```dockerfile
# ✅ 多阶段构建
FROM golang:1.23-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o server

FROM scratch
COPY --from=builder /app/server /server
COPY --from=builder /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/
EXPOSE 8080
ENTRYPOINT ["/server"]
# 最终镜像 ≈ 10MB

# ✅ 层缓存优化
# 将依赖安装和源码复制分开
# 先 COPY 依赖描述文件，再 go mod download
# 最后 COPY 源码

# ✅ 安全最佳实践
RUN adduser -D appuser
USER appuser
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://localhost:8080/health
```

### Docker Compose 开发环境

```yaml
version: '3.9'
services:
  app:
    build: .
    ports: ["8080:8080"]
    volumes: ["./:/app"]
    environment:
      - DATABASE_URL=postgres://user:pass@db:5432/app
      - REDIS_URL=redis://redis:6379
    depends_on: [db, redis]
    develop:
      watch: [{"action": sync, "path": "./src", "target": "/app/src"}]

  db:
    image: postgres:17-alpine
    volumes: ["pgdata:/var/lib/postgresql/data"]
    ports: ["5432:5432"]

  redis:
    image: valkey/valkey:8-alpine
    ports: ["6379:6379"]

volumes: { pgdata: }
```

---

## ☸️ Kubernetes 速查

### 核心资源速记

```yaml
# Pod — 最小部署单元
apiVersion: v1
kind: Pod
metadata:
  labels: { app: myapp }
  annotations:
    prometheus.io/scrape: "true"
spec:
  containers:
  - name: app
    image: myapp:latest
    ports: [{ containerPort: 8080 }]
    resources:
      requests: { cpu: 100m, memory: 128Mi }
      limits:   { cpu: 500m, memory: 256Mi }
    livenessProbe:  { httpGet: { path: /health, port: 8080 }, initialDelaySeconds: 5 }
    readinessProbe: { httpGet: { path: /ready,  port: 8080 }, initialDelaySeconds: 3 }

---  # Deployment — 声明式更新
apiVersion: apps/v1
kind: Deployment
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
  template:
    metadata:
      labels: { app: myapp }
    spec:
      topologySpreadConstraints:
      - maxSkew: 1
        topologyKey: topology.kubernetes.io/zone
        whenUnsatisfiable: DoNotSchedule
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector: { matchLabels: { app: myapp } }
              topologyKey: kubernetes.io/hostname
```

### K8s 常用命令

```bash
# Debug / 排查
kubectl get pods -o wide                              # 查看所有 Pod 及节点
kubectl describe pod <pod-name>                       # Pod 详情 + 事件
kubectl logs -f pod/<pod-name>                        # 跟踪日志
kubectl logs pod/<pod-name> -c <container>            # 多容器 Pod 指定容器
kubectl exec -it <pod-name> -- sh                     # 进入容器
kubectl port-forward pod/<pod-name> 8080:80           # 端口转发到本地
kubectl top pod --sort-by=cpu                         # 资源占用排序

# 排查 CrashLoopBackOff
kubectl get events --sort-by='.lastTimestamp'         # 看事件时间线
kubectl get pod -o jsonpath='{.spec.containers[*].command}' | jq  # 看入口命令

# 网络排查
kubectl run tmp --image=nicolaka/netshoot --rm -it -- /bin/bash  # 临时网络调试容器
```

### Helm Chart 结构

```
mychart/
├── Chart.yaml          # 元数据 (name, version, deps)
├── values.yaml         # 默认值
├── values.prod.yaml    # 环境覆盖
├── templates/
│   ├── _helpers.tpl    # 命名模板
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── ingress.yaml
│   ├── configmap.yaml
│   ├── secret.yaml     # 使用 ExternalSecretOperator
│   └── hpa.yaml
└── charts/             # 子依赖
```

---

## ⚡ 服务网格 (Service Mesh)

### Istio 核心概念

```yaml
# VirtualService — 流量路由
apiVersion: networking.istio.io/v1
kind: VirtualService
spec:
  hosts: [myapp.svc.cluster.local]
  http:
  - match: [{ headers: { "x-canary": { exact: "true" } } }]
    route: [{ destination: { host: myapp, subset: v2 }, weight: 100 }]
  - route:
    - destination: { host: myapp, subset: v1, weight: 90 }
    - destination: { host: myapp, subset: v2, weight: 10 }

# 能力: 金丝雀/蓝绿/Mirroring/超时/重试/熔断/限流/mTLS/遥测
# 替代方案: Linkerd (更轻量) / Cilium (eBPF 原生)
```

### eBPF 时代

```
传统服务网格 (sidecar代理) → eBPF 内核级 (Cilium / Istio Ambient Mesh)
优势: 无额外延迟 / 无需 sidecar / 更少资源
```

---

## 📊 可观测性 (Observability)

### OpenTelemetry 三支柱

```typescript
// 1. 链路追踪 (Tracing)
import { trace } from '@opentelemetry/api';
const tracer = trace.getTracer('my-service');
await tracer.startActiveSpan('process-order', async (span) => {
  span.setAttribute('order.id', orderId);
  try {
    await processOrder(order);
  } catch (e) {
    span.recordException(e);
    span.setStatus({ code: SpanStatusCode.ERROR });
  } finally { span.end(); }
});

// 2. 指标 (Metrics)
import { metrics } from '@opentelemetry/api';
const meter = metrics.getMeter('my-service');
const requestCount = meter.createCounter('http.requests.total', {
  description: 'Total HTTP requests'
});
requestCount.add(1, { method: 'GET', status: '200' });

// 3. 日志 (Logging)
// 结构化 JSON 日志
console.log(JSON.stringify({
  level: 'error',
  timestamp: new Date().toISOString(),
  service: 'orders',
  trace_id: span.spanContext().traceId,
  message: 'Failed to process order',
  error: err.message,
  order_id: orderId
}));
```

### 监控栈推荐

```
轻量 (小团队): Prometheus + Grafana + Loki + Tempo
企业 (大团队): Grafana Cloud / Datadog / New Relic
K8s 原生: Prometheus Operator + Grafana Operator + OpenTelemetry Operator
告警: Alertmanager + PagerDuty / Slack / 飞书/钉钉 Webhook
```

---

## 🔧 CI/CD 流水线

### GitHub Actions 完整示例

```yaml
name: CI/CD
on:
  push: { branches: [main] }
  pull_request: { branches: [main] }

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
      - run: go vet ./...
      - run: golangci-lint run

  test:
    needs: lint
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17
        env: { POSTGRES_PASSWORD: test }
        options: --health-cmd pg_isready --health-interval 5s
    steps:
      - uses: actions/checkout@v4
      - run: go test -race -coverprofile=coverage.out ./...
      - uses: codecov/codecov-action@v4

  build-deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/login-action@v3
        with: { registry: ${{ env.REGISTRY }}, username: ${{ github.actor }}, password: ${{ secrets.GITHUB_TOKEN }} }
      - uses: docker/build-push-action@v6
        with: { push: true, tags: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }} }
      - run: |
          kustomize edit set image myapp=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}
          kustomize build . | kubectl apply -f -
```

---

## ☁️ 云服务选型

### 主流云厂商

| 服务 | AWS | GCP | Azure | 国内替代 |
|------|-----|-----|-------|---------|
| 计算 | EC2/Lambda | Cloud Run | VM/Functions | 阿里云ECS/FC |
| K8s | EKS | GKE | AKS | 阿里ACK/华为CCE |
| 存储 | S3 | GCS | Blob | 阿里OSS/腾讯COS |
| 数据库 | RDS/Aurora | Cloud SQL | SQL DB | 阿里RDS/腾讯CDB |
| 消息队列 | SQS/SNS | Pub/Sub | Service Bus | 阿里RocketMQ |
| CDN | CloudFront | Cloud CDN | Azure CDN | 阿里CDN/腾讯CDN |
| 边缘 | CloudFront Functions | CloudFlare Workers... | — | — |

### 基础设施即代码 (IaC)

```
Terraform / OpenTofu — 云资源声明式管理
Pulumi — 用编程语言管理云资源
CDK (AWS/GCP/Azure) — 云厂商官方 IaC
Crossplane — K8s 原生云资源管理
```
