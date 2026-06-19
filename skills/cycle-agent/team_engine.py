#!/usr/bin/env python3
"""
Team Engine v2 — 技能驱动团队协作引擎

架构:
  Orchestrator (主脑) — 只规划/分派/催促/审计/汇报，绝不动手写代码
  Skill Workers       — 按 SKILL.md 工作流执行任务
  Auditor             — 多维检查 + 量化评分 < 80 退回

技能生态:
  自动扫描 skills/ 下所有 SKILL.md 注册为可调度的工作流
  主脑规划时根据任务类型匹配合适技能
  Worker 加载技能内容，按工作流执行

通信: MessageBus 文件收件箱
任务板: JSON 持久化 (status/score/rework_count)
审计: 80 分及格线，退回最多 3 次
"""

import subprocess, sys, json, os, time, random, re, threading
from pathlib import Path
from dataclasses import dataclass, asdict, field
from datetime import datetime

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
SKILL_DIRS = [
    BASE / 'skills' / 'superpowers' / 'skills',
    BASE / 'skills' / 'superpowers-zh' / 'skills',
    BASE / 'skills' / 'superpowers-lab' / 'skills',
    BASE / 'skills' / 'superpowers-skills' / 'skills',
]
TEAM_DIR = CYCLE / '.team'
TASKS_DIR = TEAM_DIR / 'tasks'
MAILBOX_DIR = TEAM_DIR / 'mailboxes'
REPORTS_DIR = TEAM_DIR / 'reports'
TEAM_DIR.mkdir(parents=True, exist_ok=True)
TASKS_DIR.mkdir(exist_ok=True)
MAILBOX_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

_MODEL = 'ark-code-latest'

# ══════════════════════════════════════════════════════════
# Skill Registry — 扫描并注册所有可用技能
# ══════════════════════════════════════════════════════════

@dataclass
class Skill:
    name: str
    description: str
    content: str          # 完整 SKILL.md 内容
    source_dir: str        # 来源目录
    triggers: list[str] = field(default_factory=list)

class SkillRegistry:
    """技能注册表 — 扫描技能目录，按需加载"""

    def __init__(self):
        self._skills: dict[str, Skill] = {}
        self._scan_all()

    def _scan_all(self):
        """扫描所有技能目录"""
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
                meta, body = self._parse_frontmatter(raw)
                name = meta.get('name', d.name)
                desc = meta.get('description', '')
                triggers = meta.get('triggers', [])
                if isinstance(triggers, str):
                    triggers = [triggers]
                self._skills[name] = Skill(
                    name=name,
                    description=desc,
                    content=raw,
                    source_dir=str(d),
                    triggers=triggers
                )

    def _parse_frontmatter(self, text: str) -> tuple[dict, str]:
        """解析 YAML frontmatter"""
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

    def list_skills(self) -> list[Skill]:
        return list(self._skills.values())

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def search(self, keyword: str) -> list[Skill]:
        kw = keyword.lower()
        return [s for s in self._skills.values()
                if kw in s.name.lower() or kw in s.description.lower()]

    def recommend(self, task_title: str, task_desc: str) -> list[tuple[Skill, float]]:
        """根据任务推荐技能"""
        text = (task_title + ' ' + task_desc).lower()
        scored = []
        for s in self._skills.values():
            score = 0
            desc = s.description.lower()
            # 触发词匹配
            for t in s.triggers:
                if t.lower() in text:
                    score += 0.5
            # 描述匹配
            if any(w in desc for w in text.split()):
                score += 0.3
            # 关键字
            for kw in ['测试', 'tdd', 'test', 'review', '审计', '调试', 'debug',
                       '代码', '重构', '重构', '计划', 'plan', 'spec']:
                if kw in text and kw in desc:
                    score += 0.2
            if score > 0:
                scored.append((s, min(score, 1.0)))
        scored.sort(key=lambda x: -x[1])
        return scored

# 全局技能注册表
SKILLS = SkillRegistry()

# ══════════════════════════════════════════════════════════
# 数据模型
# ══════════════════════════════════════════════════════════

@dataclass
class Task:
    id: str
    title: str
    description: str
    status: str              # pending | in_progress | review | rework | completed | failed
    assigned_to: str | None  # worker name
    skill_name: str = ''     # 推荐技能
    audit_score: int = 0
    audit_feedback: str = ''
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
    def send(self, from_agent: str, to_agent: str, content: str,
             msg_type: str = 'message', task_id: str = ''):
        msg = Message(
            msg_id=f'msg_{int(time.time()*1000)}_{random.randint(0,9999):04d}',
            msg_type=msg_type, from_agent=from_agent, to_agent=to_agent,
            content=content, task_id=task_id, ts=time.time()
        )
        inbox = MAILBOX_DIR / f'{to_agent}.jsonl'
        with open(inbox, 'a') as f:
            f.write(json.dumps(asdict(msg)) + '\n')

    def read_inbox(self, agent: str) -> list[dict]:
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

def _task_path(task_id: str) -> Path:
    return TASKS_DIR / f'{task_id}.json'

def save_task(task: Task):
    _task_path(task.id).write_text(json.dumps(asdict(task), indent=2, default=str))

def load_task(task_id: str) -> Task:
    return Task(**json.loads(_task_path(task_id).read_text()))

def list_tasks(status: str = '') -> list[Task]:
    tasks = []
    for p in sorted(TASKS_DIR.glob('*.json')):
        t = Task(**json.loads(p.read_text()))
        if not status or t.status == status:
            tasks.append(t)
    return tasks

def create_task(title: str, description: str, skill_name: str = '') -> Task:
    task = Task(
        id=f'task_{int(time.time())}_{random.randint(0,9999):04d}',
        title=title, description=description,
        status='pending', assigned_to=None,
        skill_name=skill_name,
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat()
    )
    save_task(task)
    return task

# ══════════════════════════════════════════════════════════
# LLM 调用
# ══════════════════════════════════════════════════════════

def llm(prompt: str, system: str = '', model: str = _MODEL) -> str:
    msgs = []
    if system:
        msgs.append({'role': 'system', 'content': system})
    msgs.append({'role': 'user', 'content': prompt})
    req = json.dumps({'model': model, 'messages': msgs, 'temperature': 0.15, 'max_tokens': 4096})
    for m in [model, 'deepseek-v4-flash']:
        try:
            r = subprocess.run(['minis-model-use', 'run', '--model', m],
                              input=req.encode(), capture_output=True, text=True, timeout=120)
            out = r.stdout.strip()
            if out and len(out) > 10:
                return out
        except:
            time.sleep(1)
    return 'LLM_ERROR: no response'

# ══════════════════════════════════════════════════════════
# 工具
# ══════════════════════════════════════════════════════════

def run_bash(command: str, cwd: str = '') -> str:
    try:
        cwd = cwd or str(CYCLE)
        r = subprocess.run(command, shell=True, cwd=cwd,
                          capture_output=True, text=True, timeout=120)
        out = (r.stdout + r.stderr).strip()
        return out[:50000] if out else '(no output)'
    except subprocess.TimeoutExpired:
        return 'Error: Timeout (120s)'

def run_read(path: str) -> str:
    try:
        p = Path(path)
        if not p.is_absolute():
            p = CYCLE / p
        return p.read_text()
    except Exception as e:
        return f'Error: {e}'

def run_write(path: str, content: str) -> str:
    try:
        p = Path(path)
        if not p.is_absolute():
            p = CYCLE / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f'Wrote {len(content)} bytes to {path}'
    except Exception as e:
        return f'Error: {e}'

def run_edit(path: str, old_text: str, new_text: str) -> str:
    try:
        p = Path(path)
        if not p.is_absolute():
            p = CYCLE / p
        text = p.read_text()
        if old_text not in text:
            return f'Error: text not found'
        p.write_text(text.replace(old_text, new_text, 1))
        return f'Edited {path}'
    except Exception as e:
        return f'Error: {e}'

def run_glob(pattern: str) -> str:
    import glob as g
    try:
        results = []
        for match in g.glob(pattern, root_dir=str(CYCLE)):
            results.append(match)
        return '\n'.join(results) if results else '(no matches)'
    except Exception as e:
        return f'Error: {e}'

def _run_cmd(cmd: list, timeout: int = 60, cwd: str = None) -> tuple:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, '', 'TIMEOUT'

# ── 审计 ──

def audit_code(target_dir: str = '') -> dict:
    if not target_dir:
        target_dir = str(CYCLE)
    issues = []
    code, out, err = _run_cmd(['ruff', 'check', target_dir], 30)
    if code != 0:
        lines = [l for l in out.splitlines() if ':' in l and l.strip() and str(Path(target)) in l]
        if lines:
            issues.append({'checker': 'ruff', 'count': len(lines), 'detail': '风格问题'})
    code, out, err = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60, str(CYCLE))
    summary = ''
    for l in (out + err).splitlines():
        if 'Ran ' in l and 'test' in l: summary = l.strip()
    if code != 0:
        issues.append({'checker': 'test', 'count': 1, 'detail': summary or '测试失败'})
    if _run_cmd(['which', 'bandit'], 5)[0] == 0:
        code, out, err = _run_cmd(['bandit', '-r', str(CYCLE / 'omni.py'), '-f', 'json', '--quiet'], 30)
        if code == 0:
            try:
                data = json.loads(out)
                sev = [i for i in data.get('results', []) if i.get('issue_severity') in ('HIGH', 'MEDIUM')]
                if sev:
                    issues.append({'checker': 'bandit', 'count': len(sev), 'detail': '安全漏洞'})
            except: pass
    total_checks = 4
    passed = total_checks - len(issues)
    base_score = int((passed / total_checks) * 100)
    penalty = 0
    for i in issues:
        if i['checker'] == 'test': penalty += 30
        elif i['checker'] == 'bandit': penalty += 20
        elif i['checker'] == 'ruff': penalty += min(i['count'] * 2, 15)
    score = max(0, base_score - penalty)
    return {'score': score, 'issues': issues, 'passed': passed}

# ══════════════════════════════════════════════════════════
# Skill Worker — 按技能工作流执行
# ══════════════════════════════════════════════════════════

def worker_loop(worker_name: str, role_desc: str):
    """Worker 线程循环 — 加载技能工作流执行"""
    # 预加载技能目录到 system prompt
    skills_list = SKILLS.list_skills()
    skills_catalog = '\n'.join(
        f'- {s.name}: {s.description}' for s in skills_list[:30]
    )

    system = (
        f"你是 {worker_name}，角色: {role_desc}\n"
        f"项目目录: {CYCLE}\n\n"
        f"## 可用技能\n{skills_catalog}\n\n"
        f"## 工作流程\n"
        f"1. 认领任务后，查看任务推荐的 skill\n"
        f"2. 如果推荐了技能，加载并遵循该技能的工作流\n"
        f"3. 执行任务、编写代码\n"
        f"4. 完成后自查 (ruff check + unittest)\n"
        f"5. 自查通过后提交审计\n"
        f"6. 如果被退回，根据反馈修复后重新提交\n\n"
        f"## 规则\n"
        f"- 发现问题自己修复，不推给别人\n"
        f"- 提交前必须自查\n"
        f"- 被退回后先改再重新提交\n"
        f"- 修复有困难及时向主脑汇报"
    )

    messages = [{'role': 'user', 'content': f'{worker_name} 已就绪，等待任务...'}]

    for cycle in range(50):
        inbox = BUS.read_inbox(worker_name)
        if inbox:
            for msg in inbox:
                messages.append({'role': 'user', 'content': f'[收件箱] {msg["content"]}'})

        my_tasks = [t for t in list_tasks('in_progress') if t.assigned_to == worker_name]
        current_task = my_tasks[0] if my_tasks else None

        if current_task:
            task = current_task
            skill_instruction = ''
            if task.skill_name:
                skill = SKILLS.get(task.skill_name)
                if skill:
                    skill_instruction = f'\n\n## 推荐工作流: {task.skill_name}\n{skill.content[:3000]}'
                    print(f'  [{worker_name}] 📖 加载技能: {task.skill_name}')

            prompt = (
                f'当前任务: {task.title}\n'
                f'描述: {task.description}\n'
                f'{skill_instruction}\n\n'
                f'请继续工作并完成任务。完成后先自查 (ruff check + unittest)，然后提交审计。'
            )
            messages.append({'role': 'user', 'content': prompt})
            resp = llm('\n\n'.join([m['content'] for m in messages[-10:]]), system)
            print(f'  [{worker_name}] 🤖 {resp[:200]}')

            if '提交审计' in resp or '完成' in resp:
                audit_result = audit_code()
                task.audit_score = audit_result['score']
                task.result_summary = resp[:500]
                task.updated_at = datetime.now().isoformat()
                BUS.send(worker_name, 'orchestrator',
                         f'任务 {task.id} 提交审计\n得分: {audit_result["score"]}\n摘要: {resp[:300]}',
                         'submission', task.id)
                task.status = 'review'
                save_task(task)
                print(f'  [{worker_name}] 📤 提交审计 (得分: {audit_result["score"]})')
        else:
            pending = list_tasks('pending')
            rework = list_tasks('rework')
            claimable = pending + rework
            if claimable:
                task = claimable[0]
                task.status = 'in_progress'
                task.assigned_to = worker_name
                task.updated_at = datetime.now().isoformat()
                save_task(task)
                msg = f'认领任务 {task.id}: {task.title}'
                if task.skill_name:
                    msg += f' [技能: {task.skill_name}]'
                BUS.send(worker_name, 'orchestrator', msg, 'progress', task.id)
                messages.append({'role': 'user', 'content': f'新任务: {task.title}\n{task.description}'})
                print(f'  [{worker_name}] ✅ 认领: {task.title}' +
                      (f' [{task.skill_name}]' if task.skill_name else ''))
            else:
                time.sleep(2)
        time.sleep(1)

# ══════════════════════════════════════════════════════════
# Orchestrator (主脑) — 技能感知
# ══════════════════════════════════════════════════════════

def orchestrator_loop(goal: str, max_rounds: int = 20):
    print()
    print('═' * 56)
    print('  Team Orchestrator v2 — 技能驱动团队协作')
    print(f'  Goal: {goal}')
    print(f'  Max rounds: {max_rounds}')
    print(f'  Skills registered: {len(SKILLS.list_skills())}')
    print('═' * 56)

    # Phase 1: 规划 (主脑考虑技能匹配)
    print('\n  ── Phase 1: 任务规划 ──')

    # 列出可用技能摘要供 LLM 参考
    skill_summary = '\n'.join(
        f'- {s.name}: {s.description}' for s in SKILLS.list_skills()[:15]
    )

    plan_prompt = f"""目标: {goal}

项目目录: {CYCLE}

## 可用技能
{skill_summary}

请将目标拆解为 2-4 个可并行执行的子任务。每个子任务:
- title: 明确的标题
- description: 具体描述 (包含需要改动的文件、内容)
- skill: 匹配的可用技能名 (如果有合适的)

输出 JSON:
```json
[
  {{"title": "...", "description": "...", "skill": "..."}},
  ...
]
```
不要写代码，只做规划。"""
    
    plan_resp = llm(plan_prompt, '技术主管。JSON 格式输出。不做代码编写。')
    print(f'  [规划] 📋 {plan_resp[:600]}')

    tasks = []
    try:
        json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', plan_resp, re.DOTALL)
        if json_match:
            tasks = json.loads(json_match.group(1))
        else:
            start = plan_resp.find('[')
            end = plan_resp.rfind(']') + 1
            if start >= 0 and end > start:
                tasks = json.loads(plan_resp[start:end])
    except Exception as e:
        print(f'  [规划] ⚠️ JSON 解析失败: {e}')
        tasks = [{'title': goal, 'description': goal, 'skill': ''}]

    task_objs = []
    for t in tasks:
        skill_name = t.get('skill', '')
        # 验证技能是否存在
        if skill_name and not SKILLS.get(skill_name):
            # 自动推荐
            recs = SKILLS.recommend(t['title'], t.get('description', ''))
            if recs:
                skill_name = recs[0][0].name
                print(f'  [推荐] 🎯 {t["title"]} → 技能: {skill_name} (匹配度 {recs[0][1]:.0%})')
            else:
                skill_name = ''
        task = create_task(t.get('title', '子任务'), t.get('description', ''), skill_name)
        task_objs.append(task)
        print(f'  [任务] 📌 {task.id}: {task.title}' +
              (f' [{skill_name}]' if skill_name else ''))

    total = len(task_objs)
    completed_count = 0
    failed_count = 0
    stalled_count = 0
    round_num = 0

    print(f'\n  ── Phase 2: 分派与执行 ──')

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
                print(f'\n  ── Round {round_num}: 审计 ──')
                task = load_task(task_id) if task_id and _task_path(task_id).exists() else None
                if task:
                    audit_result = audit_code()
                    score = audit_result['score']
                    issues = audit_result['issues']

                    print(f'  [审计] 📊 任务: {task.title}')
                    print(f'  [审计] 📊 得分: {score}/100')
                    for i in issues:
                        print(f'         ⚠️  {i["checker"]}: {i["count"]} 个问题')

                    if score >= 80 and not issues:
                        task.status = 'completed'
                        task.audit_score = score
                        task.audit_feedback = '✅ 通过'
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        BUS.send('orchestrator', msg.get('from_agent', ''),
                                 f'✅ 审计通过! 得分 {score}/100', 'audit_result', task_id)
                        completed_count += 1
                        print(f'  [审计] ✅ 通过!')
                    else:
                        task.rework_count += 1
                        if task.rework_count >= task.max_rework:
                            task.status = 'failed'
                            task.audit_score = score
                            task.audit_feedback = f'❌ 退回 {task.rework_count} 次仍不通过'
                            task.updated_at = datetime.now().isoformat()
                            save_task(task)
                            BUS.send('orchestrator', msg.get('from_agent', ''),
                                     f'❌ 退回 {task.rework_count} 次，任务终止', 'audit_result', task_id)
                            failed_count += 1
                            print(f'  [审计] ❌ 退回 {task.rework_count} 次，终止')
                        else:
                            task.status = 'rework'
                            task.audit_score = score
                            task.audit_feedback = f'得分 {score}，未达 80 分标准'
                            task.updated_at = datetime.now().isoformat()
                            save_task(task)
                            BUS.send('orchestrator', msg.get('from_agent', ''),
                                     f'🔄 退回重做 (第 {task.rework_count} 次)\n得分: {score}/100\n需修复: {", ".join(i["checker"] for i in issues)}',
                                     'audit_result', task_id)
                            stalled_count = 0
                            print(f'  [审计] 🔄 退回重做 (第 {task.rework_count} 次)')

            elif mt == 'progress':
                print(f'  [进度] 📈 {msg.get("from_agent","?")}: {content[:100]}')

        # 状态统计
        all_tasks = list_tasks()
        completed_count = len(list_tasks('completed'))
        failed_count = len(list_tasks('failed'))
        in_progress = len(list_tasks('in_progress'))
        in_review = len(list_tasks('review'))
        in_rework = len(list_tasks('rework'))
        pending = len(list_tasks('pending'))

        # 进度汇报 (每 3 轮)
        if round_num % 3 == 0 or completed_count + failed_count >= total:
            print(f'\n  ── Round {round_num}: 进度报告 ──')
            print(f'  总任务: {total}')
            print(f'  ✅ 完成: {completed_count}')
            print(f'  🔧 执行中: {in_progress}')
            print(f'  📋 审查中: {in_review}')
            print(f'  🔄 退回重做: {in_rework}')
            print(f'  ⏳ 待分派: {pending}')
            print(f'  ❌ 失败: {failed_count}')

        # 全部完成
        if completed_count + failed_count >= total:
            print(f'\n  ── Phase 3: 汇总 ──')
            print(f'  ✅ 完成: {completed_count}/{total}')
            print(f'  ❌ 失败: {failed_count}/{total}')

            report = f'# 团队执行报告\n\n## 目标\n{goal}\n\n## 技能目录\n'
            for s in SKILLS.list_skills()[:10]:
                report += f'- {s.name}: {s.description}\n'
            report += f'\n## 结果\n'
            for t in all_tasks:
                icon = {'completed': '✅', 'failed': '❌', 'rework': '🔄',
                        'review': '📋', 'in_progress': '🔧', 'pending': '⏳'}
                report += f'\n### {icon.get(t.status, "❓")} {t.title} ({t.status})\n'
                report += f'- 执行人: {t.assigned_to or "未分派"}\n'
                report += f'- 技能: {t.skill_name or "无"}\n'
                report += f'- 得分: {t.audit_score}/100\n'
                report += f'- 退回次数: {t.rework_count}\n'
                if t.audit_feedback:
                    report += f'- 反馈: {t.audit_feedback}\n'
                if t.result_summary:
                    report += f'- 摘要: {t.result_summary[:200]}\n'

            report_path = REPORTS_DIR / f'report_{int(time.time())}.md'
            report_path.write_text(report)
            print(f'\n  📄 报告: {report_path}')
            print(f'\n  ✅ 团队任务完成!')
            return

        # 停滞催促
        if not has_activity:
            stalled_count += 1
            if stalled_count >= 5:
                busy_workers = [t for t in list_tasks('in_progress') + list_tasks('rework')
                               if t.assigned_to]
                for t in busy_workers:
                    BUS.send('orchestrator', t.assigned_to,
                             f'⏰ 催促: 任务 {t.id} 进度如何?', 'command', t.id)
                if busy_workers:
                    print(f'  [催促] ⏰ 催促 {len(busy_workers)} 个 Worker')
                stalled_count = 0

        time.sleep(2)

    print(f'\n  ⚠️ 达到最大轮数 ({max_rounds})')
    print(f'  完成: {completed_count}/{total}, 失败: {failed_count}/{total}')

# ══════════════════════════════════════════════════════════
# CLI — 技能浏览 + 团队启动
# ══════════════════════════════════════════════════════════

def list_skills():
    """列出所有注册的技能"""
    print(f'\n已注册技能: {len(SKILLS.list_skills())}')
    by_category = {}
    for s in SKILLS.list_skills():
        cat = Path(s.source_dir).parent.name if Path(s.source_dir).parent.name != 'skills' else '通用'
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(s)
    for cat in sorted(by_category.keys()):
        print(f'\n  [{cat}]')
        for s in by_category[cat]:
            triggers_str = ''
            if s.triggers:
                triggers_str = f' [{", ".join(s.triggers[:3])}]'
            print(f'    {s.name:30s} {s.description[:60]}{triggers_str}')

def start_team(goal: str):
    """启动团队"""
    print(f'\n  注册技能: {len(SKILLS.list_skills())} 个')
    workers = [
        ('coder-a', '编码工程师: 按技能工作流编写和修改代码'),
        ('coder-b', '重构工程师: 按技能工作流重构和优化代码'),
    ]
    threads = []
    for name, role in workers:
        t = threading.Thread(target=worker_loop, args=(name, role), daemon=True)
        t.start()
        threads.append(t)
        print(f'  [启动] 🤖 {name}')
    time.sleep(1)
    orchestrator_loop(goal)
    print('\n  团队会话结束。')

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='Team Engine v2 — 技能驱动团队协作')
    p.add_argument('goal', nargs='?', default='', help='目标描述')
    p.add_argument('--rounds', type=int, default=20, help='最大轮数')
    p.add_argument('--skills', action='store_true', help='列出可用技能')
    a = p.parse_args()

    if a.skills:
        list_skills()
        raise SystemExit(0)
    if not a.goal:
        print('用法: team_engine.py <目标> [--rounds N] [--skills]')
        print('例:  team_engine.py "优化代码质量"')
        print('     team_engine.py --skills')
        raise SystemExit(0)

    start_team(a.goal)
