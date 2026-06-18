# 运维手册

> 系统体检、健康检查、自动化备份、故障自愈

## 快速体检

```bash
# 一键全系统检查
python3 /var/minis/skills/cycle-agent/healthcheck.py

# 能力扫描
python3 /var/minis/skills/cycle-agent/capability-scanner.py

# 知识检索
python3 /var/minis/skills/cycle-agent/kb-retrieve.py search "关键词"
```

## 健康检查清单

每项检查的通过条件：

| 检查项 | 通过条件 | 相关命令 |
|--------|---------|---------|
| 磁盘 | < 90% 使用率 | `df -h` |
| 内存 | 可用 > 500MB | `free -h` |
| 模型连通 | text/image/video mode 包含 | `minis-model-use list` |
| 技能完整性 | SKILL.md 存在 | `ls skills/*/SKILL.md` |
| API Key | env 文件存在且有值 | `ls memory/env_*.sh` |
| Git | 未提交变更 < 20 | `git status --short | wc -l` |
| Python 包 | numpy/pandas/scipy 可 import | `python3 -c "import numpy"` |
| 网络 | 百度 + Google 可达 | `curl -s -o /dev/null -w "%{http_code}" https://www.baidu.com` |
| 编译工具 | gcc/g++ 可用 | `which gcc` |
| 嵌套 .git | 0 个残留 | `find skills/ -name ".git" -type d | wc -l` |

## 每日自检 (自动)

```bash
# 设每天 8:00 触发
android-alarm schedule 08:00 --label "minis-heartbeat"
```

### 告警规则

| 条件 | 行动 |
|------|------|
| 磁盘 > 90% | 推送通知 + 自动清理 /tmp 和备份残留 |
| 模型不可用 | 推送通知 + 回退链切换 |
| API Key 缺失 | 推送通知 + 引导创建 |
| Python 包缺失 | 自动 `apk add` |

## 备份策略

### GitHub 源码备份

```bash
cd /var/minis
git add . && git commit -m "auto-backup: $(date +%Y%m%d-%H%M%S)"
git push origin master
```

### 备份排除项 (.gitignore)
```
*.tar.gz  /  skills/*/.git/  /  memory/env_*.sh  /
__pycache__/  /  browser/  /  offloads/  /  node_modules/
```

### APK 导出
```bash
android-shizuku-cli exec "cp /data/app/.../base.apk /sdcard/minis.apk"
# 路径: /sdcard/minis.apk (插 USB 拷贝)
```

## 清理操作

### 安全清理规则 (⚠️ 重要)
1. **禁止触碰** 微信图片/视频 — `/sdcard/tencent/MicroMsg/` 及其所有子目录
2. 任何清理操作前先列出将删除的文件
3. 备份残留优先: *.tar.gz / minis-backup-* / minis-push/

### 常规清理
```bash
# 清理 Python 缓存
find /var/minis -type d -name __pycache__ -exec rm -rf {} \; 2>/dev/null

# 清理 /tmp 下超过 24h 的文件
find /tmp -type f -mtime +1 -delete 2>/dev/null
```

## 上下文压缩

```bash
# 查看状态
python3 /var/minis/skills/context-compression/compress.py status

# 手动压缩
python3 /var/minis/skills/context-compression/compress.py

# 设置阈值 (30条消息)
python3 /var/minis/skills/context-compression/compress.py set-threshold 30
```

压缩机制详见 [压缩系统文档](compression.md)。

## 磁盘管理

当前状态: 467G 总, 77G 剩余 (84%)

### 可安全回收的空间
| 路径 | 大小 | 说明 |
|------|------|------|
| `skills/*/.git/` | ~50MB | 嵌套 git 残留 (部分无法删除) |
| `minis-backup-*` | ~300KB | 残留备份目录 |
| `shared/minis-project-backup.tar.gz` | 120MB | 已 git rm，可删 |

## 权限管理

```bash
# 检查当前权限
android-shizuku-cli exec "dumpsys package com.openminis.app | grep -A 30 'runtime permissions'"
```

| 权限 | 状态 | 用途 |
|------|------|------|
| POST_NOTIFICATIONS | ✅ | 通知访问 |
| ACCESS_FINE_LOCATION | ✅ | 定位 |
| READ_CALENDAR | ✅ | 日历 |
| Shizuku | ✅ | 系统命令 |
| Accessibility Service | ❌ | UI 自动化 |
| READ_MEDIA_IMAGES | ❌ | 照片库 |
