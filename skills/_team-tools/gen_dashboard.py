#!/usr/bin/env python3
"""生成团队引擎数据面板（自包含 HTML）。

用法: python3 gen_dashboard.py
产出: /var/minis/workspace/dashboard.html  → 点开即用
"""
import json, datetime
from pathlib import Path

TEAM_DIR = Path('/var/minis/skills/cycle-agent/.team')
OUTPUT = Path('/var/minis/workspace/dashboard.html')

def collect():
    data = {'tasks': [], 'workers': [], 'mutations': [], 'reports': [], 'issues': [], 'generated': datetime.datetime.now().isoformat()}
    tasks_dir = TEAM_DIR / 'tasks'
    if tasks_dir.exists():
        for p in sorted(tasks_dir.glob('*.json')):
            try: data['tasks'].append(json.loads(p.read_text()))
            except: pass
    stats_path = TEAM_DIR / 'stats' / 'current.json'
    if stats_path.exists():
        try:
            stats = json.loads(stats_path.read_text())
            data['workers'] = stats.get('workers', [])
        except: pass
    mut_path = TEAM_DIR / 'mutation_log.json'
    if mut_path.exists():
        try: data['mutations'] = json.loads(mut_path.read_text())
        except: pass
    for sub in ['reports', 'audits']:
        d = TEAM_DIR / sub
        if d.exists():
            for p in sorted(d.glob('*.md'), reverse=True)[:20]:
                data['reports'].append({'name': p.name, 'type': sub, 'mtime': p.stat().st_mtime if p.exists() else 0})
    issues_dir = TEAM_DIR / 'issues'
    if issues_dir.exists():
        for p in sorted(issues_dir.glob('*.json'), reverse=True)[:10]:
            try: data['issues'].append({'task_id': p.stem, 'list': json.loads(p.read_text())})
            except: pass
    return data


def generate_html(data):
    js_data = json.dumps(data, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>📊 团队引擎面板</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f5f5f7;color:#1d1d1f;padding:14px;font-size:14px;line-height:1.5}}
h1{{font-size:20px;font-weight:700;margin-bottom:2px}}
.sub{{color:#86868b;font-size:12px;margin-bottom:12px}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-bottom:12px}}
.card{{background:#fff;border-radius:12px;padding:12px;box-shadow:0 1px 2px rgba(0,0,0,.06);margin-bottom:10px}}
.card h2{{font-size:12px;font-weight:600;color:#86868b;margin-bottom:6px}}
.stat{{text-align:center;padding:6px;border-radius:8px}}
.stat-num{{font-size:22px;font-weight:700}}
.stat-label{{font-size:11px;margin-top:1px}}
.row{{display:flex;align-items:center;padding:5px 0;border-bottom:1px solid #f0f0f2;font-size:12px}}
.row:last-child{{border:0}}
.tag{{display:inline-block;padding:1px 5px;border-radius:4px;font-size:10px;font-weight:600;white-space:nowrap}}
.mut{{font-size:11px;color:#555;padding:2px 0;display:flex;gap:4px;flex-wrap:wrap;align-items:center}}
.mut span{{font-family:monospace;background:#f5f5f7;padding:1px 3px;border-radius:3px}}
</style>
</head>
<body>
<h1>📊 团队引擎面板</h1>
<div class="sub" id="meta">生成于 <span id="genTime"></span> • <span id="taskCount">0</span> 个任务</div>
<div class="grid" id="statGrid"></div>
<div class="card"><h2>👷 Worker 状态</h2><div id="workerList"></div></div>
<div class="card"><h2>📋 任务列表</h2><div id="taskList" style="max-height:400px;overflow-y:auto"></div></div>
<div class="card"><h2>📝 写入审计</h2><div id="mutations" style="max-height:180px;overflow-y:auto"></div></div>
<div class="card"><h2>📄 最近报告</h2><div id="reports"></div></div>
<script>
var DATA = {js_data};
function render(){{
  var d=DATA,t=d.tasks||[],w=d.workers||[],m=d.mutations||[],r=d.reports||[];
  document.getElementById('genTime').textContent=d.generated?d.generated.slice(0,16):'?';
  document.getElementById('taskCount').textContent=t.length;
  var colors={{pending:'#8e8e93','in_progress':'#007aff',review:'#ff9500',rework:'#ff9500',completed:'#34c759',failed:'#ff3b30'}};
  var labels={{pending:'待办','in_progress':'执行',review:'审核',rework:'重做',completed:'完成',failed:'失败'}};
  var counts={{}};
  t.forEach(function(x){{counts[x.status]=1+(counts[x.status]||0)}});
  document.getElementById('statGrid').innerHTML=Object.keys(labels).map(function(k){{
    var n=counts[k]||0,c=colors[k]||'#8e8e93';
    return '<div class=stat style="background:'+c+'15"><div class=stat-num style=color:'+c+'>'+n+'</div><div class=stat-label style=color:'+c+'>'+labels[k]+'</div></div>';
  }}).join('');
  document.getElementById('workerList').innerHTML=w.length?w.map(function(w){{
    var cs={{completed:'#34c759',submitted:'#ff9500',active:'#007aff',failed:'#ff3b30',unknown:'#8e8e93'}};
    return '<div class=row><strong>'+w.worker+'</strong><span style=color:#999;margin:0 4px>'+w.role+'</span><span style=font-size:11px;color:#666;flex:1>L:'+(w.llm_calls||0)+' 🔧'+(w.tool_calls||0)+'</span><span class=tag style="background:'+(cs[w.status]||'#8e8e93')+'15;color:'+(cs[w.status]||'#8e8e93')+'">'+(w.status||'?')+'</span></div>';
  }}).join(''):'<div class=row style=color:#999>暂无可用的 Worker</div>';
  document.getElementById('taskList').innerHTML=t.length?t.slice(-30).reverse().map(function(x){{
    var c=colors[x.status]||'#8e8e93';
    return '<div class=row><div style=flex:1><strong>'+x.title+'</strong><div style=font-size:11px;color:#999>'+x.role+' '+x.task_type+(x.assigned_to?' → '+x.assigned_to:'')+'</div></div><span class=tag style="background:'+c+'15;color:'+c+'">'+(labels[x.status]||x.status)+'</span></div>';
  }}).join(''):'<div class=row style=color:#999>暂无任务</div>';
  document.getElementById('mutations').innerHTML=m.length?m.slice(-15).reverse().map(function(x){{
    return '<div class=mut><span>'+(x.allowed===false?'🚫':'✏️')+'</span><span>'+x.worker+'</span>→<span>'+(x.file||'').split('/').pop()+'</span>'+(x.diff?'<span style=color:#555>+'+x.diff.additions+'/-'+x.diff.deletions+'</span>':'')+(x.reason?'<span style=color:#ff3b30;font-weight:500>'+x.reason+'</span>':'')+'<span style=margin-left:auto;color:#bbb>'+(x.ts?x.ts.slice(11,16):'')+'</span></div>';
  }}).join(''):'<div class=row style=color:#999>暂无审计记录</div>';
  document.getElementById('reports').innerHTML=r.length?r.slice(0,12).map(function(x){{
    return '<div class=row><span>'+x.name+'</span><span class=tag style=background:#e8e8ed>'+x.type+'</span></div>';
  }}).join(''):'<div class=row style=color:#999>暂无报告</div>';
}}
render();
</script>
</body>
</html>"""


if __name__ == '__main__':
    data = collect()
    html = generate_html(data)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html)
    print(f'✅ [面板](minis://workspace/dashboard.html)')
    print(f'   {len(data["tasks"])} 任务, {len(data["workers"])} Worker, {len(data["mutations"])} 审计记录')
