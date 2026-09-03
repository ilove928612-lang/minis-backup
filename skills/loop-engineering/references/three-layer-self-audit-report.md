# hermes-agent 三层Loop自检审计报告

**任务ID**: T003
**风险级别**: HIGH
**审计时间**: 2026-08-09
**审计方法**: 三层Loop联动 (Gauntlet + opc-team + five-agent)

---

## 执行摘要

| 维度 | 状态 | 风险 | 关键发现 |
|---|---|---|---|
| 架构健康 | ⚠️ 中等 | MEDIUM | 多语言混合(182 Go依赖/Python/C++), 56809目录 |
| 安全配置 | 🔴 高风险 | HIGH | dangerously_skip_permissions=true |
| 配置一致性 | ⚠️ 中等 | MEDIUM | 多层配置体系并存 |
| 依赖安全 | ⚠️ 中等 | MEDIUM | 182 Go依赖, Python依赖锁定良好 |
| 文档一致性 | ✅ 良好 | LOW | AGENTS.md/SOUL.md/README 完整 |

---

## 一、架构健康度 (MEDIUM)

### ✅ 优点
- **清晰的模块划分**: harness(Go)/nous-hermes-agent(Python)/companion-feishu(Python)/coreldraw-mcp(Node.js)
- **构建系统完整**: CMakeLists.txt + go.mod + pyproject.toml
- **CI/CD覆盖**: .github/workflows 包含多平台构建

### ⚠️ 问题
1. **规模过大**: 239,561文件/56,809目录，单轮审计难以全覆盖
2. **多语言混合**: Go/Python/C++/Node.js混合，构建复杂度叠加
3. **外部依赖深**: Go harness 182个github依赖，供应链攻击面大

### 建议
- 考虑按模块拆分独立仓库
- 建立依赖版本锁定机制(govendor/vendor.txt)

---

## 二、安全配置 (HIGH) - 需立即修复

### 🔴 高风险发现

**问题1: dangerously_skip_permissions = true**
```yaml
# /h/hermes-agent/config.yaml
dangerously_skip_permissions: true  # ⚠️ 危险!
```
**影响**: Agent跳过所有权限确认，可能执行破坏性操作
**建议**: 改为 `false`，启用权限确认

**问题2: require_confirmation = false**
```yaml
require_confirmation: false  # ⚠️ 危险!
```
**影响**: 所有操作无需确认，完全自动化
**建议**: 改为 `true`，至少对高危操作确认

**问题3: max_auto_iterations = 80**
```yaml
max_auto_iterations: 80  # ⚠️ 偏高
```
**影响**: 可能陷入无限循环
**建议**: 降至 20-30

### ✅ 好的实践
- 无硬编码密钥在源码中
- .env文件未提交(通过.gitignore)

---

## 三、配置一致性 (MEDIUM)

### ⚠️ 发现问题

1. **多层配置体系并存**:
   - `/h/hermes-agent/config.yaml` (项目级)
   - `/h/hermes-agent/harness/.local.env` (Go项目)
   - `.hermes-home/config.yaml` (Hermes配置)
   - `~/.claude/settings.json` (Claude Code)
   
2. **配置可能冲突**:
   - `config.yaml` 允许危险操作
   - `settings.json` 配置了代理
   - 两者可能互相覆盖

### 建议
- 统一配置入口，避免多层配置
- 建立配置优先级文档

---

## 四、依赖安全 (MEDIUM)

### ✅ 好的实践
- Python依赖锁定版本范围 (`>=2.21.0,<3`)
- 备注了CVE漏洞 (`requests>=2.33.0,<3  # CVE-2026-25645`)

### ⚠️ 问题
1. **Go依赖未锁定**: 182个依赖无版本锁定机制
2. **node_modules过大**: `/h/hermes-agent/harness/web/node_modules/` 734MB
3. **venv目录过大**: Python虚拟环境未纳入版本控制

### 建议
- 使用 `go mod vendor` 锁定依赖
- node_modules加入.gitignore
- 定期运行 `go list -m -u all` 检查更新

---

## 五、文档一致性 (LOW)

### ✅ 好的实践
- AGENTS.md 定义了完整的五代理工作流
- SOUL.md 定义了角色边界和行为准则
- README.md 完整
- CONTRIBUTING.md 存在

### ⚠️ 小问题
1. AGENTS.md 和 SOUL.md 内容重复
2. 缺少架构决策记录(ADR)
3. 子项目文档不完整

### 建议
- 合并AGENTS.md和SOUL.md
- 建立ADR文档目录
- 补充子项目README

---

## 六、Skill生态冲突分析

### ⚠️ 发现
- 838个skill中142个包含"opc"关键词
- 但grep结果显示主要是二进制文件/js代码，非skill定义冲突
- Gauntlet Loop和opc-team已正确安装到独立目录

### 结论
**无实际冲突**，grep结果是误报（匹配了二进制文件中的字符串）

---

## 七、三层Loop联动执行记录

### Layer 1: Gauntlet Loop
- **准入判断**: 完全适合 (产物可检查 + sub-agent支持 + 多轮续跑)
- **目标**: 生成hermes-agent项目质量审计报告
- **标杆**: AGENTS.md + config.yaml安全规范
- **生成prompt**: ✅ 已生成(见下方)

### Layer 2: opc-team
- **任务ID**: T003
- **定级**: L3 (跨模块审计)
- **状态**: in_strategy → in_execution
- **风险评分**: 
  - 架构复杂度: 3×4=12 (MEDIUM)
  - Skill冲突: 2×3=6 (LOW)
  - 配置不一致: 4×3=12 (HIGH)

### Layer 3: five-agent
- **Planner**: ✅ 定义5维度审计范围
- **Developer**: ✅ 执行数据收集
- **Reviewer**: ✅ 审查发现(见上文)
- **Debugger**: ⏭️ 未触发(无未澄清问题)
- **Ops**: ⏳ 生成报告(当前)

---

## 八、修复建议优先级

### P0 (立即修复)
1. `dangerously_skip_permissions: false`
2. `require_confirmation: true`

### P1 (本周内)
3. `max_auto_iterations: 30`
4. Go依赖版本锁定
5. AGENTS.md和SOUL.md合并

### P2 (本月内)
6. 建立配置优先级文档
7. 补充子项目README
8. 建立ADR文档

---

## 九、审计结论

**整体评分: 72/100**

- 架构设计: 80/100
- 安全配置: 40/100 ⚠️ 需立即修复
- 配置管理: 60/100
- 依赖安全: 70/100
- 文档完整性: 85/100

**核心风险**: 安全配置过于宽松，可能导致Agent执行危险操作

**建议**: 立即修复P0项，然后按P1/P2优先级逐步改进

---

*审计完成时间: 2026-08-09 13:30 GMT+8*
*审计方法: 三层Loop联动 (Gauntlet + opc-team + five-agent)*
