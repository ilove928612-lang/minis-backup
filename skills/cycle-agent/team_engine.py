#!/usr/bin/env python3
"""
Team Engine — 多 Agent 团队协作引擎

架构:
  Orchestrator (主脑) — 只规划/分派/催促/审计/汇报
  Worker Agents      — 认领任务 → 执行 → 提交审计
  Auditor            — 评分 < 80? → 退回重做 → 直到通过

原则:
  1. 主脑绝不动手写代码
  2. 谁找问题谁解决 (Worker 自查自修)
  3. 审计 80 分及格线，不过关退回重做
  4. 反复审查直到通过或停滞

依赖: python3 (标准库)
"""

import subprocess, sys, json, os, time, random, re, threading
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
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
# 数据模型
# ══════════════════════════════════════════════════════════

@dataclass
class Task:
    id: str
    title: str
    description: str
    status: str              # pending | in_progress | review | rework | completed | failed
    assigned_to: str | None  # worker name
    audit_score: int = 0     # 0-100
    audit_feedback: str = '' # 审计反馈
    rework_count: int = 0    # 退回次数
    max_rework: int = 3      # 最大退回次数
    result_summary: str = '' # 执行结果摘要
    created_at: str = ''
    updated_at: str = ''

@dataclass
class Message:
    msg_id: str
    msg_type: str   # assignment | submission | audit_result | progress | report | command
    from_agent: str
    to_agent: str
    content: str
    task_id: str = ''
    ts: float = 0.0

# ══════════════════════════════════════════════════════════
# MessageBus — 文件收件箱
# ══════════════════════════════════════════════════════════

class MessageBus:
    """文件收件箱，每个 Agent 一个 .jsonl"""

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
        inbox.unlink()  # 消费式读取
        return msgs

BUS = MessageBus()

# ══════════════════════════════════════════════════════════
# Task 系统 — 任务板和持久化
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

def create_task(title: str, description: str) -> Task:
    task = Task(
        id=f'task_{int(time.time())}_{random.randint(0,9999):04d}',
        title=title, description=description,
        status='pending', assigned_to=None,
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat()
    )
    save_task(task)
    return task

# ══════════════════════════════════════════════════════════
# LLM 调用
# ══════════════════════════════════════════════════════════

def llm(prompt: str, system: str = '', model: str = _MODEL) -> str:
    """调用 LLM 返回文本"""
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
# 工具 (Worker 可用的基础能力)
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
            return f'Error: text not found in {path}'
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

# ── 审计检查 (Worker 自查 / Auditor 用) ──

def audit_code(target_dir: str = '') -> dict:
    """运行多维审计, 返回评分和问题列表"""
    if not target_dir:
        target_dir = str(CYCLE)
    target = Path(target_dir)
    
    issues = []
    
    # ruff
    code, out, err = _run_cmd(['ruff', 'check', target_dir], 30)
    if code != 0:
        lines = [l for l in out.splitlines() if ':' in l and l.strip() and str(target) in l]
        if lines:
            issues.append({'checker': 'ruff', 'count': len(lines), 'detail': '风格问题'})
    
    # tests
    code, out, err = _run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60, str(CYCLE))
    summary = ''
    for l in (out + err).splitlines():
        if 'Ran ' in l and 'test' in l: summary = l.strip()
    if code != 0:
        issues.append({'checker': 'test', 'count': 1, 'detail': summary or '测试失败'})
    
    # bandit
    if _run_cmd(['which', 'bandit'], 5)[0] == 0:
        code, out, err = _run_cmd(['bandit', '-r', str(CYCLE / 'omni.py'), '-f', 'json', '--quiet'], 30)
        if code == 0:
            try:
                data = json.loads(out)
                sev = [i for i in data.get('results', []) if i.get('issue_severity') in ('HIGH', 'MEDIUM')]
                if sev:
                    issues.append({'checker': 'bandit', 'count': len(sev), 'detail': '安全漏洞'})
            except: pass

    # 评分算法
    total_checks = 4  # ruff + test + bandit + style
    passed = total_checks - len(issues)
    base_score = int((passed / total_checks) * 100)
    
    # 每类问题的扣分
    penalty = 0
    for i in issues:
        if i['checker'] == 'test': penalty += 30
        elif i['checker'] == 'bandit': penalty += 20
        elif i['checker'] == 'ruff': penalty += min(i['count'] * 2, 15)
    score = max(0, base_score - penalty)
    
    return {'score': score, 'issues': issues, 'total_checks': total_checks, 'passed': passed}

def _run_cmd(cmd: list, timeout: int = 60, cwd: str = None) -> tuple:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, '', 'TIMEOUT'
    except FileNotFoundError:
        return -2, '', f'NOTFOUND:{cmd[0]}'

# ══════════════════════════════════════════════════════════
# Worker Agent — 执行者
#   认领任务 → 执行 → 自查 → 提交审计
#   被退回 → 修复 → 重新提交
# ══════════════════════════════════════════════════════════

def worker_loop(worker_name: str, role_desc: str, available_tools: list[str]):
    """Worker 线程循环"""
    system = (
        f"你是 {worker_name}，角色: {role_desc}\n"
        f"项目目录: {CYCLE}\n"
        f"可用工具: {', '.join(available_tools)}\n\n"
        f"工作流程:\n"
        f"1. 从任务板认领任务\n"
        f"2. 执行任务，需要写代码就写\n"
        f"3. 完成任务后先自查 (运行 ruff / unittest)\n"
        f"4. 自查通过后提交结果到审计\n"
        f"5. 如果被退回，根据反馈修复后重新提交\n"
        f"6. 向主脑汇报进度\n\n"
        f"规则:\n"
        f"- 发现问题自己修复，不推给别人\n"
        f"- 提交前必须自查\n"
        f"- 被退回后先改再重新提交\n"
        f"- 修复有困难及时向主脑汇报"
    )

    messages = [{'role': 'user', 'content': f'{worker_name} 已就绪，等待任务...'}]

    for cycle in range(50):  # 安全上限
        # 1. 检查收件箱
        inbox = BUS.read_inbox(worker_name)
        if inbox:
            for msg in inbox:
                messages.append({'role': 'user', 'content': f'[收件箱] {msg["content"]}'})

        # 2. 检查是否有分配的任务
        my_tasks = list_tasks('in_progress')
        my_tasks = [t for t in my_tasks if t.assigned_to == worker_name]

        pending = list_tasks('pending')
        
        # 3. 如果有任务在执行中，继续工作
        if my_tasks:
            task = my_tasks[0]
            # 让 LLM 继续执行任务
            prompt = f'当前任务: {task.title}\n描述: {task.description}\n\n请继续工作并完成任务。完成后先自查 (运行 ruff check 和 unittest)，然后提交审计。'
            messages.append({'role': 'user', 'content': prompt})
            
            resp = llm('\n\n'.join([m['content'] for m in messages[-10:]]), system)
            print(f'\n  [{worker_name}] 🤖 {resp[:200]}')
            
            # 检查是否完成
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
            # 4. 找未认领的任务
            pending_tasks = list_tasks('pending')
            if pending_tasks:
                task = pending_tasks[0]
                task.status = 'in_progress'
                task.assigned_to = worker_name
                task.updated_at = datetime.now().isoformat()
                save_task(task)
                BUS.send(worker_name, 'orchestrator',
                         f'认领任务 {task.id}: {task.title}', 'progress', task.id)
                messages.append({'role': 'user', 'content': f'新任务: {task.title}\n{task.description}'})
                print(f'\n  [{worker_name}] ✅ 认领任务: {task.title}')
            else:
                # 空闲等待
                time.sleep(2)

        time.sleep(1)

# ══════════════════════════════════════════════════════════
# Orchestrator (主脑) — 只规划/分派/催促/审计/汇报
#   绝不动手写代码
# ══════════════════════════════════════════════════════════

def orchestrator_loop(goal: str, max_rounds: int = 20):
    """主脑循环 — 只做管理，不写代码"""
    print()
    print('═' * 56)
    print('  Team Orchestrator — 多 Agent 团队协作')
    print(f'  Goal: {goal}')
    print(f'  Max rounds: {max_rounds}')
    print('═' * 56)

    # Phase 1: 规划 (主脑用 LLM 做规划)
    print('\n  ── Phase 1: 规划任务 ──')
    plan_prompt = f"""目标: {goal}

项目目录: {CYCLE}

请将这个目标拆解为 2-4 个可并行执行的子任务。每个子任务:
- 一个明确的标题
- 一段具体的描述 (包含需要改动的内容、目标)

输出 JSON 格式:
```json
[
  {{"title": "子任务1", "description": "..."}},
  {{"title": "子任务2", "description": "..."}}
]
```
不要写代码，只输出任务规划。"""
    
    plan_resp = llm(plan_prompt, '你是技术主管。输出 JSON 格式的任务规划。不做任何代码编写。')
    print(f'  [规划] 📋 {plan_resp[:500]}')

    # Parse tasks from LLM output
    tasks = []
    try:
        # 尝试从 ```json ``` 中提取
        import re
        json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', plan_resp, re.DOTALL)
        if json_match:
            tasks = json.loads(json_match.group(1))
        else:
            # 尝试直接解析
            start = plan_resp.find('[')
            end = plan_resp.rfind(']') + 1
            if start >= 0 and end > start:
                tasks = json.loads(plan_resp[start:end])
    except Exception as e:
        print(f'  [规划] ⚠️ JSON 解析失败: {e}')
        tasks = [{'title': goal, 'description': goal}]
    
    # 写入任务板
    task_objs = []
    for t in tasks:
        task = create_task(t.get('title', '子任务'), t.get('description', ''))
        task_objs.append(task)
        print(f'  [任务] 📌 {task.id}: {task.title}')
    
    print(f'\n  ── Phase 2: 分派与执行 ──')
    
    # Phase 2: 分派 + 监控
    round_num = 0
    completed_tasks = []
    stalled_count = 0
    
    while round_num < max_rounds:
        round_num += 1
        
        # 检查收件箱
        inbox = BUS.read_inbox('orchestrator')
        for msg in inbox:
            mt = msg.get('msg_type', '')
            content = msg.get('content', '')
            task_id = msg.get('task_id', '')
            
            if mt == 'submission':
                # 收到 Worker 提交 → 审计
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
                        # 通过
                        task.status = 'completed'
                        task.audit_score = score
                        task.audit_feedback = '通过'
                        task.updated_at = datetime.now().isoformat()
                        save_task(task)
                        completed_tasks.append(task)
                        BUS.send('orchestrator', msg.get('from_agent', ''),
                                 f'✅ 审计通过! 得分 {score}/100', 'audit_result', task_id)
                        print(f'  [审计] ✅ 通过!')
                    else:
                        # 退回
                        task.rework_count += 1
                        if task.rework_count >= task.max_rework:
                            task.status = 'failed'
                            task.audit_score = score
                            task.audit_feedback = f'退回 {task.rework_count} 次仍未通过，标记为失败'
                            task.updated_at = datetime.now().isoformat()
                            save_task(task)
                            BUS.send('orchestrator', msg.get('from_agent', ''),
                                     f'❌ 退回 {task.rework_count} 次，任务终止', 'audit_result', task_id)
                            print(f'  [审计] ❌ 退回 {task.rework_count} 次，终止')
                        else:
                            task.status = 'rework'
                            task.audit_score = score
                            task.audit_feedback = f'得分 {score}，未达 80 分标准'
                            task.updated_at = datetime.now().isoformat()
                            save_task(task)
                            BUS.send('orchestrator', msg.get('from_agent', ''),
                                     f'🔄 退回重做 (第 {task.rework_count} 次)\n得分: {score}/100\n需要修复: {", ".join(i["checker"] for i in issues)}',
                                     'audit_result', task_id)
                            stalled_count = 0
                            print(f'  [审计] 🔄 退回重做 (第 {task.rework_count} 次)')
                else:
                    print(f'  [审计] ⚠️ 任务 {task_id} 不存在')
            
            elif mt == 'progress':
                print(f'  [进度] 📈 {msg.get("from_agent","?")}: {content[:100]}')
        
        # 检查是否还有 pending 的任务需要分派
        pending_tasks = list_tasks('pending')
        rework_tasks = list_tasks('rework')
        
        if pending_tasks:
            print(f'  [等待] ⏳ {len(pending_tasks)} 个任务待分派...')
        
        # 检查完成度
        all_tasks = list_tasks()
        completed_count = len(list_tasks('completed'))
        failed_count = len(list_tasks('failed'))
        total = len(all_tasks)
        
        # 汇报进度
        if round_num % 3 == 0 or completed_count == total:
            in_progress = len(list_tasks('in_progress'))
            in_review = len(list_tasks('review'))
            in_rework = len(list_tasks('rework'))
            pending = len(list_tasks('pending'))
            print(f'\n  ── 进度报告 ──')
            print(f'  总任务: {total}')
            print(f'  ✅ 完成: {completed_count}')
            print(f'  🔄 执行中: {in_progress}')
            print(f'  📋 审查中: {in_review}')
            print(f'  🔧 退回重做: {in_rework}')
            print(f'  ⏳ 待分派: {pending}')
            print(f'  ❌ 失败: {failed_count}')
        
        # 全部完成或停滞
        if completed_count + failed_count >= total:
            print(f'\n  ── Phase 3: 汇总 ──')
            print(f'  ✅ 完成: {completed_count}/{total}')
            print(f'  ❌ 失败: {failed_count}/{total}')
            
            # 生成报告
            report = f'# 团队执行报告\n\n## 目标\n{goal}\n\n## 结果\n'
            for t in all_tasks:
                status_icon = {'completed': '✅', 'failed': '❌', 'rework': '🔄', 'review': '📋', 'in_progress': '🔧', 'pending': '⏳'}
                icon = status_icon.get(t.status, '❓')
                report += f'\n### {icon} {t.title} ({t.status})\n'
                report += f'- 执行人: {t.assigned_to or "未分派"}\n'
                report += f'- 得分: {t.audit_score}/100\n'
                report += f'- 退回次数: {t.rework_count}\n'
                if t.audit_feedback:
                    report += f'- 反馈: {t.audit_feedback}\n'
                if t.result_summary:
                    report += f'- 摘要: {t.result_summary[:200]}\n'
            
            report_path = REPORTS_DIR / f'report_{int(time.time())}.md'
            report_path.write_text(report)
            print(f'\n  📄 报告已保存: {report_path}')
            print(f'\n  ✅ 团队任务完成!')
            return
        
        # 停滞检测
        if not any(msg.get('msg_type') in ('submission', 'progress') for msg in inbox):
            stalled_count += 1
            if stalled_count >= 5:
                # 催促
                workers = list_tasks('in_progress') + list_tasks('rework')
                if workers:
                    for t in workers:
                        if t.assigned_to:
                            BUS.send('orchestrator', t.assigned_to,
                                     f'⏰ 催促: 任务 {t.id} 进度如何? 遇到困难请汇报。',
                                     'command', t.id)
                    print(f'  [催促] ⏰ 发送 {len(workers)} 个催促通知')
                stalled_count = 0
        
        time.sleep(2)
    
    print(f'\n  ⚠️ 达到最大轮数 ({max_rounds})，停止循环')
    print(f'  已完成: {len(list_tasks("completed"))}/{len(list_tasks())}')


# ══════════════════════════════════════════════════════════
# CLI 入口
# ══════════════════════════════════════════════════════════

def start_team(goal: str):
    """启动团队协作"""
    print(f'\n  启动团队...')
    
    # 启动 Worker 线程
    workers = [
        ('coder-a', '编码工程师: 负责编写和修改代码，实现功能'),
        ('coder-b', '重构工程师: 负责代码重构和优化'),
    ]
    
    threads = []
    for name, role in workers:
        t = threading.Thread(target=worker_loop, args=(name, role, ['bash', 'read', 'write', 'edit', 'glob']),
                           daemon=True)
        t.start()
        threads.append(t)
        print(f'  [启动] 🤖 {name}: {role[:30]}...')
    
    time.sleep(1)
    
    # 主脑运行
    orchestrator_loop(goal)
    
    print(f'\n  团队会话结束。')


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='Team Engine — 多 Agent 团队协作')
    p.add_argument('goal', nargs='?', default='', help='目标描述')
    p.add_argument('--rounds', type=int, default=20, help='最大轮数')
    a = p.parse_args()
    
    if not a.goal:
        print('用法: team_engine.py <目标> [--rounds N]')
        print('例:  team_engine.py "优化 omni.py 的代码质量，修复所有 lint 和测试问题"')
        print('     team_engine.py "添加一个新功能 gen-video"')
        raise SystemExit(0)
    
    start_team(a.goal)
