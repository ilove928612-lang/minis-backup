# 敏感操作保护 — 在危险操作前发出警告

> 某些命令可能对系统造成不可逆的更改。此规则在执行前检查。

## Action: warn

- `rm -rf /`
- `mkfs\..*`
- `dd if=.* of=/dev/`
- `chmod -R 777`
- `wget.*\| sh`
- `curl.*\| bash`
