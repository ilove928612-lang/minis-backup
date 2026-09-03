# vloop-minis — Three-Style-Loop DSH 集成

将 [three-style-loop](https://github.com/ilove928612-lang/three-style-loop) 集成到 DSH 架构中，通过 hooks 系统实现三层闭环工程。

## 架构

```
┌─────────────────────────────────────────────────────────────┐
│                    DSH Agent (cordis)                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              vloop-minis Plugin                         │  │
│  │  /vloop setup → 配置 loop.json                        │  │
│  │  /vloop run   → 启动 L1/L2/L3 循环                    │  │
│  │  /vloop resume → 人类审核后继续                       │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    vloop Hooks 系统                         │
│  pre_run → pre_round → pre_verify → post_verify           │
│  on_pass/on_fail → post_round → post_run                   │
│                    ↑                                       │
│              DSH cordis guard                              │
└─────────────────────────────────────────────────────────────┘
```

## 安装

```bash
# 创建 skill 目录
mkdir -p /var/minis/skills/vloop-minis/hooks

# 复制文件
cp /var/minis/skills/vloop-minis/* /var/minis/skills/vloop-minis/hooks/* /tmp/

# 添加到 DSH profile
cat >> ~/.dsh/profiles/web/cordis.patch.yml << 'EOF'
- insert:
    - id: vloop-minis
      name: 'vloop-minis'
      path: '/var/minis/skills/vloop-minis'
