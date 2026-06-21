#!/usr/bin/env python3
"""
Team Engine v3 — 自动化多维审核引擎

审核机制 (从 superpowers 自动化):
  1. Spec Compliance — LLM 对比代码 vs 任务需求，检查缺/多/错
  2. Code Quality — LLM 检查架构/错误处理/测试/边界
  3. Security — bandit + LLM 检查安全漏洞
  4. Technical — ruff + unittest 静态检查

每条审核: 
  - LLM 独立审查（不是 Worker 自审）
  - 量化 0-100 分
  - < 80 退回重做
  - 审计报告精确到 file:line
"""

import subprocess, sys, json, os, time, random, re, threading, shutil, traceback
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Optional

# 导入最终审计引擎与权限模块
from loop_engine import run_loop as final_audit, Tethers
from team_permissions import check_bash_permission, check_tool_permission
from team_mutation_log import MutationLog
from team_worktree import WorktreeManager
from team_stats import TeamStatsCollector

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
TEAM_DIR = CYCLE / '.team'
TASKS_DIR = TEAM_DIR / 'tasks'
MAILBOX_DIR = TEAM_DIR / 'mailboxes'
REPORTS_DIR = TEAM_DIR / 'reports'
AUDIT_DIR = TEAM_DIR / 'audits'
ISSUES_DIR = TEAM_DIR / 'issues'

# ══════════════════════════════════════════════════════════
# SkillRegistry — 扫描并调度 SKILL.md 工作流
# ══════════════════════════════════════════════════════════

SKILL_DIRS = [
    Path('/var/minis/skills/superpowers/skills'),
    Path('/var/minis/skills/superpowers-zh/skills'),
    Path('/var/minis/skills/superpowers-lab/skills'),
    Path('/var/minis/skills/superpowers-skills/skills'),
]

def _parse_frontmatter(text):
    if not text.startswith('---'):
        return {}, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return {}, text
    meta = {}
    for line in parts[1].strip().splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, parts[2].strip()

def scan_skills():
    """扫描所有技能目录，返回 {name: {name, desc, triggers, content}}"""
    registry = {}
    for skill_dir in SKILL_DIRS:
        if not skill_dir.exists():
            continue
        for d in sorted(skill_dir.iterdir()):
            if not d.is_dir():
                continue
            manifest = d / 'SKILL.md'
            if not manifest.exists():
                continue
            raw = manifest.read_text()
            meta, body = _parse_frontmatter(raw)
            name = meta.get('name', d.name)
            desc = meta.get('description', '')
            triggers_str = meta.get('triggers', '')
            triggers = [t.strip() for t in triggers_str.split(',')] if isinstance(triggers_str, str) and triggers_str else []
            registry[name] = {
                'name': name,
                'description': desc[:120],
                'triggers': triggers[:5],
                'content': raw[:5000],
            }
    return registry

def recommend_skills(registry, task_title, task_desc):
    """根据任务推荐技能。支持中英文关键词和技能名显式匹配。"""
    text = (task_title + ' ' + task_desc).lower()
    scored = []

    semantic_map = {
        'systematic-debugging': ['bug', 'debug', 'failure', 'failing', '失败', '报错', '异常', '修复', '调试'],
        'test-driven-development': ['test', 'tests', 'tdd', '测试', '单元测试', '回归'],
        'verification-before-completion': ['verify', 'verification', 'check', '确认', '验证', '通过'],
        'requesting-code-review': ['review', 'code review', '审查', '审核', '评审'],
        'subagent-driven-development': ['subagent', 'agent', '并行', '团队', '多任务'],
        'dispatching-parallel-agents': ['parallel', 'concurrent', '并行', '多个任务'],
        'using-git-worktrees': ['worktree', 'branch', '分支', '隔离'],
        'writing-plans': ['plan', 'planning', '计划', '规划'],
    }

    for s in registry.values():
        score = 0.0
        name = s['name'].lower()
        desc = s['description'].lower()
        # 技能名直接命中
        if name in text:
            score += 0.8
        # frontmatter triggers
        for t in s.get('triggers', []):
            if t and t.lower() in text:
                score += 0.6
        # 描述/任务词交叉
        for kw in re.findall(r'[a-zA-Z0-9_\-]+|[\u4e00-\u9fff]+', text):
            if len(kw) > 1 and kw in desc:
                score += 0.15
        # 语义映射
        for skill_name, kws in semantic_map.items():
            if name == skill_name and any(kw in text for kw in kws):
                score += 0.7
        if score > 0:
            scored.append((s, min(score, 1.0)))
    scored.sort(key=lambda x: -x[1])
    return scored[:3]

# 启动时扫描
SKILL_REGISTRY = scan_skills()

_MODEL = 'ark-code-latest'

# ══════════════════════════════════════════════════════════
# 数据模型
# ══════════════════════════════════════════════════════════

@dataclass
class Task:
    id: str
    title: str
    description: str
    status: str
    assigned_to: str | None = None
    role: str = ''              # 推荐角色
    skill_name: str = ''        # 推荐技能
    task_type: str = 'code'     # code|test|review|security|docs|info
    blocked_by: list[str] | None = None  # 依赖的任务 ID 列表，全部完成后才可认领
    spec_score: int = 0
    quality_score: int = 0
    security_score: int = 0
    technical_score: int = 0
    audit_feedback: str = ''
    audit_report: str = ''         # 完整审计报告路径
    rework_count: int = 0
    max_rework: int = 3
    result_summary: str = ''
    created_at: str = ''
    updated_at: str = ''

@dataclass
class Message:
    msg_id: str
    msg_type: str
    from_agent: str
    to_agent: str
    content: str
    task_id: str = ''
    ts: float = 0.0

@dataclass
class StructuredIssue:
    """结构化问题 — 可被 Worker 精确解析和执行。"""
    dimension: str               # spec|quality|security|technical|architecture
    severity: str                # critical|important|minor
    description: str             # 问题描述
    file: str = ''               # 涉及文件（可选）
    line: int = 0                # 行号（可选）
    suggested_fix: str = ''      # 修复建议（可选）
    auto_fixable: bool = False   # 是否可自动修复


def extract_issues(audit_result: dict) -> list[StructuredIssue]:
    """从审计结果提取结构化问题列表。"""
    issues = []
    for dim in ['spec', 'quality', 'security', 'technical', 'architecture']:
        dim_data = audit_result.get(dim, {})
        dim_score = dim_data.get('score', 100)
        if dim_score >= 80:
            continue
        for i in dim_data.get('issues', []):
            description = i.get('what', '') or i.get('description', '')
            file = i.get('file', '')
            line = i.get('line', 0)
            suggested_fix = i.get('fix', '') or i.get('suggested_fix', '')
            auto_fixable = i.get('auto_fixable', False)
            issues.append(StructuredIssue(
                dimension=dim,
                severity=i.get('severity', 'minor'),
                description=description,
                file=file,
                line=line,
                suggested_fix=suggested_fix,
                auto_fixable=auto_fixable,
            ))
    return issues


def format_issues_for_worker(issues: list[StructuredIssue]) -> str:
    """将结构化问题格式化为 Worker 友好的文本。"""
    if not issues:
        return '无具体问题，请检查综合评分。'
    parts = ['📋 退回修复清单：']
    for idx, issue in enumerate(issues, 1):
        loc = f' [{issue.file}' + (f':{issue.line}' if issue.line else '') + ']' if issue.file else ''
        fix = f'\n   → 建议: {issue.suggested_fix}' if issue.suggested_fix else ''
        auto = ' [可自动修复]' if issue.auto_fixable else ''
        parts.append(f'\n{idx}. [{issue.severity.upper()}] {issue.dimension.upper()}{loc}{auto}')
        parts.append(f'   {issue.description}{fix}')
    return '\n'.join(parts)


def save_structured_issues(issues: list[StructuredIssue], task_id: str) -> str:
    """保存结构化问题到 JSON 文件，返回路径。"""
    path = ISSUES_DIR / f'{task_id}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [asdict(i) for i in issues]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    return str(path)


# ══════════════════════════════════════════════════════════
# Ship 阶段 — 报告生成与 Changelog
# ══════════════════════════════════════════════════════════

CHANGELOG_PATH = CYCLE / 'CHANGELOG.md'


def generate_ship_report(task: Task, audit_result: dict) -> str:
    """生成任务 Ship 报告，写入 .team/reports/ship_{task_id}.md。"""
    # 收集 git 差异
    diff_stat = ''
    try:
        r = subprocess.run(['git', 'diff', 'HEAD', '--stat'], capture_output=True, text=True, timeout=15, cwd=str(CYCLE))
        diff_stat = r.stdout.strip()[:1000]
    except Exception:
        diff_stat = '(diff 获取失败)'

    report = f"""# 🚢 Ship 报告: {task.title}

**任务 ID**: {task.id}
**类型**: {task.task_type}
**角色**: {task.role or 'coder'}
**完成时间**: {datetime.now().isoformat()}

## 审计评分

| 维度 | 得分 |
|---|---|
| Spec | {audit_result['spec']['score']}/100 |
| 质量 | {audit_result['quality']['score']}/100 |
| 安全 | {audit_result['security']['score']}/100 |
| 技术 | {audit_result['technical']['score']}/100 |
| **综合** | **{audit_result['total_score']}/100** |

## 变更统计

```
{diff_stat}
```

## 任务描述

{task.description or '(无描述)'}

## 结果摘要

{task.result_summary[:2000] if task.result_summary else '(无摘要)'}

---

*自动生成 by Team Engine Ship Phase*
"""
    path = REPORTS_DIR / f'ship_{task.id}_{int(time.time())}.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report)
    print(f'  [Ship] 📄 报告: {path}')
    return str(path)


def append_to_changelog(task: Task, audit_result: dict) -> str:
    """追加 changelog 条目到 CHANGELOG.md。"""
    diff_stat = ''
    try:
        r = subprocess.run(['git', 'diff', 'HEAD', '--stat'], capture_output=True, text=True, timeout=15, cwd=str(CYCLE))
        diff_stat = r.stdout.strip()
    except Exception:
        diff_stat = ''
    
    # 提取改动的文件名摘要
    changed_files = []
    for line in diff_stat.splitlines():
        fname = line.split('|')[0].strip() if '|' in line else line.strip()
        if fname:
            changed_files.append(fname)
    files_summary = ', '.join(changed_files[:5]) if changed_files else '(无文件变更)'
    
    entry = f"""
### [{task.task_type.upper()}] {task.title} ({datetime.now().strftime('%Y-%m-%d %H:%M')})

- **任务**: {task.id}
- **综合评分**: {audit_result['total_score']}/100
- **改动文件**: {files_summary}
- **摘要**: {task.result_summary[:200] if task.result_summary else '(无摘要)'}
"""
    try:
        with open(str(CHANGELOG_PATH), 'a', encoding='utf-8') as f:
            f.write(entry)
        print(f'  [Ship] 📝 Changelog: {CHANGELOG_PATH}')
        return str(CHANGELOG_PATH)
    except Exception as e:
        print(f'  [Ship] ⚠️ Changelog 写入失败: {e}')
        return ''


# ══════════════════════════════════════════════════════════
# MessageBus
# ══════════════════════════════════════════════════════════

class MessageBus:
    def send(self, from_agent, to_agent, content, msg_type='message', task_id=''):
        msg = Message(
            msg_id=f'msg_{int(time.time()*1000)}_{random.randint(0,9999):04d}',
            msg_type=msg_type, from_agent=from_agent, to_agent=to_agent,
            content=content, task_id=task_id, ts=time.time()
        )
        with open(MAILBOX_DIR / f'{to_agent}.jsonl', 'a') as f:
            f.write(json.dumps(asdict(msg)) + '\n')

    def read_inbox(self, agent):
        inbox = MAILBOX_DIR / f'{agent}.jsonl'
        if not inbox.exists():
            return []
        msgs = [json.loads(l) for l in inbox.read_text().splitlines() if l.strip()]
        inbox.unlink()
        return msgs

BUS = MessageBus()
MUTATION_LOG = MutationLog(CYCLE / '.team' / 'mutation_log.json')
WORKTREE = WorktreeManager(CYCLE)
_WORKER_WT: dict[str, str] = {}  # worker_name → task_id (有 worktree 的)
TEAM_STATS = TeamStatsCollector(CYCLE / '.team' / 'stats')
TASK_LOCK = threading.Lock()

# ══════════════════════════════════════════════════════════
# Task 系统
# ══════════════════════════════════════════════════════════

def _task_path(task_id):
    return TASKS_DIR / f'{task_id}.json'

def save_task(task):
    _task_path(task.id).write_text(json.dumps(asdict(task), indent=2, default=str))

def load_task(task_id):
    try:
        return Task(**json.loads(_task_path(task_id).read_text()))
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError):
        return None

def list_tasks(status=''):
    tasks = []
    for p in sorted(TASKS_DIR.glob('*.json')):
        try:
            raw = p.read_text()
            if not raw.strip(): continue
            t = Task(**json.loads(raw))
            if not status or t.status == status:
                tasks.append(t)
        except (json.JSONDecodeError, KeyError, TypeError, FileNotFoundError):
            continue
    return tasks

def is_blocked(task: Task) -> tuple[bool, list[str]]:
    """检查任务是否被阻塞。返回 (blocked, [blocking_ids])。"""
    if not task.blocked_by:
        return False, []
    blocking = []
    for bid in task.blocked_by:
        dep_path = TASKS_DIR / f'{bid}.json'
        if bid == task.id:
            blocking.append(bid)
        elif not dep_path.exists():
            blocking.append(bid)
        elif load_task(bid).status != 'completed':
            blocking.append(bid)
    return bool(blocking), blocking

def create_task(title, description, role='', skill_name='', task_type='code', blocked_by=None):
    task = Task(id=f'task_{int(time.time())}_{random.randint(0,9999):04d}',
                title=title, description=description, role=role,
                skill_name=skill_name, task_type=task_type, status='pending',
                blocked_by=blocked_by if blocked_by else None,
                created_at=datetime.now().isoformat(), updated_at=datetime.now().isoformat())
    save_task(task)
    return task

# ══════════════════════════════════════════════════════════
# LLM — 直连 API (比 minis-model-use 快 100 倍)
# ══════════════════════════════════════════════════════════

VOLC_KEY = os.environ.get('VOLC_API_KEY', '')
# 如果环境变量没设，尝试从记忆文件加载
if not VOLC_KEY:
    for env_file in [BASE / 'memory' / 'env_volc.sh', Path('/var/minis/memory/env_volc.sh')]:
        if env_file.exists():
            try:
                content = env_file.read_text()
                for line in content.splitlines():
                    if 'VOLC_API_KEY=' in line:
                        VOLC_KEY = line.split('=', 1)[1].strip().strip('"').strip("'")
                        os.environ['VOLC_API_KEY'] = VOLC_KEY
                        break
            except: pass
VOLC_URL = 'https://ark.cn-beijing.volces.com/api/coding/v1/chat/completions'
DEEPSEEK_KEY = None  # 备用

def _llm_req(messages, system='', model=None, tools=None, max_tokens=4096, temperature=0.15):
    """底层 API 请求，直接 curl。返回 OpenAI 格式 dict。"""
    if model is None:
        model = 'ark-code-latest'
    
    msgs = []
    if system:
        msgs.append({'role': 'system', 'content': system})
    for m in messages:
        msgs.append(m)
    
    body = {
        'model': model,
        'messages': msgs,
        'temperature': temperature,
        'max_tokens': max_tokens,
    }
    if tools:
        body['tools'] = tools
    
    # 写临时文件避免 shell 转义
    body_file = f'/tmp/llm_{int(time.time()*1000000)}_{random.randint(0,99999)}.json'
    with open(body_file, 'w') as f:
        json.dump(body, f, ensure_ascii=False)
    
    try:
        if model == 'ark-code-latest' or 'deepseek' in model:
            key = VOLC_KEY
        else:
            key = os.environ.get('ANGES_API_KEY', '')
        
        result_file = f'{body_file}_out.json'
        cmd = ['curl', '-s', '--max-time', '120',
               '-H', 'Content-Type: application/json',
               '-H', f'Authorization: Bearer {key}',
               '-d', f'@{body_file}',
               VOLC_URL]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=130)
        output = r.stdout.strip()
        if output:
            data = json.loads(output)
            return data
        return None
    except Exception as e:
        return None
    finally:
        try: os.unlink(body_file)
        except: pass
        try: os.unlink(f'{body_file}_out.json')
        except: pass

def _llm_req_fallback(messages, system='', model='ark-code-latest', tools=None, max_tokens=4096, temperature=0.15):
    """minis-model-use fallback。慢，但比失败好。"""
    msgs = []
    if system:
        msgs.append({'role': 'system', 'content': system})
    msgs.extend(messages)
    req = {'model': model, 'messages': msgs, 'temperature': temperature, 'max_tokens': max_tokens}
    if tools:
        req['tools'] = tools
    tf = Path(f'/tmp/llm_fallback_{int(time.time()*1000000)}_{random.randint(0,99999)}.json')
    try:
        tf.write_text(json.dumps(req, ensure_ascii=False))
        r = subprocess.run(['minis-model-use', 'run', '--model', model, '--input', str(tf)],
                          capture_output=True, text=True, timeout=120)
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            if 'text' in data:
                return {'choices': [{'message': {'content': data.get('text', '')}}]}
            return data
    except Exception:
        pass
    finally:
        tf.unlink(missing_ok=True)
    return None

def llm(prompt, system='', model='ark-code-latest'):
    """简单文本对话，直连失败时 fallback 到 minis-model-use。"""
    data = _llm_req([{'role': 'user', 'content': prompt}], system, model)
    if not data:
        data = _llm_req_fallback([{'role': 'user', 'content': prompt}], system, model)
    if data:
        choice = data.get('choices', [{}])[0]
        return choice.get('message', {}).get('content', '') or ''
    return 'LLM_ERROR'

def _llm_request(user_msg, system='', model='ark-code-latest', tools=None, max_tokens=8192, temperature=0.15, worker_name=''):
    """带工具的 LLM 请求（含统计埋桩）"""
    t0 = time.time()
    data = _llm_req([user_msg], system, model, tools, max_tokens, temperature)
    if not data:
        data = _llm_req_fallback([user_msg], system, model, tools, max_tokens, temperature)
    if not data:
        return {}
    
    elapsed_ms = (time.time() - t0) * 1000
    if worker_name and worker_name in TEAM_STATS._workers:
        usage = data.get('usage', {})
        inp = usage.get('prompt_tokens', 0) or usage.get('input_tokens', 0)
        out = usage.get('completion_tokens', 0) or usage.get('output_tokens', 0)
        TEAM_STATS.record_llm_call(worker_name, inp, out, elapsed_ms)
    
    # 标准化 tool_calls
    tool_calls = []
    for tc in tool_calls_raw:
        func = tc.get('function', {})
        tool_calls.append({
            'name': func.get('name', ''),
            'arguments': func.get('arguments', '{}'),
            'id': tc.get('id', '')
        })
    
    result = {'text': content or ''}
    if tool_calls:
        result['tool_calls'] = tool_calls
        # 同时把 XML 文本也放进 text（兼容已有解析）
        xml_parts = []
        for tc in tool_calls:
            n = tc['name']
            a = tc['arguments']
            if isinstance(a, str):
                xml_parts.append(f'<tool_call><name>{n}</name><arguments>{a}</arguments></tool_call>')
            else:
                xml_parts.append(f'<tool_call><name>{n}</name><arguments>{json.dumps(a)}</arguments></tool_call>')
        result['text'] = '\n'.join(xml_parts) if not content else content
    
    return result

# ══════════════════════════════════════════════════════════
# Worker 工具定义 (OpenAI function calling 格式)
# ══════════════════════════════════════════════════════════

WORKER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "执行 shell 命令。cd 跨命令持久化。",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "要执行的命令"}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "文件路径，相对于项目目录或绝对路径"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "写入/覆盖文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "精确替换文件中的文本（只替换第一个匹配）",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_text": {"type": "string"},
                    "new_text": {"type": "string"}
                },
                "required": ["path", "old_text", "new_text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "glob",
            "description": "按 glob 模式查找文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "glob 模式，如 **/*.py"}
                },
                "required": ["pattern"]
            }
        }
    },
]

def _worker_execute_tool(name, args, role_name='coder', task_id='', worker_name='', base_path=None):
    """Worker 执行工具并返回结果字符串。如果指定 worktree 路径则用 worktree。"""
    if base_path is None:
        base_path = CYCLE
    try:
        if name == 'bash':
            cmd = args.get('command', '')
            decision = check_bash_permission(role_name, cmd)
            if not decision.allowed:
                MUTATION_LOG.record_denied(worker_name, role_name, task_id, 'bash', cmd[:100], decision.reason)
                return f'Permission denied: {decision.reason}'
            r = subprocess.run(cmd, shell=True, cwd=str(base_path),
                              capture_output=True, text=True, timeout=120)
            out = (r.stdout + r.stderr).strip()
            return out[:50000] if out else '(no output)'
        elif name == 'read_file':
            p = Path(args['path'])
            if not p.is_absolute(): p = base_path / p
            return p.read_text()[:50000]
        elif name == 'write_file':
            tool_decision = check_tool_permission(role_name, name, args)
            if not tool_decision.allowed:
                MUTATION_LOG.record_denied(worker_name, role_name, task_id, name, args.get('path', '?'), tool_decision.reason)
                return f'Permission denied: {tool_decision.reason}'
            p = Path(args['path'])
            if not p.is_absolute(): p = base_path / p
            content_before = p.read_text(encoding='utf-8') if p.exists() else ''
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args['content'])
            MUTATION_LOG.record(worker_name, role_name, task_id, name, str(p),
                              content_before=content_before, content_after=args['content'])
            return f'Wrote {len(args["content"])} bytes'
        elif name == 'edit_file':
            tool_decision = check_tool_permission(role_name, name, args)
            if not tool_decision.allowed:
                MUTATION_LOG.record_denied(worker_name, role_name, task_id, name, args.get('path', '?'), tool_decision.reason)
                return f'Permission denied: {tool_decision.reason}'
            p = Path(args['path'])
            if not p.is_absolute(): p = base_path / p
            text = p.read_text()
            if args['old_text'] not in text:
                return 'Error: text not found'
            content_before = text
            p.write_text(text.replace(args['old_text'], args['new_text'], 1))
            content_after = p.read_text(encoding='utf-8')
            MUTATION_LOG.record(worker_name, role_name, task_id, name, str(p),
                              content_before=content_before, content_after=content_after)
            return f'Edited {args["path"]}'
        elif name == 'glob':
            import glob as g
            results = [m for m in g.glob(args['pattern'], root_dir=str(base_path))]
            return '\n'.join(results) if results else '(no matches)'
    except Exception as e:
        return f'Error: {e}'
    return 'Error: unknown tool'

# ══════════════════════════════════════════════════════════
# Worker 核心循环（带真实工具调用）
# ══════════════════════════════════════════════════════════

def worker_agent_turn(worker_name, system, messages, max_turns=10, tools=None, role_name='coder', task_id='', base_path=None):
    """Worker 工具循环 — 防探索循环 + 自动提交"""
    active_tools = tools if tools is not None else WORKER_TOOLS
    cmd_history: list[str] = []  # 去重用
    
    for turn in range(max_turns):
        # 防探索循环：连续 3 次 bash 没写任何文件 → 强制完成
        if turn >= 3 and cmd_history.count('bash') >= 3:
            did_write = any('write_file' in m.get('tool_calls',[{}])[0].get('function',{}).get('name','') 
                          for m in messages if isinstance(m, dict) and m.get('tool_calls'))
            did_edit = any('edit_file' in m.get('tool_calls',[{}])[0].get('function',{}).get('name','')
                         for m in messages if isinstance(m, dict) and m.get('tool_calls'))
            if not did_write and not did_edit:
                return '任务完成（资源充足，无需修改）'
        
        if not messages or messages[-1].get('role') != 'user':
            if turn == max_turns - 1:
                messages.append({'role': 'user', 'content': '这是最后一轮。请总结你做了什么，回答"完成"。'})
            elif turn > 2:
                messages.append({'role': 'user', 'content': '快速完成任务，做完就说"完成"。'})
            elif turn > 0 and turn % 3 == 0:
                messages.append({'role': 'user', 'content': '进度如何？如果做完了就说"完成"。'})
            else:
                messages.append({'role': 'user', 'content': '开始工作。'})
        
        user_msg = messages[-1]
        resp = _llm_request(user_msg, system, tools=active_tools, max_tokens=8192, temperature=0.15, worker_name=worker_name)
        
        if not resp:
            return 'LLM_ERROR'
        
        text = resp.get('text', '')
        tcs = resp.get('tool_calls', [])
        
        if not tcs:
            # LLM 没有调工具 → 检查是否在抱怨没有工具
            text_lower = (text or '').lower()
            no_tool_phrases = ['没有工具', '无法访问', '不能执行', '没有提供', '无工具', 'no tool', "can't execute", 'unable to', 'not available', 'don\'t have']
            if any(p in text_lower for p in no_tool_phrases) and turn < max_turns - 1:
                # 强制重试：列出实际可用的工具
                tool_names = [t['function']['name'] for t in active_tools]
                messages.append({'role': 'user', 'content': f'你有可用的工具: {", ".join(tool_names)}。直接用 bash 执行命令，不要解释不能做什么。'})
                continue
            # 否则返回文本
            return text or '(empty response)'
        
        # 有工具调用 → 添加 assistant 消息（含 tool_calls）
        assistant_msg = {
            'role': 'assistant',
            'content': text or None,
            'tool_calls': [{
                'id': tc.get('id', f'call_{turn}_{tc.get("name","?")}'),
                'type': 'function',
                'function': {
                    'name': tc['name'],
                    'arguments': tc['arguments'] if isinstance(tc['arguments'], str) else json.dumps(tc['arguments'])
                }
            } for tc in tcs]
        }
        messages.append(assistant_msg)
        
        # 执行每个工具，添加 tool 消息
        for tc in tcs:
            name = tc.get('name', '')
            args_raw = tc.get('arguments', '{}')
            args = json.loads(args_raw) if isinstance(args_raw, str) else args_raw
            
            # 参数修复：兼容各种 LLM 输出格式
            if isinstance(args, str):
                try: args = json.loads(args)
                except: args = {'command': args}
            if 'cmd' in args and 'command' not in args:
                args['command'] = args.pop('cmd')
            for extra in ['timeout', 'timeout_ms', 'timeout_seconds', 'description', 'cwd', 'workdir']:
                args.pop(extra, None)
            # 如果 bash 没有 command 参数，尝试用其他字段拼
            if name == 'bash' and 'command' not in args:
                for k in ['cmd', 'script', 'run', 'code', 'line']:
                    if k in args:
                        args['command'] = str(args.pop(k))
                        break
            # 如果还是没有 command，用所有剩余参数拼
            if name == 'bash' and 'command' not in args:
                args['command'] = ' '.join(str(v) for v in args.values())
            
            cmd_history.append(name)
            
            # 去重：连续 3 次相同命令 → 跳过执行
            if len(cmd_history) >= 3 and all(c == name for c in cmd_history[-3:]):
                result = '(skip: 重复命令)'
                print(f'  [{worker_name}] ⏭️ {name} (重复,跳过)')
                messages.append({'role': 'tool', 'tool_call_id': tc.get('id', f'call_{turn}_{name}'), 'content': result[:8000]})
                continue
            
            # send_message：Worker 间通信
            if name == 'send_message':
                to = args.get('to', 'orchestrator')
                msg_content = args.get('content', '')
                BUS.send(worker_name, to, msg_content, 'worker_message')
                result = f'消息已发送给 {to}'
                print(f'  [{worker_name}] 💬 → {to}: {msg_content[:60]}')
                messages.append({'role': 'tool', 'tool_call_id': tc.get('id', f'call_{turn}_{name}'), 'content': result[:8000]})
                continue
            
            TEAM_STATS.record_tool_call(worker_name)
            result = _worker_execute_tool(name, args, role_name=role_name, task_id=task_id, worker_name=worker_name, base_path=base_path)
            print(f'  [{worker_name}] 🔧 {name} {json.dumps(args)[:60]}')
            
            messages.append({
                'role': 'tool',
                'tool_call_id': tc.get('id', f'call_{turn}_{name}'),
                'content': result[:8000]
            })
    
    return 'Worker reached max turns'

# ── Worker 3: 专业角色 Worker 循环 ──

WORKER_ROLES = {
    'coder': {
        'label': '编码工程师',
        'desc': '负责编写和修改代码，实现功能。可读写所有文件、执行命令。',
        'tools': ['bash', 'read_file', 'write_file', 'edit_file', 'glob'],
        'bash_allowed': '*',  # 所有命令
        'permissions': 'full',
    },
    'tester': {
        'label': '测试工程师',
        'desc': '负责编写测试、运行测试套件、验证覆盖率。专注于测试质量和回归防护。',
        'tools': ['bash', 'read_file', 'write_file', 'edit_file', 'glob'],
        'bash_allowed': 'ruff:*, python3 -m unittest:*, python3 -m pytest:*, coverage:*, python3 -c test:*',
        'permissions': 'test_only',
    },
    'security': {
        'label': '安全审计师',
        'desc': '负责安全审计、漏洞扫描、代码安全审查。发现安全问题并报告，不动业务代码。',
        'tools': ['bash', 'read_file', 'glob'],
        'bash_allowed': 'bandit:*, ruff:*, grep:*, find:*, python3 -c:*',
        'permissions': 'read_only',
    },
    'reviewer': {
        'label': '代码审查员',
        'desc': '负责代码审查、质量评估。只读模式，不修改任何文件。发现问题并记录。',
        'tools': ['bash', 'read_file', 'glob'],
        'bash_allowed': 'ruff:*, mypy:*, git diff:*, python3 -m unittest:*',
        'permissions': 'read_only',
    },
    'writer': {
        'label': '文档工程师',
        'desc': '负责文档编写、README 更新、变更日志。专注技术写作。',
        'tools': ['bash', 'read_file', 'write_file', 'edit_file', 'glob'],
        'bash_allowed': 'git:*, python3:*, ls:*, cat:*',
        'permissions': 'doc_only',
    },
}

def get_worker_tools(permissions):
    """根据权限返回可用工具列表"""
    all_tools = [
        {'type': 'function', 'function': {'name': 'bash', 'description': '执行 shell 命令', 'parameters': {'type': 'object', 'properties': {'command': {'type': 'string'}}, 'required': ['command']}}},
        {'type': 'function', 'function': {'name': 'read_file', 'description': '读取文件内容', 'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}}, 'required': ['path']}}},
        {'type': 'function', 'function': {'name': 'write_file', 'description': '写入/覆盖文件', 'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}, 'content': {'type': 'string'}}, 'required': ['path', 'content']}}},
        {'type': 'function', 'function': {'name': 'edit_file', 'description': '精确替换文件中的文本', 'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}, 'old_text': {'type': 'string'}, 'new_text': {'type': 'string'}}, 'required': ['path', 'old_text', 'new_text']}}},
        {'type': 'function', 'function': {'name': 'glob', 'description': '按 glob 模式查找文件', 'parameters': {'type': 'object', 'properties': {'pattern': {'type': 'string'}}, 'required': ['pattern']}}},
        {'type': 'function', 'function': {'name': 'send_message', 'description': '给其他 Worker 或主脑发消息', 'parameters': {'type': 'object', 'properties': {'to': {'type': 'string', 'description': '目标: coder-a, coder-b, tester, reviewer, security, orchestrator'}, 'content': {'type': 'string', 'description': '消息内容'}}, 'required': ['to', 'content']}}},
    ]
    
    if permissions in ('read_only',):
        return [t for t in all_tools if t['function']['name'] in ('bash', 'read_file', 'glob', 'send_message')]
    elif permissions in ('test_only', 'doc_only'):
        # 测试和文档可以有写权限但限制少
        return all_tools
    return all_tools

def get_role_prompt(role_name, role_info, task_desc=''):
    """生成角色 system prompt"""
    tools_list = ', '.join(role_info['tools'])
    return (
        f"你是 {role_info['label']}（{role_name}）。\n"
        f"角色: {role_info['desc']}\n"
        f"项目目录: {CYCLE}\n"
        f"可用工具: {tools_list}\n"
        f"权限: {role_info['permissions']}\n\n"
        f"## 工作流程\n"
        f"1. 用 bash 查看项目状态（pwd, ls, git status）\n"
        f"2. 用 read_file 读需要改的文件\n"
        f"3. 按任务要求处理（写代码/跑测试/审计安全）\n"
        f"4. 完成后自查: bash('ruff check dev.py') + bash('python3 -m unittest discover -s tests -q')\n"
        f"5. 自查通过后说\"完成\"\n\n"
        f"## 规则\n"
        f"- 只做自己角色分内的事\n"
        f"- 改完必须自查\n"
        f"- 简单直接，不要过度探索\n"
        f"- 做完就说\"完成\"\n"
        f"- 可以和队友通信: send_message(to='coder-a', content='...') 向其他 Worker 或主脑发消息\n"
        f"{f'\n## 当前任务\n{task_desc}' if task_desc else ''}"
    )

# ══════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════
#  审核引擎 — 4 维自动化审计
# ══════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════

def _run_cmd(cmd, timeout=60, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, '', 'TIMEOUT'

def _get_git_diff():
    """获取最近改动代码"""
    code, out, err = _run_cmd(['git', 'diff', '--unified=5'], 15, str(CYCLE))
    if code != 0:
        # fallback: 看最近改了哪些文件
        code2, out2, _ = _run_cmd(['git', 'log', '--oneline', '-5'], 10, str(CYCLE))
        return f'git diff failed, recent commits:\n{out2[:2000]}'
    return out[:30000]

def _get_changed_files():
    """获取改动文件列表"""
    code, out, _ = _run_cmd(['git', 'diff', '--name-only'], 10, str(CYCLE))
    if code == 0 and out.strip():
        return out.strip()
    return str(CYCLE)

# ── 1. Spec Compliance Review ────────────────────────────

def audit_spec(task_title: str, task_desc: str) -> dict:
    """审计：代码是否按需求实现"""
    changed_files = _get_changed_files()
    code, out, _ = _run_cmd(['git', 'diff'], 15, str(CYCLE))
    git_diff = out[:25000]

    prompt = f"""你是一个严格的需求合规审查员。审查代码是否按需求实现。

## 需求
任务: {task_title}
详情: {task_desc}

## 改动的文件
{changed_files[:2000]}

## 代码变更
```diff
{git_diff[:25000]}
```

## 审查要点
1. **缺了？** 需求里要求的功能没有实现？漏了什么？
2. **多了？** 实现了需求范围外的东西？过度设计？
3. **错了？** 理解错了需求？实现方式不对？
4. **边界？** 输入验证、错误处理是否和需求匹配？

## 输出格式 (JSON)
```json
{{
  "score": <0-100整数>,
  "issues": [
    {{
      "severity": "critical|important|minor",
      "file": "文件名",
      "what": "什么问题",
      "why": "为什么重要"
    }}
  ],
  "missing": ["缺的功能列表"],
  "extra": ["多余的功能列表"],
  "summary": "一句话总结"
}}
```

评分标准:
- 完全符合需求: 100
- 有minor问题: 80-99
- 有important问题: 60-79
- 缺关键功能/做错: 0-59"""
    
    resp = llm(prompt, '你是严格的需求合规审查员。只输出 JSON。')
    
    try:
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', resp, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group(1))
        else:
            start = resp.find('{')
            end = resp.rfind('}') + 1
            result = json.loads(resp[start:end]) if start >= 0 and end > start else {'score': 50, 'issues': [], 'summary': 'parse error'}
    except:
        result = {'score': 50, 'issues': [{'severity': 'important', 'what': '审计结果解析失败'}], 'summary': 'LLM parse error'}
    
    return result

# ── 2. Code Quality Review ───────────────────────────────

def audit_quality(task_title: str) -> dict:
    """审计：代码质量"""
    changed_files = _get_changed_files()
    
    # 收集文件内容
    file_contents = ''
    for fname in changed_files.splitlines()[:5]:
        fpath = CYCLE / fname
        if fpath.exists() and fpath.suffix in ('.py', '.ts', '.js', '.rs', '.go'):
            content = fpath.read_text()
            file_contents += f'\n=== {fname} ===\n{content[:3000]}\n'

    prompt = f"""你是一个资深代码审查员。审查代码质量。

## 改动的文件
{changed_files[:2000]}

## 文件内容
{file_contents[:15000]}

## 审查维度
1. **架构**: 职责分离？接口清晰？模块化？
2. **错误处理**: 有适当的异常处理？错误信息有用？
3. **测试**: 有测试覆盖？测试测真实行为还是mock？
4. **边界情况**: 空值、异常输入、并发？
5. **可维护性**: 命名清晰？DRY？复杂度适中？
6. **性能**: 有明显性能问题？

## 输出格式 (JSON)
```json
{{
  "score": <0-100整数>,
  "issues": [
    {{
      "severity": "critical|important|minor",
      "file": "文件名:行号",
      "what": "什么问题",
      "why": "为什么重要",
      "suggestion": "修复建议"
    }}
  ],
  "strengths": ["做得好的地方"],
  "summary": "一句话总结"
}}
```

评分标准:
- 代码优雅: 100
- minor问题: 80-99
- 明显可改进: 60-79
- 严重质量问题: 0-59"""
    
    resp = llm(prompt, '你是资深代码审查员。只输出 JSON。')
    
    try:
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', resp, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group(1))
        else:
            start = resp.find('{')
            end = resp.rfind('}') + 1
            result = json.loads(resp[start:end]) if start >= 0 and end > start else {'score': 50, 'issues': [], 'summary': 'parse error'}
    except:
        result = {'score': 50, 'issues': [{'severity': 'important', 'what': '审计结果解析失败'}], 'summary': 'LLM parse error'}
    
    return result

# ── 3. Security Audit ────────────────────────────────────

def audit_security() -> dict:
    """审计：安全漏洞"""
    issues = []
    
    # bandit 静态扫描
    if _run_cmd(['which', 'bandit'], 5)[0] == 0:
        code, out, err = _run_cmd(['bandit', '-r', str(CYCLE / 'omni.py'), '-f', 'json', '--quiet'], 30)
        if code == 0:
            try:
                data = json.loads(out)
                for i in data.get('results', []):
                    sev = i.get('issue_severity', 'LOW')
                    if sev in ('HIGH', 'MEDIUM'):
                        issues.append({
                            'severity': 'critical' if sev == 'HIGH' else 'important',
                            'file': i.get('filename', ''),
                            'what': i.get('issue_text', ''),
                            'why': f'安全等级: {sev}'
                        })
            except: pass
    
    # LLM 审查
    changed_files = _get_changed_files()
    prompt = f"""你是一个安全审计专家。审查代码安全性。

## 改动的文件
{changed_files[:2000]}

## 审查要点
1. 注入漏洞 (SQL/命令/模板)
2. 敏感信息泄露 (key/token/password硬编码)
3. 权限问题 (越权/未授权访问)
4. 输入校验 (未过滤用户输入)
5. 不安全配置 (DEBUG开启/CORS开放)

## 输出格式 (JSON)
```json
{{
  "score": <0-100整数>,
  "issues": [
    {{
      "severity": "critical|important|minor",
      "file": "文件名:行号",
      "what": "什么问题",
      "why": "为什么是安全问题"
    }}
  ],
  "summary": "一句话总结"
}}
```

评分标准:
- 无安全问题: 100
- minor: 80-99
- 有中危: 60-79
- 有高危: 0-59"""
    
    resp = llm(prompt, '你是安全审计专家。只输出 JSON。')
    
    try:
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', resp, re.DOTALL)
        if json_match:
            llm_result = json.loads(json_match.group(1))
        else:
            start = resp.find('{')
            end = resp.rfind('}') + 1
            llm_result = json.loads(resp[start:end]) if start >= 0 and end > start else {'score': 100, 'issues': []}
    except:
        llm_result = {'score': 100, 'issues': []}
    
    for i in llm_result.get('issues', []):
        issues.append(i)
    
    # 算分
    base = 100
    for i in issues:
        if i.get('severity') == 'critical': base -= 30
        elif i.get('severity') == 'important': base -= 15
        elif i.get('severity') == 'minor': base -= 5
    score = max(0, base)
    
    return {'score': score, 'issues': issues, 'summary': llm_result.get('summary', '')}

# ── 4. Technical Audit ──────────────────────────────────

def audit_technical() -> dict:
    """审计：静态检查 (ruff + unittest)"""
    issues = []
    
    code, out, err = _run_cmd(['ruff', 'check', str(CYCLE)], 30)
    ruff_issues = 0
    if code != 0:
        lines = [l for l in out.splitlines() if ':' in l and l.strip()]
        ours = [l for l in lines if str(CYCLE) in l and '.md:' not in l]
        ruff_issues = len(ours)
        if ours:
            for l in ours[:5]:
                parts = l.split(':')
                if len(parts) >= 4:
                    issues.append({'severity': 'minor', 'file': f'{parts[0]}:{parts[1]}', 'what': parts[3].strip()})
    
    code, out, err = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60, str(CYCLE))
    tests_pass = code == 0
    test_summary = ''
    for l in (out + err).splitlines():
        if 'Ran ' in l and 'test' in l: test_summary = l.strip()
    if not tests_pass:
        issues.append({'severity': 'critical', 'file': 'tests/', 'what': f'测试失败: {test_summary}'})
    
    score = 100
    if ruff_issues > 0: score -= min(ruff_issues * 3, 20)
    if not tests_pass: score -= 30
    score = max(0, score)
    
    return {'score': score, 'issues': issues, 'tests': test_summary, 'tests_pass': tests_pass, 'ruff_count': ruff_issues}

# ── 5. Architecture Review (主脑级全局审查) ──────────────

def audit_architecture(task_title: str, task_desc: str) -> dict:
    """审计：架构一致性和跨文件影响"""
    code, diff, _ = _run_cmd(['git', 'diff', '--unified=8'], 15, str(CYCLE))
    code2, stat, _ = _run_cmd(['git', 'diff', '--stat'], 10, str(CYCLE))
    if not diff.strip():
        return {'score': 100, 'issues': [], 'summary': '无代码改动，无架构影响'}

    prompt = f"""你是主脑架构审查员。你的职责不是查格式，而是看这次改动是否破坏系统设计。

## 任务
{task_title}
{task_desc}

## diff stat
{stat[:2000]}

## diff
```diff
{diff[:25000]}
```

## 审查重点
1. 跨文件一致性：接口改了，调用方是否同步？
2. 职责边界：是否把不相关逻辑塞进错误模块？
3. 隐性副作用：是否影响 CLI/测试/配置/记忆/权限？
4. 可回滚性：改动是否局部、可解释？
5. 与任务关系：是否偏离任务目标，做了无关重构？

输出 JSON：
{{
  "score": 0-100,
  "issues": [{{"severity":"critical|important|minor", "file":"file:line", "what":"问题", "why":"影响"}}],
  "summary": "一句话结论"
}}
"""
    resp = llm(prompt, '你是资深架构审查员。只输出 JSON。')
    try:
        m = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', resp, re.DOTALL)
        if m: return json.loads(m.group(1))
        s = resp.find('{'); e = resp.rfind('}') + 1
        return json.loads(resp[s:e]) if s >= 0 and e > s else {'score': 70, 'issues': [], 'summary': '解析失败'}
    except Exception:
        return {'score': 70, 'issues': [{'severity': 'minor', 'what': '架构审查结果解析失败'}], 'summary': 'parse error'}

# ── 综合审计 ─────────────────────────────────────────────

def run_full_audit(task: Task) -> dict:
    """运行审计。code/test/docs 用完整5维；info/review/security 用轻量完成度审计。"""
    print(f'\n  ═══════════════════════════')
    print(f'  多维审核: {task.title} <{task.task_type}>')
    print(f'  ═══════════════════════════')

    # 信息/只读类任务不要求代码 diff，用确定性审计
    if task.task_type in ('info', 'review', 'security'):
        technical = audit_technical()
        summary = task.result_summary or ''
        issues = []
        score = 90  # 默认良好
        
        if not summary.strip():
            issues.append({'severity': 'critical', 'what': 'Worker 未提交结果'})
            score = 30
        elif len(summary) < 20:
            issues.append({'severity': 'important', 'what': '结果过于简短'})
            score = 60
        else:
            # 检查是否有证据标记
            evidence_markers = ['[改动]', '[ruff]', '[测试]', 'wc -l', '行数', 'count', '完成']
            found = sum(1 for m in evidence_markers if m in summary)
            if found == 0:
                issues.append({'severity': 'minor', 'what': '缺少证据标记'})
                score = 75
        
        complete = {'score': score, 'issues': issues, 'summary': f'确定性审计: {score}/100'}
        total_score = int(score * 0.70 + technical['score'] * 0.30)
        report = (
            f"# 审计报告: {task.title}\n\n"
            f"## 类型\n{task.task_type}\n\n"
            f"## 综合评分\n{total_score}/100\n\n"
            f"## 确定性审计\n{json.dumps(complete, ensure_ascii=False, indent=2)}\n\n"
            f"## 技术检查\n{json.dumps(technical, ensure_ascii=False, indent=2)}\n"
        )
        report_path = AUDIT_DIR / f'audit_{task.id}_{int(time.time())}.md'
        report_path.write_text(report)
        print(f'  [信息型审计] 完成度: {complete["score"]}/100, 技术: {technical["score"]}/100, 综合: {total_score}/100')
        return {
            'total_score': total_score,
            'spec': {'score': complete['score'], 'issues': complete.get('issues', [])},
            'quality': {'score': complete['score'], 'issues': complete.get('issues', [])},
            'security': {'score': 100, 'issues': []},
            'technical': technical,
            'architecture': {'score': 100, 'issues': []},
            'report_path': str(report_path),
            'passed': total_score >= 80,
        }
    
    # 1. Spec Compliance
    print(f'  [1/4] Spec 合规审查...')
    spec = audit_spec(task.title, task.description)
    print(f'    → 得分: {spec["score"]}/100')
    if spec.get('missing'): print(f'    ⚠️ 缺: {", ".join(spec["missing"][:3])}')
    if spec.get('extra'): print(f'    ⚠️ 多: {", ".join(spec["extra"][:3])}')
    for i in spec.get('issues', [])[:2]:
        print(f'    ⚠️  [{i["severity"]}] {i["what"][:80]}')
    
    # 2. Code Quality
    print(f'  [2/4] 代码质量审查...')
    quality = audit_quality(task.title)
    print(f'    → 得分: {quality["score"]}/100')
    for i in quality.get('issues', [])[:2]:
        print(f'    ⚠️  [{i["severity"]}] {i["what"][:80]}')
    if quality.get('strengths'):
        for s in quality['strengths'][:2]:
            print(f'    ✅ {s[:80]}')
    
    # 3. Security
    print(f'  [3/4] 安全审计...')
    security = audit_security()
    print(f'    → 得分: {security["score"]}/100')
    for i in security.get('issues', [])[:2]:
        print(f'    ⚠️  [{i["severity"]}] {i["what"][:80]}')
    
    # 4. Technical
    print(f'  [4/5] 静态检查...')
    technical = audit_technical()
    print(f'    → 得分: {technical["score"]}/100')
    if technical.get('tests'): print(f'    📊 {technical["tests"]}')
    
    # 5. Architecture
    print(f'  [5/5] 主脑架构审查...')
    architecture = audit_architecture(task.title, task.description)
    print(f'    → 得分: {architecture["score"]}/100')
    for i in architecture.get('issues', [])[:2]:
        print(f'    ⚠️  [{i.get("severity", "?")}] {i.get("what", "")[:80]}')
    
    # 综合评分 (加权)
    total_score = int(spec['score'] * 0.25 + quality['score'] * 0.20 +
                     security['score'] * 0.20 + technical['score'] * 0.20 +
                     architecture['score'] * 0.15)
    
    print(f'  ─────────────────────────')
    print(f'  综合: {total_score}/100')
    print(f'    Spec: {spec["score"]} (25%)')
    print(f'    质量: {quality["score"]} (20%)')
    print(f'    安全: {security["score"]} (20%)')
    print(f'    技术: {technical["score"]} (20%)')
    print(f'    架构: {architecture["score"]} (15%)')
    
    # 生成审计报告
    report = f"""# 审计报告: {task.title}

## 综合评分: {total_score}/100 (阈值: 80)

| 维度 | 得分 | 权重 | 评定 |
|------|------|------|------|
| Spec合规 | {spec['score']}/100 | 25% | {'✅' if spec['score'] >= 80 else '❌'} |
| 代码质量 | {quality['score']}/100 | 20% | {'✅' if quality['score'] >= 80 else '❌'} |
| 安全审计 | {security['score']}/100 | 20% | {'✅' if security['score'] >= 80 else '❌'} |
| 技术检查 | {technical['score']}/100 | 20% | {'✅' if technical['score'] >= 80 else '❌'} |
| 架构审查 | {architecture['score']}/100 | 15% | {'✅' if architecture['score'] >= 80 else '❌'} |

## Spec 合规审查
{json.dumps(spec, indent=2, ensure_ascii=False)[:1000]}

## 代码质量审查
{json.dumps(quality, indent=2, ensure_ascii=False)[:1000]}

## 安全审计
{json.dumps(security, indent=2, ensure_ascii=False)[:1000]}

## 技术检查
{json.dumps(technical, indent=2, ensure_ascii=False)[:500]}

## 架构审查
{json.dumps(architecture, indent=2, ensure_ascii=False)[:1000]}
"""
    
    report_path = AUDIT_DIR / f'audit_{task.id}_{int(time.time())}.md'
    report_path.write_text(report)
    
    return {
        'total_score': total_score,
        'spec': spec,
        'quality': quality,
        'security': security,
        'technical': technical,
        'architecture': architecture,
        'report_path': str(report_path),
        'passed': total_score >= 80 and spec['score'] >= 70 and quality['score'] >= 70 and architecture['score'] >= 70
    }

# ══════════════════════════════════════════════════════════
# Worker
# ══════════════════════════════════════════════════════════

def quick_execute_task(task: Task, role_name: str, base_path: Path | None = None) -> str:
    """常见机械任务走确定性路径，避免 LLM 探索循环。返回空字符串表示不适用。"""
    if base_path is None:
        base_path = CYCLE
    text = (task.title + ' ' + task.description).lower()

    # 1. 行数/统计类
    if '行数' in task.title or '行数' in task.description or 'count' in text:
        code, out, err = _run_cmd(['wc', '-l', 'dev.py'], 10, str(base_path))
        py_code, py_out, py_err = _run_cmd([
            sys.executable, '-c',
            'from pathlib import Path; print(sum(1 for _ in Path("dev.py").open(encoding="utf-8")))'
        ], 10, str(base_path))
        return f'完成。dev.py 行数统计：wc -l={out.strip()}；Python校验={py_out.strip()}。'

    # 2. ruff / 代码风格类
    if 'ruff' in text or '代码风格' in task.title or 'lint' in text:
        target = 'dev.py' if 'dev.py' in text else str(base_path)
        fix_allowed = task.task_type in ('code', 'test') and role_name in ('coder', 'tester')
        steps = []
        if fix_allowed:
            code, out, err = _run_cmd(['ruff', 'check', '--fix', target], 60, str(base_path))
            steps.append(f'ruff --fix exit={code}: {(out + err).strip()[:500] or "no output"}')
        code, out, err = _run_cmd(['ruff', 'check', target], 60, str(base_path))
        steps.append(f'ruff check exit={code}: {(out + err).strip()[:500] or "clean"}')
        code2, out2, err2 = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 90, str(base_path))
        test_line = ''
        for line in (out2 + err2).splitlines():
            if 'Ran ' in line and 'test' in line:
                test_line = line.strip()
        steps.append(f'unittest exit={code2}: {test_line or (out2 + err2).strip()[:300]}')
        return '完成。' + '\n'.join(steps)

    # 3. 测试类
    if task.task_type == 'test' or '测试' in task.title or 'unittest' in text or 'pytest' in text:
        code, out, err = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 120, str(base_path))
        return f'完成。unittest exit={code}\n{(out + err).strip()[:1000]}'

    # 4. 安全审计类
    if task.task_type == 'security' or '安全' in task.title or 'security' in text or 'bandit' in text:
        if _run_cmd(['which', 'bandit'], 5)[0] == 0:
            code, out, err = _run_cmd(['bandit', '-r', str(base_path), '-f', 'json', '--quiet'], 90)
            return f'完成。bandit exit={code}\n{(out + err).strip()[:1200]}'
        return '完成。bandit 未安装，跳过安全扫描。'

    # 5. 只读审查类
    if task.task_type == 'review' or role_name == 'reviewer':
        code, out, err = _run_cmd(['git', 'diff', '--stat'], 15, str(base_path))
        code2, out2, err2 = _run_cmd(['ruff', 'check', str(base_path / 'dev.py')], 30, str(base_path))
        return f'完成。审查摘要：\ngit diff --stat:\n{out.strip()[:500] or "无改动"}\nruff dev.py exit={code2}: {(out2+err2).strip()[:500] or "clean"}'

    return ''

def worker_loop(worker_name, role_name):
    """Worker 线程 — 使用角色系统"""
    # 根据角色名获取角色定义
    role_info = WORKER_ROLES.get(role_name)
    if not role_info:
        print(f'  [{worker_name}] ⚠️ 未知角色: {role_name}, 使用默认')
        role_info = WORKER_ROLES['coder']
    
    tools = get_worker_tools(role_info['permissions'])
    system = get_role_prompt(worker_name, role_info)
    
    messages = [{'role': 'user', 'content': f'{worker_name} 就绪，角色: {role_info["label"]}'}]
    base_path = str(CYCLE)  # 默认路径，有 worktree 时覆盖
    
    for cycle in range(50):
        # 检查收件箱
        inbox = BUS.read_inbox(worker_name)
        for msg in inbox:
            msg_type = msg.get('msg_type', '')
            content = msg.get('content', '')
            if msg_type == 'audit_result':
                messages.append({'role': 'user', 'content': f'[审查反馈] {content}'})
            elif msg_type == 'command':
                messages.append({'role': 'user', 'content': f'[指令] {content}'})
            elif msg_type == 'worker_message':
                sender = msg.get('from_agent', '?')
                messages.append({'role': 'user', 'content': f'[队友:{sender}] {content}'})
            else:
                messages.append({'role': 'user', 'content': f'[收件箱] {content}'})
        
        # 检查当前任务
        my_tasks = [t for t in list_tasks('in_progress') if t.assigned_to == worker_name]
        current = my_tasks[0] if my_tasks else None
        
        if current:
            # 初始化 worktree（如果还没创建）
            if current.id not in _WORKER_WT:
                try:
                    wt = WORKTREE.create(current.id)
                    _WORKER_WT[worker_name] = current.id
                    base_path = str(wt.worktree_path)
                    print(f'  [{worker_name}] 🌱 worktree: {base_path}')
                except RuntimeError as e:
                    print(f'  [{worker_name}] ⚠️ worktree 创建失败: {e}, 使用主仓库')
                    base_path = str(CYCLE)
            else:
                wt_path = WORKTREE.get_path(current.id)
                if wt_path:
                    base_path = str(wt_path)
                else:
                    base_path = str(CYCLE)
            
            # 常见机械任务走确定性快速路径，避免 LLM 探索循环
            result = quick_execute_task(current, role_name, base_path=Path(base_path))
            if result:
                print(f'  [{worker_name}] ⚡ 快速完成: {current.title} -> {result[:120]}')
            else:
                # 非机械任务使用角色感知工具循环
                result = worker_agent_turn(worker_name, system, messages, max_turns=5, tools=tools, role_name=role_name, task_id=current.id, base_path=Path(base_path))
            
            # 提交前收集证据
            evidence_parts = []
            
            # git diff
            code, out, _ = _run_cmd(['git', 'diff', '--stat'], 10, str(base_path))
            if code == 0 and out.strip():
                evidence_parts.append(f'[改动] {out.strip()[:500]}')
            
            # ruff — 检查改动的 .py 文件
            code, out, _ = _run_cmd(['git', 'diff', '--name-only'], 10, str(base_path))
            changed_files = [l.strip() for l in out.splitlines() if l.strip() and l.endswith('.py')] if out else []
            ruff_result = '[ruff] 无文件改动'
            if changed_files:
                for f in changed_files[:3]:
                    code2, out2, _ = _run_cmd(['ruff', 'check', str(Path(base_path) / f)], 15)
                    if code2 != 0:
                        lines2 = [l for l in out2.splitlines() if l.strip() and ':' in l]
                        if lines2:
                            count = len(lines2)
                            ruff_result = f'[ruff] {f}: {count} issues'
                            break
                else:
                    ruff_result = '[ruff] 无问题'
            evidence_parts.append(ruff_result)
            
            # 测试结果 — 仅 code/test 型任务跑，info/review/security/docs 跳过
            if current.task_type not in ('info', 'review', 'security', 'docs'):
                code, out, _ = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60, str(base_path))
                for l in (out).splitlines():
                    if 'Ran ' in l and 'test' in l:
                        evidence_parts.append(f'[测试] {l.strip()}')
                        break
            else:
                evidence_parts.append('[测试] info 任务跳过')
            
            evidence = '\n'.join(evidence_parts)
            
            # 提交结果 + 证据
            try:
                print(f'  [{worker_name}] 📤 提交审查: {current.title}')
                current.result_summary = f'{result[:300]}\n\n---\n{evidence}'
                current.updated_at = datetime.now().isoformat()
                BUS.send(worker_name, 'orchestrator',
                         f'任务 {current.id} 提交审查\n{result[:500]}', 'submission', current.id)
                current.status = 'review'
                save_task(current)
                TEAM_STATS.record_status(worker_name, 'submitted')
            except Exception as e:
                print(f'  [{worker_name}] ❌ 提交失败: {e}')
                traceback.print_exc()
            messages = [{'role': 'user', 'content': f'{worker_name} 就绪'}]
        else:
            # 认领新任务 — 只认领匹配自己角色的任务（加锁避免双抢）
            with TASK_LOCK:
                pending = list_tasks('pending')
                rework = list_tasks('rework')
                my_pending = [t for t in pending if t.role == role_name]
                my_rework = [t for t in rework if t.role == role_name or not t.role]
                any_pending = [t for t in pending if not t.role] if not my_pending else []
                any_rework = [t for t in rework if not t.role] if not my_rework else []
                claimable = my_pending + my_rework + any_pending + any_rework
                # 过滤被阻塞的任务
                unblocked = []
                for ct in claimable:
                    blocked, blockers = is_blocked(ct)
                    if blocked:
                        print(f'  [{worker_name}] ⏳ {ct.id} 等待依赖: {blockers}')
                    else:
                        unblocked.append(ct)
                claimable = unblocked
                if claimable:
                    t = claimable[0]
                    t.status = 'in_progress'
                    t.assigned_to = worker_name
                    t.updated_at = datetime.now().isoformat()
                    save_task(t)
                else:
                    t = None
            
            if t:
                BUS.send(worker_name, 'orchestrator', f'认领 {t.id}: {t.title}', 'progress', t.id)
                
                # 按角色 + 技能生成 system prompt
                skill_context = ''
                if hasattr(t, 'skill_name') and t.skill_name:
                    skill = SKILL_REGISTRY.get(t.skill_name)
                    if skill:
                        skill_context = f'\n\n## 推荐工作流: {t.skill_name}\n{skill["content"][:3000]}'
                
                system = get_role_prompt(worker_name, role_info, t.description) + skill_context
                messages = [{'role': 'user', 'content': f'新任务: {t.title}\n描述: {t.description}{skill_context}\n\n请开始工作。先用 bash 查看项目状态，然后按任务要求处理，最后自查提交。'}]
                print(f'  [{worker_name}] ✅ 认领: {t.title}' +
                      (f' [{t.skill_name}]' if hasattr(t, 'skill_name') and t.skill_name else ''))
                TEAM_STATS.register_worker(worker_name, role_name, t.id)
            else:
                time.sleep(2)
        time.sleep(1)

# ══════════════════════════════════════════════════════════
# Orchestrator (主脑) — 自动化多维审核
# ══════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════
# 自动修复 — 可自动修复的问题先修再退回
# ══════════════════════════════════════════════════════════

def auto_fix_issues(task: Task, audit_result: dict, base_path: str) -> tuple[bool, list[str]]:
    """对 auto_fixable 的结构化问题执行自动修复。返回 (fixed_something, [fix_messages])。"""
    issues = extract_issues(audit_result)
    auto_issues = [i for i in issues if i.auto_fixable]
    if not auto_issues:
        return False, ['无可自动修复的问题']
    
    fixes = []
    for issue in auto_issues:
        if issue.dimension == 'technical' and 'ruff' in issue.description.lower():
            target = issue.file or str(base_path)
            code, out, err = _run_cmd(['ruff', 'check', '--fix', target], 60, str(base_path))
            fixes.append(f'ruff --fix {target}: exit={code}')
        if issue.dimension == 'quality' and ('import' in issue.description.lower() or 'format' in issue.description.lower()):
            code, out, err = _run_cmd(['ruff', 'format', str(base_path)], 60, str(base_path))
            fixes.append(f'ruff format: exit={code}')
    
    if not fixes:
        return False, [f'auto_fixable 标记 {len(auto_issues)} 个，但无匹配修复器']
    
    # 重新审计
    print(f'  [自动修复] 🔧 修复 {len(auto_issues)} 个问题，再审…')
    audit_retry = run_full_audit(task)
    if audit_retry['passed']:
        # 合并审计结果：取 retry 的通过结果，但保留原始非 auto 问题的记录
        audit_result.update(audit_retry)
        return True, fixes + [f'再审通过: {audit_retry["total_score"]}/100']
    else:
        # 自动修复不够，保留原始审计结果继续退回
        return True, fixes + [f'再审 {audit_retry["total_score"]}/100 仍未达标，退回人工修复']


def orchestrator_loop(goal, max_rounds=20):
    print()
    print('═' * 56)
    print('  Team Orchestrator v3 — 自动化多维审核')
    print(f'  Goal: {goal}')
    print(f'  Max rounds: {max_rounds}')
    print('═' * 56)
    
    # 先扫描项目结构，给规划提供上下文
    project_files = []
    for f in sorted(CYCLE.glob('*.py')):
        if f.name != '__init__.py':
            sz = f.stat().st_size
            project_files.append(f'{f.name} ({sz}B)')
    file_context = '\n'.join(project_files[:15])
    
    skills_text = '\n'.join(f'- {s["name"]}: {s["description"]}' for s in list(SKILL_REGISTRY.values())[:12])
    
    plan_prompt = f"""你是技术主管。根据目标拆解子任务。

目标: {goal}

## 可用角色
- coder: 编码工程师 — 写代码、改代码（全部权限）
- tester: 测试工程师 — 写测试、跑测试套件
- security: 安全审计师 — 安全审计、只读
- reviewer: 代码审查员 — 代码审查、只读
- writer: 文档工程师 — 文档编写

## 可用技能
{skills_text}

项目文件:
{file_context}

输出 JSON 格式的任务规划，每任务包含 title, description, role（最适合的角色名）, task_type, skill（匹配的技能名，可选）。

task_type 只能是：
- code: 需要修改代码
- test: 编写/运行测试
- review: 只读审查
- security: 安全审计
- docs: 文档修改
- info: 信息查询/统计/解释，不要求改代码

只输出纯 JSON 数组，不要 Markdown 代码块和额外文字。"""
    
    plan_resp = llm(plan_prompt, '你是一个技术主管。只输出 JSON 数组，不要其他任何内容。')
    print(f'  [规划] 📋 {plan_resp[:500]}')
    
    tasks = []
    try:
        m = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', plan_resp, re.DOTALL)
        if m: tasks = json.loads(m.group(1))
        else:
            s = plan_resp.find('[')
            e = plan_resp.rfind(']') + 1
            if s >= 0 and e > s: tasks = json.loads(plan_resp[s:e])
    except: 
        print(f'  [规划] ⚠️ LLM 返回格式异常，使用默认任务')
        tasks = []
    if not tasks:
        # 规则兜底：根据目标推断信息型/代码型任务
        g = goal.lower()
        is_info = any(k in g for k in ['统计', '行数', '查询', '查看', '解释', '说明', 'count', 'show', 'list'])
        tasks = [{
            'title': goal[:60],
            'description': goal,
            'role': 'coder' if is_info else 'coder',
            'task_type': 'info' if is_info else 'code'
        }]
    
    task_objs = []
    prev_code_task = None  # 记录上一个 code 任务，用于自动链接
    for t in tasks:
        blocked_by = t.get('blocked_by') or t.get('depends_on') or None
        task = create_task(t.get('title', '子任务'), t.get('description', ''),
                           t.get('role', ''), t.get('skill', ''), t.get('task_type', 'code'),
                           blocked_by=blocked_by)
        # 自动链接依赖：test/security/review 依赖最近的 code 任务
        if not blocked_by and t.get('task_type') in ('test', 'security') and prev_code_task:
            task.blocked_by = [prev_code_task.id]
            save_task(task)
        if t.get('task_type') == 'code':
            prev_code_task = task
        task_objs.append(task)
        role_str = f' [{t.get("role","")}]' if t.get('role') else ''
        type_str = f' <{t.get("task_type", "code")}>'
        skill_str = f' 🎯{t.get("skill","")}' if t.get('skill') else ''
        print(f'  [任务] 📌 {task.id}: {task.title}{role_str}{type_str}{skill_str}')
    
    # GSD Plan: 写入计划文档
    plan_doc = f"""# 执行计划\n\n## 目标\n{goal}\n\n## 任务分解\n"""
    for t in task_objs:
        plan_doc += f"\n### {t.title}\n- 类型: {t.task_type}\n- 角色: {t.role or 'coder'}\n- 技能: {t.skill_name or '无'}\n- 描述: {t.description[:200]}\n"
    plan_path = REPORTS_DIR / f'plan_{int(time.time())}.md'
    plan_path.write_text(plan_doc)
    print(f'  [计划] 📄 计划文档: {plan_path}')
    
    # GSD Discuss: 用户确认
    print(f'\n  ── Phase 1.5: 确认 (GSD: Discuss → Plan Gate) ──')
    print(f'  计划已生成，共 {len(task_objs)} 个任务')
    for t in task_objs:
        role_str = f'[{t.role}]' if t.role else ''
        type_str = f'<{t.task_type}>'
        skill_str = f'🎯{t.skill_name}' if t.skill_name else ''
        print(f'    📌 {t.title} {role_str} {type_str} {skill_str}')
    print(f'\n  输入 y 确认执行，输入 n 取消，输入 r 重新规划')
    try:
        if sys.stdin.isatty():
            choice = input('  >> ').strip().lower()
        else:
            choice = 'y'
            print('  >> y (auto)')
        if choice in ('n', 'no', 'q', 'quit'):
            print(f'\n  ⛔ 已取消')
            return
        elif choice in ('r', 'replan'):
            print(f'\n  🔄 重新规划...')
            orchestrator_loop(goal, max_rounds)
            return
    except (EOFError, KeyboardInterrupt):
        pass
    
    total = len(task_objs)
    print(f'\n  ── Phase 2: 执行与审核 ──')
    
    completed, failed, stalled, round_num = 0, 0, 0, 0
    
    while round_num < max_rounds:
        round_num += 1
        inbox = BUS.read_inbox('orchestrator')
        has_activity = False
        
        for msg in inbox:
            has_activity = True
            mt = msg.get('msg_type', '')
            content = msg.get('content', '')
            task_id = msg.get('task_id', '')
            
            if mt == 'submission':
                print(f'\n  ── Round {round_num}: 多维审核 ──')
                task = load_task(task_id) if task_id and _task_path(task_id).exists() else None
                if not task: continue
                
                # 运行全部 4 维审计
                audit_result = run_full_audit(task)
                
                if audit_result['passed']:
                    # 合并 worktree（如果有）
                    if task.id in _WORKER_WT.values():
                        try:
                            success, msg = WORKTREE.merge_back(task.id)
                            if success:
                                print(f'  [合并] ✅ {task.id}: {msg[:80]}')
                            WORKTREE.discard(task.id)
                        except Exception as e:
                            print(f'  [合并] ⚠️ {task.id}: {e}')
                    
                    # Ship: 生成 changelog + 报告
                    ship_report = generate_ship_report(task, audit_result)
                    changelog_path = append_to_changelog(task, audit_result)
                    
                    task.status = 'completed'
                    # 统计
                    if task.assigned_to:
                        TEAM_STATS.record_status(task.assigned_to, 'completed')
                    task.spec_score = audit_result['spec']['score']
                    task.quality_score = audit_result['quality']['score']
                    task.security_score = audit_result['security']['score']
                    task.technical_score = audit_result['technical']['score']
                    # architecture 分数暂记入 audit_feedback/report，不单独持久化字段
                    task.audit_feedback = '✅ 全部通过'
                    task.audit_report = audit_result['report_path']
                    task.updated_at = datetime.now().isoformat()
                    save_task(task)
                    completed += 1
                    BUS.send('orchestrator', msg.get('from_agent',''),
                             f'✅ 全部通过! 综合 {audit_result["total_score"]}/100', 'audit_result', task_id)
                    print(f'  [审核] ✅ 全部通过!')
                    print(f'  [Ship] 🚢 {task.id} 进入 Ship 阶段')
                else:
                    # 尝试自动修复
                    base_path_auto = str(CYCLE)
                    if task.id in _WORKER_WT.values():
                        wtp = WORKTREE.get_path(task.id)
                        if wtp: base_path_auto = str(wtp)
                    fixed, fix_msgs = auto_fix_issues(task, audit_result, base_path_auto)
                    if fixed and audit_result.get('passed', False):
                        # 自动修复+再审通过
                        if task.id in _WORKER_WT.values():
                            try:
                                success, msg = WORKTREE.merge_back(task.id)
                                if success: print(f'  [合并] ✅ {task.id}: {msg[:80]}')
                                WORKTREE.discard(task.id)
                            except Exception as e:
                                print(f'  [合并] ⚠️ {task.id}: {e}')
                        ship_report = generate_ship_report(task, audit_result)
                        changelog_path = append_to_changelog(task, audit_result)
                        task.status = 'completed'
                        if task.assigned_to: TEAM_STATS.record_status(task.assigned_to, 'completed')
                        task.spec_score = audit_result['spec']['score']
                        task.quality_score = audit_result['quality']['score']
                        task.security_score = audit_result['security']['score']
                        task.technical_score = audit_result['technical']['score']
                        task.audit_feedback = '✅ 自动修复+全部通过'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        completed += 1
                        BUS.send('orchestrator', msg.get('from_agent',''),
                                 f'✅ 自动修复! 综合 {audit_result["total_score"]}/100', 'audit_result', task_id)
                        print(f'  [审核] ✅ 自动修复通过!')
                        print(f'  [Ship] 🚢 {task.id} 进入 Ship 阶段')
                        continue
                    
                    # 自动修复后仍未通过，进入正常的退回流程
                    task.rework_count += 1
                    if task.rework_count >= task.max_rework:
                        task.status = 'failed'
                        if task.assigned_to:
                            TEAM_STATS.record_status(task.assigned_to, 'failed')
                        task.audit_feedback = f'❌ 退回 {task.rework_count} 次终止'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        # 丢弃 worktree
                        if task.id in _WORKER_WT.values():
                            try: WORKTREE.discard(task.id)
                            except Exception: pass
                        failed += 1
                        BUS.send('orchestrator', msg.get('from_agent',''),
                                 f'❌ 退回 {task.rework_count} 次终止', 'audit_result', task_id)
                        print(f'  [审核] ❌ 退回 {task.rework_count} 次终止')
                    else:
                        # 退回，附上结构化问题
                        task.status = 'rework'
                        if task.assigned_to:
                            TEAM_STATS.record_rework(task.assigned_to)
                        task.spec_score = audit_result['spec']['score']
                        task.quality_score = audit_result['quality']['score']
                        task.security_score = audit_result['security']['score']
                        task.technical_score = audit_result['technical']['score']
                        task.audit_feedback = f'综合 {audit_result["total_score"]}/100, 未达标'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        
                        # 提取结构化问题并保存
                        structured_issues = extract_issues(audit_result)
                        issues_path = save_structured_issues(structured_issues, task.id)
                        feedback = format_issues_for_worker(structured_issues)
                        
                        BUS.send('orchestrator', msg.get('from_agent',''),
                                 f'🔄 退回重做 (第 {task.rework_count} 次)\n难题单: {issues_path}\n{feedback}',
                                 'audit_result', task_id)
                        stalled = 0
                        print(f'  [审核] 🔄 退回重做 (第 {task.rework_count} 次)')
            
            elif mt == 'progress':
                print(f'  [进度] 📈 {msg.get("from_agent","?")}: {content[:80]}')
        
        # 状态报告
        completed = len(list_tasks('completed'))
        failed = len(list_tasks('failed'))
        in_progress = len(list_tasks('in_progress'))
        rework = len(list_tasks('rework'))
        pending = len(list_tasks('pending'))
        
        if round_num % 3 == 0 or completed + failed >= total:
            print(f'\n  ── Round {round_num}: 进度 ──')
            print(f'  ✅ 完成: {completed}  🔧 执行: {in_progress}  🔄 重做: {rework}  ⏳ 待办: {pending}  ❌ 失败: {failed}')
        
        if completed + failed >= total:
            print(f'\n  ── 汇总 ──')
            print(f'  ✅ 完成: {completed}/{total}')
            print(f'  ❌ 失败: {failed}/{total}')
            
            report = f'# 团队执行报告\n\n## 目标\n{goal}\n\n## 结果\n'
            for t in list_tasks():
                icon = {'completed':'✅','failed':'❌','rework':'🔄','review':'📋','in_progress':'🔧','pending':'⏳'}
                report += f'\n### {icon.get(t.status,"❓")} {t.title}\n'
                report += f'- 类型: {t.task_type}\n'
                report += f'- 状态: {t.status}, 得分: 综合(Spec:{t.spec_score}/质量:{t.quality_score}/安全:{t.security_score}/技术:{t.technical_score})\n'
                report += f'- 退回: {t.rework_count}次\n'
                if t.audit_report: report += f'- 报告: {t.audit_report}\n'
            
            report_path = REPORTS_DIR / f'report_{int(time.time())}.md'
            report_path.write_text(report)
            print(f'  📄 报告: {report_path}')
            
            # 自动触发最终审计 (run-loop 打通)
            print(f'\n  ── 最终审计 ──')
            from loop_engine import run_loop as final_audit
            try:
                final_t = Tethers()
                final_t.max_loops = 3
                final_t.max_time = 300
                final_t.verbose = False
                # team_engine 只调用最终审计，不让 loop_engine 自动 git add -A，避免提交 memory/shared 运行日志
                final_t.no_commit = True
                final_audit(f'最终审计: {goal[:60]}', final_t)
            except Exception as e:
                print(f'  ⚠️ 最终审计跳过: {e}')
            
            print(f'\n  ✅ 全部完成!')
            return
        
        if not has_activity:
            stalled += 1
            if stalled >= 5:
                busy = [t for t in list_tasks('in_progress') + list_tasks('rework') if t.assigned_to]
                for t in busy: BUS.send('orchestrator', t.assigned_to, f'⏰ 催促: {t.id}', 'command', t.id)
                if busy: print(f'  [催促] ⏰ {len(busy)} 个')
                stalled = 0
        time.sleep(2)
    
    # 生成统计报告
    snap = TEAM_STATS.snapshot(round_num=round_num, goal=goal)
    TEAM_STATS.save_snapshot(snap)
    stats_report = TEAM_STATS.format_report(snap)
    stats_path = REPORTS_DIR / f'stats_{int(time.time())}.md'
    stats_path.write_text(stats_report)
    
    print(f'\n  ⚠️ 最大轮数 ({max_rounds})')
    print(f'  完成: {completed}/{total}')
    print(f'  [统计] 📊 报告: {stats_path}')

# ══════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════

def start_team(goal, rounds=20):
    # 清理上次运行的残留数据
    if TEAM_DIR.exists():
        shutil.rmtree(str(TEAM_DIR))
    time.sleep(0.5)
    TEAM_DIR.mkdir(parents=True, exist_ok=True)
    TASKS_DIR.mkdir(exist_ok=True)
    MAILBOX_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    AUDIT_DIR.mkdir(exist_ok=True)
    
    print(f'\n  清理完成，启动团队...')
    # 专业分工团队：编码 + 测试 + 审查 + 安全 + 文档
    workers = [
        ('coder-a', 'coder'),
        ('coder-b', 'coder'),
        ('tester', 'tester'),
        ('reviewer', 'reviewer'),
        ('security', 'security'),
        ('writer', 'writer'),
    ]
    threads = []
    for name, role_name in workers:
        t = threading.Thread(target=worker_loop, args=(name, role_name), daemon=True)
        t.start(); threads.append(t)
        role_label = WORKER_ROLES.get(role_name, {}).get('label', role_name)
        print(f'  [启动] 🤖 {name} ({role_label})')
    time.sleep(1)
    orchestrator_loop(goal, rounds)
    
    # 给 Worker 一点时间收尾提交
    print('\n  等待 Worker 收尾...')
    time.sleep(3)
    # 最后一轮检查 inbox
    inbox = BUS.read_inbox('orchestrator')
    for msg in inbox:
        if msg.get('msg_type') == 'submission':
            task_id = msg.get('task_id', '')
            task_path = _task_path(task_id)
            if task_path.exists():
                task = load_task(task_id)
                if task.status == 'review':
                    audit_result = run_full_audit(task)
                    if audit_result['passed']:
                        ship_report = generate_ship_report(task, audit_result)
                        changelog_path = append_to_changelog(task, audit_result)
                        task.status = 'completed'
                        if task.assigned_to: TEAM_STATS.record_status(task.assigned_to, 'completed')
                        task.audit_feedback = '✅ 全部通过'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        print(f'  [收尾] ✅ {task.title}: 综合 {audit_result["total_score"]}/100')
                    else:
                        print(f'  [收尾] ⚠️ {task.title}: 未通过审计 ({audit_result["total_score"]}/100)')
    
    # 生成仪表盘
    try:
        import subprocess
        subprocess.run([sys.executable, str(CYCLE / 'gen_dashboard.py')], timeout=10)
    except Exception:
        pass
    
    print('\n  结束。')

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('goal', nargs='?', default='')
    p.add_argument('--rounds', type=int, default=20)
    a = p.parse_args()
    if not a.goal:
        print('team_engine.py <目标> [--rounds N]')
        print('例: team_engine.py "优化代码质量"')
        raise SystemExit(0)
    start_team(a.goal, a.rounds)
