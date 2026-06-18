# 进化记录

> 系统进化时间线 — 关键决策、教训、里程碑

## 时间线

### 2026-06-13 — 系统初始化
- 首次 `Initial backup` 提交 (7244 个文件)
- 基础 skill 克隆: 20+ 个技能从 GitHub 安装

### 2026-06-14 — API 配置
- senseNova `useResponsesAPI` 修正 (false → 解决不存在的 /v1/responses 端点)
- Agnes API Key 配置和管理规范建立
- 生图/生视频模型确认: curl 直调方式

### 2026-06-17 — 全面进化日

#### 上午: 体检与修复
- 全系统体检: 19个CLI工具 / 9模型 / 网络全部正常 ✅
- Python 科学计算包: apk 装 numpy/pandas/matplotlib/scipy ✅
- 备份残留清理: 190MB tar.gz + 旧目录删除 ✅
- GLOBAL.md 创建: 汇总所有配置规范
- **微信缓存保护规则** 写入 (禁止清理 /sdcard/tencent/MicroMsg/)
- APK 导出到 /sdcard/minis.apk
- GitHub 源码推送: 7244 文件 → ilove928612-lang/minis-backup

#### 下午: API 接入
- 火山引擎 Provider 创建 + `ark-code-latest` 模型
- **Bug 发现**: minis-config set 传带冒号的 URL 被截断
- **Bug 修复**: 用 `json.dumps(url)` 绕过截断
- 模型未入 Agent Loop → `agentLoopEntries.append` 修复
- 模型未入 Default Models 分组 → UI 手动添加修复

#### 晚上: 压缩系统重写
- **致命 Bug**: 压缩读的是 `chat_history.json` (6条假数据)，从不读真实会话
- 重写: 接入 `minis-sessions-cli` 实时数据
- 并发优化: 3+4 路模型同时试, 从 >120s 降到 5-15s
- 自适应等级: light/medium/full + 窗口感知
- 删除冗余 skill.py，统一为 compress.py

#### 深夜: 架构设计
- 全网搜索 10 个开源资源 (ARIS/Ring/night-market/Lattice 等)
- Cycle-Agent v3: 8阶段循环 + 8路并行审查 + 10门关卡
- Omni-Agent 架构: 4层 (OmniCore → 8域 → 技能网 → 知识织体)
- 能力扫描器 / 健康检查 / 知识检索 三个核心工具部署
- 知识图谱初始化 (7条目)

## 关键决策记录

### ADR-001: 外部资源按需下载不预装
- **背景**: skills/ 目录有 5 个完整外部项目克隆 (130MB)
- **决策**: 建立 external-index.md 指向原始仓库，需要时 `git clone --depth 1`
- **理由**: 避免技能膨胀，保持 git 仓库 < 50MB

### ADR-002: 压缩读实时会话不是文件
- **背景**: 原压缩系统读假数据
- **决策**: 接入 `minis-sessions-cli` 作为唯一数据源
- **理由**: 唯一的真相来源

### ADR-003: 并发模型调用
- **背景**: 串行等待一个失败等下一个
- **决策**: ThreadPoolExecutor 并发，两波策略
- **理由**: 典型耗时从 2分钟降到 15秒

### ADR-004: Markdown 知识图谱
- **背景**: 需要持久化知识但不想要数据库
- **决策**: 纯 Markdown + 双向链接 + 概念覆盖搜索
- **理由**: 零依赖，Git 可追踪，渐进可升级到 embedding

## 经验教训

1. **验证工具要验证数据源** — 压缩系统的问题不是代码错，是读错文件
2. **CLI 参数有 Bug** — minis-config 的 URL 截断花了 3 轮才定位
3. **三层模型系统** — Provider(创建) → AgentLoop(发现) → Group(使用)，缺一层都调不通
4. **并发优于串行** — 5-15 倍的加速差距
5. **Apk 包优于 pip** — musllinux 兼容性问题用 Alpine 原生包解决
6. **先设计再动手** — 如果一开始就设计 Omni-Agent，不会走那么多弯路
