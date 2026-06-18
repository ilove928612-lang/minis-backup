# 故障排除手册

> 已修复问题根因分析 + 常见问题速查

## 已修复问题库

### 1. 火山引擎 400 Bad Request

**症状**: Chat UI 切换到火山引擎报 400，但 curl 直调正常。

**根因链**:
```
表层: 400 Bad Request
  ↓
L1: URL 被截断 — minis-config set 传含冒号的 URL 时只存了 "https"
  ↓
L2: 模型未入 Agent Loop — 模型条目存在但 minis-model-use 找不到
  ↓
L3: 模型未入 Default Models 分组 — Chat UI 走分组找人, 找不到路由异常
```

**修复**:
1. URL 恢复: `python3 -c "import json,subprocess; subprocess.run(['minis-config','set','...customBaseURL',json.dumps(url)])"`
2. 加入 Agent Loop: `minis-config set defaults.agentLoopEntries.append '<entry_id>'`
3. 加入分组: [设置 → 模型分组 → 添加](minis://settings/model-groups)

**教训**:
- `minis-config set` 不能直接传带冒号的 URL → 用 `json.dumps()` 绕过
- 模型系统有三个层面: Provider(创) → AgentLoop(找) → Group(用)
- curl 直调能通不等于 UI 能通

### 2. 上下文压缩不工作

**症状**: 压缩脚本运行显示 6 条消息，实际对话有 400+ 条，从不触发压缩。

**根因**:
```
压缩读的是 /var/minis/shared/chat_history.json (静态死文件, 6条假数据)
← 不读真实会话
← 整个压缩系统是摆设
```

**修复**: 重写为读 `minis-sessions-cli messages --id $SESSION_ID` 的实时数据

**教训**: 验证工具要从数据源开始验证，不是从输出看

### 3. Python 科学计算包缺失

**症状**: `import numpy` → ModuleNotFoundError

**根因**: pip 安装 musllinux_aarch64 编译失败

**修复**: 用 Alpine 原生包
```bash
apk add build-base py3-numpy py3-pandas py3-matplotlib py3-pillow py3-scipy py3-requests
```

### 4. 备份残留膨胀

**症状**: /var/minis/ 占用 1.8GB (含 190MB tar.gz + 旧 .git)

**修复**:
```bash
rm -f /var/minis/minis-source-backup-new.tar.gz
rm -f /var/minis/minis-backup-part.tar.gz.part??
rm -rf /var/minis/minis-push /var/minis/minis-backup-src
```

### 5. Git 嵌套仓库污染

**症状**: 12 个 `skills/*/.git/` 嵌套仓库，git 操作频繁报错"not recognized as a git repository"

**修复**: 部分可删（PRoot 权限限制），不可删的通过 .gitignore 排除

## 常见问题速查

### 模型相关

| 问题 | 检查 | 修复 |
|------|------|------|
| 模型调用失败 | `minis-model-use list` | 检查 API Key / Base URL |
| 模型不显示 | 检查 Agent Loop | `minis-config get defaults.agentLoopEntries` |
| UI 报 400 | 检查分组 | [设置 → 模型分组](minis://settings/model-groups) |
| 生图不通 | 检查 Agnes Key | `cat memory/env_agnes.sh` 确认值存在 |

### 系统相关

| 问题 | 检查 | 修复 |
|------|------|------|
| 磁盘满 | `df -h` | 清理备份残留 + Python 缓存 |
| pip 安装失败 | `which gcc` | `apk add build-base` |
| 命令找不到 | `which <cmd>` | `apk add <pkg>` |
| 压缩不动 | `python3 compress.py status` | 确认 SESSION_ID 存在 |

### 配置相关

| 问题 | 原因 | 修复 |
|------|------|------|
| URL 被截断 | minis-config bug | Python json.dumps 绕行 |
| API Key 丢失 | 环境变量未设 | [设置 Key](minis://settings/environments) |
| MCP 不可用 | 权限 | 检查 Shizuku |

## 诊断命令速查

```bash
# 全系统体检
python3 /var/minis/skills/cycle-agent/healthcheck.py

# 模型列表
minis-model-use list

# Provider 状态
minis-config get providers

# 磁盘/内存
df -h / && free -h

# Git 状态
cd /var/minis && git status --short | wc -l

# 环境变量
minis-config get envvars

# 会话消息数
python3 /var/minis/skills/context-compression/compress.py status

# 知识搜索
python3 /var/minis/skills/cycle-agent/kb-retrieve.py search "问题描述"
```
