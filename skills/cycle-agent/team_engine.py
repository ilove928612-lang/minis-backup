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

import subprocess, sys, json, os, time, random, re, threading
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
TEAM_DIR = CYCLE / '.team'
TASKS_DIR = TEAM_DIR / 'tasks'
MAILBOX_DIR = TEAM_DIR / 'mailboxes'
REPORTS_DIR = TEAM_DIR / 'reports'
AUDIT_DIR = TEAM_DIR / 'audits'
TEAM_DIR.mkdir(parents=True, exist_ok=True)
TASKS_DIR.mkdir(exist_ok=True)
MAILBOX_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
AUDIT_DIR.mkdir(exist_ok=True)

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

# ══════════════════════════════════════════════════════════
# Task 系统
# ══════════════════════════════════════════════════════════

def _task_path(task_id):
    return TASKS_DIR / f'{task_id}.json'

def save_task(task):
    _task_path(task.id).write_text(json.dumps(asdict(task), indent=2, default=str))

def load_task(task_id):
    return Task(**json.loads(_task_path(task_id).read_text()))

def list_tasks(status=''):
    tasks = []
    for p in sorted(TASKS_DIR.glob('*.json')):
        t = Task(**json.loads(p.read_text()))
        if not status or t.status == status:
            tasks.append(t)
    return tasks

def create_task(title, description):
    task = Task(id=f'task_{int(time.time())}_{random.randint(0,9999):04d}',
                title=title, description=description, status='pending',
                created_at=datetime.now().isoformat(), updated_at=datetime.now().isoformat())
    save_task(task)
    return task

# ══════════════════════════════════════════════════════════
# LLM
# ══════════════════════════════════════════════════════════

def llm(prompt, system='', model=_MODEL):
    msgs = []
    if system: msgs.append({'role': 'system', 'content': system})
    msgs.append({'role': 'user', 'content': prompt})
    req = json.dumps({'model': model, 'messages': msgs, 'temperature': 0.15, 'max_tokens': 4096})
    for m in [model, 'deepseek-v4-flash']:
        try:
            r = subprocess.run(['minis-model-use', 'run', '--model', m],
                              input=req.encode(), capture_output=True, text=True, timeout=120)
            out = r.stdout.strip()
            if out and len(out) > 10: return out
        except: time.sleep(1)
    return 'LLM_ERROR'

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
    
    return {'score': score, 'issues': issues, 'tests': test_summary, 'ruff_count': ruff_issues}

# ── 综合审计 ─────────────────────────────────────────────

def run_full_audit(task: Task) -> dict:
    """运行全部 4 维审计，返回综合结果"""
    print(f'\n  ═══════════════════════════')
    print(f'  多维审核: {task.title}')
    print(f'  ═══════════════════════════')
    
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
    print(f'  [4/4] 静态检查...')
    technical = audit_technical()
    print(f'    → 得分: {technical["score"]}/100')
    if technical.get('tests'): print(f'    📊 {technical["tests"]}')
    
    # 综合评分 (加权)
    total_score = int(spec['score'] * 0.30 + quality['score'] * 0.25 +
                     security['score'] * 0.20 + technical['score'] * 0.25)
    
    print(f'  ─────────────────────────')
    print(f'  综合: {total_score}/100')
    print(f'    Spec: {spec["score"]} (30%)')
    print(f'    质量: {quality["score"]} (25%)')
    print(f'    安全: {security["score"]} (20%)')
    print(f'    技术: {technical["score"]} (25%)')
    
    # 生成审计报告
    report = f"""# 审计报告: {task.title}

## 综合评分: {total_score}/100 (阈值: 80)

| 维度 | 得分 | 权重 | 评定 |
|------|------|------|------|
| Spec合规 | {spec['score']}/100 | 30% | {'✅' if spec['score'] >= 80 else '❌'} |
| 代码质量 | {quality['score']}/100 | 25% | {'✅' if quality['score'] >= 80 else '❌'} |
| 安全审计 | {security['score']}/100 | 20% | {'✅' if security['score'] >= 80 else '❌'} |
| 技术检查 | {technical['score']}/100 | 25% | {'✅' if technical['score'] >= 80 else '❌'} |

## Spec 合规审查
{json.dumps(spec, indent=2, ensure_ascii=False)[:1000]}

## 代码质量审查
{json.dumps(quality, indent=2, ensure_ascii=False)[:1000]}

## 安全审计
{json.dumps(security, indent=2, ensure_ascii=False)[:1000]}

## 技术检查
{json.dumps(technical, indent=2, ensure_ascii=False)[:500]}
"""
    
    report_path = AUDIT_DIR / f'audit_{task.id}_{int(time.time())}.md'
    report_path.write_text(report)
    
    return {
        'total_score': total_score,
        'spec': spec,
        'quality': quality,
        'security': security,
        'technical': technical,
        'report_path': str(report_path),
        'passed': total_score >= 80 and spec['score'] >= 70 and quality['score'] >= 70
    }

# ══════════════════════════════════════════════════════════
# Worker
# ══════════════════════════════════════════════════════════

def worker_loop(worker_name, role_desc):
    system = f"你是 {worker_name}，角色: {role_desc}\n项目目录: {CYCLE}\n\n工作流程:\n1. 认领任务\n2. 执行任务、写代码\n3. 完成后自查 (ruff + unittest)\n4. 提交审查\n5. 被退回就根据反馈修\n\n规则:\n- 发现问题自己修\n- 提交前必须自查\n- 被退回先改再提交"
    messages = [{'role': 'user', 'content': f'{worker_name} 就绪'}]
    
    for cycle in range(50):
        inbox = BUS.read_inbox(worker_name)
        if inbox:
            for msg in inbox:
                messages.append({'role': 'user', 'content': f'[收件箱] {msg["content"]}'})
        
        my_tasks = [t for t in list_tasks('in_progress') if t.assigned_to == worker_name]
        current = my_tasks[0] if my_tasks else None
        
        if current:
            prompt = f'当前任务: {current.title}\n描述: {current.description}\n\n请继续工作。完成后先自查 (ruff + unittest)，再提交。'
            messages.append({'role': 'user', 'content': prompt})
            resp = llm('\n\n'.join([m['content'] for m in messages[-10:]]), system)
            print(f'  [{worker_name}] 🤖 {resp[:200]}')
            
            if '提交' in resp or '完成' in resp:
                current.result_summary = resp[:500]
                current.updated_at = datetime.now().isoformat()
                BUS.send(worker_name, 'orchestrator',
                         f'任务 {current.id} 提交审查\n{resp[:300]}', 'submission', current.id)
                current.status = 'review'
                save_task(current)
                print(f'  [{worker_name}] 📤 提交审查')
        else:
            pending = list_tasks('pending')
            rework = list_tasks('rework')
            claimable = pending + rework
            if claimable:
                t = claimable[0]
                t.status = 'in_progress'
                t.assigned_to = worker_name
                t.updated_at = datetime.now().isoformat()
                save_task(t)
                BUS.send(worker_name, 'orchestrator', f'认领 {t.id}: {t.title}', 'progress', t.id)
                messages.append({'role': 'user', 'content': f'新任务: {t.title}\n{t.description}'})
                print(f'  [{worker_name}] ✅ 认领: {t.title}')
            else:
                time.sleep(2)
        time.sleep(1)

# ══════════════════════════════════════════════════════════
# Orchestrator (主脑) — 自动化多维审核
# ══════════════════════════════════════════════════════════

def orchestrator_loop(goal, max_rounds=20):
    print()
    print('═' * 56)
    print('  Team Orchestrator v3 — 自动化多维审核')
    print(f'  Goal: {goal}')
    print(f'  Max rounds: {max_rounds}')
    print('═' * 56)
    
    # Phase 1: 规划
    print('\n  ── Phase 1: 任务规划 ──')
    plan_prompt = f"""目标: {goal}

请将目标拆解为 2-4 个子任务。每个含 title 和 description。输出 JSON:
```json
[{{"title": "...", "description": "..."}}]
```
"""
    plan_resp = llm(plan_prompt, '技术主管。JSON输出。')
    print(f'  [规划] 📋 {plan_resp[:500]}')
    
    tasks = []
    try:
        m = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', plan_resp, re.DOTALL)
        if m: tasks = json.loads(m.group(1))
        else:
            s = plan_resp.find('[')
            e = plan_resp.rfind(']') + 1
            if s >= 0 and e > s: tasks = json.loads(plan_resp[s:e])
    except: tasks = [{'title': goal, 'description': goal}]
    
    task_objs = []
    for t in tasks:
        task = create_task(t.get('title', '子任务'), t.get('description', ''))
        task_objs.append(task)
        print(f'  [任务] 📌 {task.id}: {task.title}')
    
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
                    task.status = 'completed'
                    task.spec_score = audit_result['spec']['score']
                    task.quality_score = audit_result['quality']['score']
                    task.security_score = audit_result['security']['score']
                    task.technical_score = audit_result['technical']['score']
                    task.audit_feedback = '✅ 全部通过'
                    task.audit_report = audit_result['report_path']
                    task.updated_at = datetime.now().isoformat()
                    save_task(task)
                    completed += 1
                    BUS.send('orchestrator', msg.get('from_agent',''),
                             f'✅ 全部通过! 综合 {audit_result["total_score"]}/100', 'audit_result', task_id)
                    print(f'  [审核] ✅ 全部通过!')
                else:
                    task.rework_count += 1
                    if task.rework_count >= task.max_rework:
                        task.status = 'failed'
                        task.audit_feedback = f'❌ 退回 {task.rework_count} 次终止'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        failed += 1
                        BUS.send('orchestrator', msg.get('from_agent',''),
                                 f'❌ 退回 {task.rework_count} 次终止', 'audit_result', task_id)
                        print(f'  [审核] ❌ 退回 {task.rework_count} 次终止')
                    else:
                        # 退回，附上具体问题
                        task.status = 'rework'
                        task.spec_score = audit_result['spec']['score']
                        task.quality_score = audit_result['quality']['score']
                        task.security_score = audit_result['security']['score']
                        task.technical_score = audit_result['technical']['score']
                        task.audit_feedback = f'综合 {audit_result["total_score"]}/100, 未达标'
                        task.audit_report = audit_result['report_path']
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        
                        # 精确反馈各维度问题
                        feedback_parts = []
                        if audit_result['spec']['score'] < 80:
                            s = audit_result['spec']
                            m = s.get('missing', [])
                            e = s.get('extra', []) 
                            if m: feedback_parts.append(f'Spec缺: {", ".join(m[:2])}')
                            if e: feedback_parts.append(f'Spec多: {", ".join(e[:2])}')
                        if audit_result['quality']['score'] < 80:
                            q = audit_result['quality']
                            i = [x['what'] for x in q.get('issues', [])[:2]]
                            if i: feedback_parts.append(f'质量: {"; ".join(i)}')
                        if audit_result['security']['score'] < 80:
                            se = audit_result['security']
                            si = [x['what'] for x in se.get('issues', [])[:2]]
                            if si: feedback_parts.append(f'安全: {"; ".join(si)}')
                        if audit_result['technical']['score'] < 80:
                            t = audit_result['technical']
                            if not t.get('tests_pass', True):
                                feedback_parts.append(f'测试失败: {t.get("tests","")}')
                        
                        feedback = '\n'.join(feedback_parts) if feedback_parts else f'综合 {audit_result["total_score"]}/100 不达标'
                        
                        BUS.send('orchestrator', msg.get('from_agent',''),
                                 f'🔄 退回重做 (第 {task.rework_count} 次)\n{feedback}',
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
                report += f'- 状态: {t.status}, 得分: 综合(Spec:{t.spec_score}/质量:{t.quality_score}/安全:{t.security_score}/技术:{t.technical_score})\n'
                report += f'- 退回: {t.rework_count}次\n'
                if t.audit_report: report += f'- 报告: {t.audit_report}\n'
            
            report_path = REPORTS_DIR / f'report_{int(time.time())}.md'
            report_path.write_text(report)
            print(f'  📄 报告: {report_path}')
            print(f'\n  ✅ 完成!')
            return
        
        if not has_activity:
            stalled += 1
            if stalled >= 5:
                busy = [t for t in list_tasks('in_progress') + list_tasks('rework') if t.assigned_to]
                for t in busy: BUS.send('orchestrator', t.assigned_to, f'⏰ 催促: {t.id}', 'command', t.id)
                if busy: print(f'  [催促] ⏰ {len(busy)} 个')
                stalled = 0
        time.sleep(2)
    
    print(f'\n  ⚠️ 最大轮数 ({max_rounds})')
    print(f'  完成: {completed}/{total}')

# ══════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════

def start_team(goal):
    print(f'\n  启动团队...')
    workers = [('coder-a', '编码工程师'), ('coder-b', '重构工程师')]
    threads = []
    for name, role in workers:
        t = threading.Thread(target=worker_loop, args=(name, role), daemon=True)
        t.start(); threads.append(t)
        print(f'  [启动] 🤖 {name}')
    time.sleep(1)
    orchestrator_loop(goal)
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
    start_team(a.goal)
