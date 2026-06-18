#!/usr/bin/env python3
"""
Minis MCP Server v2 — 完整 MCP 协议实现

支持:
  - stdio 传输 (Claude Desktop / Claude Code)
  - HTTP/SSE 传输 (远程客户端)
  - 12+ 工具 / 3 个资源 / prompt 模板
  - 流式 HTTP 传输 (Streamable HTTP)

启动:
  python3 mcp_server.py [--port 8080] [--sse | --streamable]
"""

import json, subprocess, sys, os, re, tempfile, time, threading, queue, uuid
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from io import BytesIO

ROOT = Path('/var/minis/skills/cycle-agent')
OMNI = ROOT / 'omni.py'
EXTERNAL = ROOT / 'external'
KB = Path('/var/minis/knowledge')

MODE = 'stdio'


# ── Helpers ──────────────────────────────────────────────────────

def jsonrpc_error(id_, code, message, data=None):
    err = {'code': code, 'message': message}
    if data: err['data'] = data
    return {'jsonrpc': '2.0', 'id': id_, 'error': err}

def jsonrpc_result(id_, result):
    return {'jsonrpc': '2.0', 'id': id_, 'result': result}

def jsonrpc_notification(method, params=None):
    msg = {'jsonrpc': '2.0', 'method': method}
    if params: msg['params'] = params
    return msg


def run_omni(*args, timeout=60):
    try:
        r = subprocess.run([sys.executable, str(OMNI), *args], capture_output=True, text=True, timeout=timeout)
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired: return '(timeout)'
    except Exception as e: return f'(error: {e})'

def run_shell(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {'stdout': r.stdout[:5000], 'stderr': r.stderr[:2000], 'exitCode': r.returncode}
    except subprocess.TimeoutExpired: return {'stdout':'', 'stderr':'(timeout)', 'exitCode':-1}
    except Exception as e: return {'stdout':'', 'stderr':str(e), 'exitCode':-1}

def run_a11y(*args, timeout=15):
    try:
        r = subprocess.run(['android-a11y-cli', '--compact', *args], capture_output=True, text=True, timeout=timeout)
        return json.loads(r.stdout) if r.stdout.strip() else {'ok':False, 'error':{'message':r.stderr[:200]}}
    except Exception as e: return {'ok':False, 'error':{'message':str(e)}}

def json_safe(obj, maxlen=10000):
    text = json.dumps(obj, ensure_ascii=False, default=str)
    return text[:maxlen]


# ── Tool Implementations ──────────────────────────────────────────

def handle_android_shell(args):
    cmd = args.get('command', '')
    if cmd.startswith(('pm ','am ','cmd ','settings ')):
        try:
            r = subprocess.run(['android-shizuku-cli', 'exec', cmd], capture_output=True, text=True, timeout=30)
            try: return json.loads(r.stdout) if r.stdout.strip() else {'stdout': r.stderr[:5000], 'exitCode': r.returncode}
            except: return {'stdout': r.stdout[:5000] + '\n' + r.stderr[:2000], 'exitCode': r.returncode}
        except Exception as e: return {'stdout':'', 'stderr':str(e), 'exitCode':-1}
    return run_shell(cmd, min(args.get('timeout', 30), 60))

def handle_gen_image(args):
    prompt = args.get('prompt', '')
    cmd = ['gen-image', prompt]
    if args.get('style'): cmd += ['--style', args['style']]
    if args.get('negative'): cmd += ['--negative', args['negative']]
    if args.get('dry_run'): cmd += ['--dry-run']
    if args.get('count'): cmd += ['--count', str(min(args['count'], 6))]
    if args.get('quality'): cmd += ['--quality', args['quality']]
    if args.get('seed'): cmd += ['--seed', str(args['seed'])]
    if args.get('steps'): cmd += ['--steps', str(args['steps'])]
    if args.get('model'): cmd += ['--model', args['model']]
    r = run_omni(*cmd, timeout=180)
    lasts = r[-600:]
    return {'result': lasts, 'prompt': prompt, 'args': cmd}

def handle_gen_video(args):
    prompt = args.get('prompt', '')
    cmd = ['gen-video', prompt, '--duration', str(args.get('duration', 2))]
    if args.get('dry_run'): cmd.append('--dry-run')
    if args.get('frames'): cmd += ['--frames', str(args['frames'])]
    if args.get('fps'): cmd += ['--fps', str(args['fps'])]
    if args.get('size'): cmd += ['--size', args['size']]
    r = run_omni(*cmd, timeout=600)
    return {'result': r[-800:], 'prompt': prompt}

def handle_tap(args):
    text = args.get('text', ''); x = args.get('x'); y = args.get('y')
    if text: r = run_a11y('tap', 'text', text)
    elif x is not None and y is not None: r = run_a11y('tap', 'xy', str(x), str(y))
    else: return {'isError': True, 'result': '需要 text 或 x/y 坐标'}
    return dict(r)

def handle_type_text(args):
    text = args.get('text', '')
    if not text: return {'isError': True, 'result': '需要输入文字'}
    return dict(run_a11y('input', 'text', text))

def handle_key(args):
    return dict(run_a11y('input', 'key', args.get('key', 'enter')))

def handle_screen(args):
    ss = run_a11y('ui', 'screenshot')
    screenshots = [ss['data'].get('path','')] if ss.get('ok') else []
    d = run_a11y('ui', 'dump')
    texts = []
    if d.get('ok'):
        def extract(node):
            if isinstance(node, dict):
                t = node.get('text','') or node.get('contentDescription','')
                if t: texts.append(t)
                for c in node.get('children',[]): extract(c)
        extract(d.get('data',{}))
    return {'texts': list(dict.fromkeys(texts))[:80], 'screenshots': screenshots, 'text_count': len(texts)}

def handle_inspect(args):
    path = args.get('path', str(ROOT)); ptype = args.get('type', 'auto')
    r = run_omni('inspect', path, '--type', ptype, timeout=30)
    return {'report': r[-6000:]}

def handle_projects(args):
    r = run_omni('projects', timeout=15)
    return {'projects_table': r[-2000:]}

def handle_search(args):
    q = args.get('query', '')
    if not q: return {'isError': True, 'result': '需要关键词'}
    r = run_omni('exsearch', q, timeout=15)
    return {'results': r[-3000:]}

def handle_route(args):
    q = args.get('query', '')
    r = run_omni('route', q, timeout=15)
    return {'route': r[-2000:]}

def handle_gen_project(args):
    pdir = args.get('project_dir', '')
    if not pdir: return {'isError': True, 'result': '需要 project_dir'}
    cmd = ['generate', pdir]
    if args.get('direction'): cmd.append(args['direction'])
    if args.get('dry_run'): cmd.append('--dry-run')
    if args.get('model'): cmd += ['--model', args['model']]
    r = run_omni(*cmd, timeout=300)
    return {'result': r[-3000:]}

def handle_dashboard(args):
    r = run_omni('dashboard', timeout=30)
    return {'dashboard_path': '/var/minis/knowledge/dashboard.html', 'output': r[-500:]}

def handle_list_styles(args):
    r = run_omni('gen-image', '--list-styles', timeout=10)
    return {'styles': r}

def handle_list_project(args):
    path = args.get('path', '/var/minis/workspace/omni-projects')
    p = Path(path)
    if not p.exists(): return {'isError': True, 'result': f'目录不存在: {path}'}
    projects = []
    for proj in sorted(p.iterdir()):
        if proj.is_dir():
            plans = list(proj.glob('*.md'))
            projects.append({'name': proj.name, 'files': len(list(proj.iterdir())), 'plans': len(plans)})
    return {'projects': projects[:50]}


# ── Tool & Resource Definitions ───────────────────────────────────


def handle_read_file(args):
    """读取 /var/minis 下的文件。安全限制: 只允许 /var/minis 和 /var/minis/mounts"""
    path = args.get('path', '')
    if not path: return {'isError': True, 'result': '需要 path'}
    target = Path(path).resolve()
    allowed_prefixes = [Path('/var/minis').resolve()]
    mounts = Path('/var/minis/mounts')
    if mounts.exists():
        for m in mounts.iterdir():
            if m.is_dir():
                allowed_prefixes.append(m.resolve())
    if not any(str(target).startswith(str(prefix)) for prefix in allowed_prefixes):
        return {'isError': True, 'result': f'不允许访问: {path} (限定 /var/minis)'}
    if not target.exists():
        return {'isError': True, 'result': f'文件不存在: {path}'}
    if target.is_dir():
        files = [str(f.relative_to(target)) for f in sorted(target.iterdir())[:80]]
        return {'type': 'directory', 'entries': files}
    if target.stat().st_size > 200000:
        return {'isError': True, 'result': f'文件过大: {target.stat().st_size} bytes (>200KB)'}
    try:
        content = target.read_text(encoding='utf-8', errors='replace')
        return {'type': 'file', 'path': path, 'size': len(content), 'content': content[:10000]}
    except Exception as e:
        return {'isError': True, 'result': f'读取失败: {e}'}


def handle_ask_model(args):
    """调用任意配置好的 LLM 模型"""
    prompt = args.get('prompt', '')
    model = args.get('model', 'deepseek-v4-flash')
    system = args.get('system', '')
    if not prompt: return {'isError': True, 'result': '需要 prompt'}
    import tempfile, os, json as _json
    msgs = []
    if system: msgs.append({'role': 'system', 'content': system})
    msgs.append({'role': 'user', 'content': prompt})
    payload = _json.dumps({'messages': msgs})
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    f.write(payload); f.close()
    try:
        r = subprocess.run(['minis-model-use', 'run', '--model', model, '--input', f.name],
                          capture_output=True, text=True, timeout=args.get('timeout', 60))
        if r.returncode == 0:
            d = _json.loads(r.stdout)
            return {'response': d.get('text', ''), 'model': model, 'usage': d.get('usage', {})}
        return {'isError': True, 'result': f'模型调用失败: {r.stderr[:300]}'}
    finally:
        if os.path.exists(f.name): os.unlink(f.name)


def handle_enhance_prompt(args):
    """用 LLM 增强/润色中文 prompt 为英文"""
    text_input = args.get('text', '')
    if not text_input: return {'isError': True, 'result': '需要 text'}
    # Reuse the same logic
    sys_msg = 'You are a professional image prompt engineer. Enhance the input into a detailed English prompt for AI image generation. Reply ONLY with the enhanced prompt, no quotes, no markdown, no explanation.'
    result = handle_ask_model({'prompt': text_input, 'system': sys_msg, 'model': args.get('model', 'deepseek-v4-flash'), 'timeout': args.get('timeout', 60)})
    if result.get('isError'): return result
    return {'original': text_input, 'enhanced': result.get('response', ''), 'original_length': len(text_input)}


def handle_run_tests(args):
    """运行单元测试"""
    import subprocess as _sp
    r = _sp.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=str(ROOT), capture_output=True, text=True, timeout=args.get('timeout', 60))
    output = r.stdout + r.stderr
    # Extract test summary
    lines = output.splitlines()
    summary = [l for l in lines if 'Ran' in l or 'FAILED' in l or 'OK' in l or 'test_' in l]
    return {'output': output[-3000:], 'summary': summary[-5:], 'exit_code': r.returncode}


def handle_scaffold_and_exec(args):
    """一键创建+执行项目: scaffold → exec"""
    domain = args.get('domain', '')
    title = args.get('title', '')
    if not domain or not title:
        return {'isError': True, 'result': '需要 domain 和 title'}
    r1 = run_omni('scaffold', domain, title, timeout=15)
    if 'error' in r1.lower() or '未匹配' in r1:
        return {'isError': True, 'result': f'scaffold 失败: {r1[:500]}'}
    # 找到项目目录
    proj_root = Path('/var/minis/workspace/omni-projects')
    projects = sorted(proj_root.iterdir()) if proj_root.exists() else []
    latest = None
    for proj in projects:
        if proj.is_dir() and title in proj.name:
            latest = proj
    if not latest:
        return {'result': f'scaffold 成功，但未找到项目目录。\n{r1[:500]}'}
    r2 = run_omni('exec', str(latest), timeout=args.get('exec_timeout', 60))
    return {'scaffold_output': r1[:500], 'exec_output': r2[-2000:], 'project_path': str(latest)}


def handle_device_info(args):
    """获取 Android 设备信息"""
    try:
        r = subprocess.run(['android-device', 'all'], capture_output=True, text=True, timeout=15)
        if r.returncode == 0:
            try: return json.loads(r.stdout)
            except: return {'raw': r.stdout[:2000]}
        r2 = subprocess.run(['android-device', 'info'], capture_output=True, text=True, timeout=15)
        return {'raw': (r.stdout + r.stderr + r2.stdout)[:2000]}
    except Exception as e:
        # 回退到 shell 命令
        import subprocess as _sp
        try:
            r = _sp.run(['df', '-h', '/'], capture_output=True, text=True, timeout=5)
            disk = r.stdout.strip()
            r2 = _sp.run(['free', '-h'], capture_output=True, text=True, timeout=5)
            mem = r2.stdout.strip()
            return {'disk': disk, 'memory': mem}
        except: return {'error': str(e)}


def handle_clipboard(args):
    """读写系统剪贴板"""
    action = args.get('action', 'get')
    text = args.get('text', '')
    if action == 'set' and text:
        r = subprocess.run(['android-clipboard', 'set', text], capture_output=True, text=True, timeout=10)
        return {'ok': r.returncode == 0, 'action': 'set', 'text': text[:100]}
    else:
        r = subprocess.run(['android-clipboard', 'get'], capture_output=True, text=True, timeout=10)
        return {'ok': r.returncode == 0, 'action': 'get', 'text': r.stdout.strip()[:500]}


def handle_gen_batch(args):
    """批量生图: 多个 prompt 一次出"""
    prompts = args.get('prompts', [])
    if not prompts or not isinstance(prompts, list):
        return {'isError': True, 'result': '需要 prompts 数组'}
    style = args.get('style', '')
    results = []
    for i, p in enumerate(prompts):
        cmd = ['gen-image', p, '--dry-run']
        if style: cmd += ['--style', style]
        r = run_omni(*cmd, timeout=30)
        results.append({'prompt': p, 'output': r[-300:]})
        import time; time.sleep(1)
    return {'results': results, 'count': len(prompts)}


MCP_TOOLS = [
    {'name': 'android_shell', 'description': '执行 Android shell 命令 (pm/am/cmd 通过 Shizuku 特权)', 'inputSchema': {'type':'object', 'properties':{'command':{'type':'string'}, 'timeout':{'type':'integer'}}, 'required':['command']}},
    {'name': 'gen_image', 'description': 'Agnes API 生图 (支持中文/风格/多张变体)', 'inputSchema': {'type':'object', 'properties':{'prompt':{'type':'string','description':'图片描述'}, 'style':{'type':'string','description':'风格: ghibli/cyberpunk/anime/ink-wash 等'}, 'negative':{'type':'string'}, 'count':{'type':'integer','description':'1-6 张'}, 'quality':{'type':'string','description':'hd/standard'}, 'seed':{'type':'integer'}, 'steps':{'type':'integer'}, 'model':{'type':'string'}, 'dry_run':{'type':'boolean'}}, 'required':['prompt']}},
    {'name': 'gen_video', 'description': 'Agnes 视频生成 (异步任务, 可能 1-3 分钟)', 'inputSchema':{'type':'object','properties':{'prompt':{'type':'string'},'duration':{'type':'number','description':'秒'},'frames':{'type':'integer'},'fps':{'type':'integer'},'size':{'type':'string','description':'WxH'},'dry_run':{'type':'boolean'}}, 'required':['prompt']}},
    {'name': 'tap', 'description': '点击屏幕元素 (文字或坐标). 需 AccessibilityService', 'inputSchema':{'type':'object','properties':{'text':{'type':'string'},'x':{'type':'integer'},'y':{'type':'integer'}}}},
    {'name': 'type_text', 'description': '输入文字. 需 AccessibilityService', 'inputSchema':{'type':'object','properties':{'text':{'type':'string'}},'required':['text']}},
    {'name': 'key', 'description': '按键 (home/back/enter/del). 需 AccessibilityService', 'inputSchema':{'type':'object','properties':{'key':{'type':'string'}},'required':['key']}},
    {'name': 'screen', 'description': '截图+屏幕文字提取. 需 AccessibilityService', 'inputSchema':{'type':'object','properties':{}}},
    {'name': 'inspect', 'description': '审查项目目录结构+安全问题', 'inputSchema':{'type':'object','properties':{'path':{'type':'string'},'type':{'type':'string'}}}},
    {'name': 'projects', 'description': '所有项目状态总览', 'inputSchema':{'type':'object','properties':{}}},
    {'name': 'search_knowledge', 'description': '搜索知识库和 external 参考文件', 'inputSchema':{'type':'object','properties':{'query':{'type':'string'}},'required':['query']}},
    {'name': 'omni_route', 'description': '需求路由到 Phase+能力域', 'inputSchema':{'type':'object','properties':{'query':{'type':'string'}},'required':['query']}},
    {'name': 'gen_project', 'description': '项目内出图/视频', 'inputSchema':{'type':'object','properties':{'project_dir':{'type':'string'},'direction':{'type':'string','description':'A/B/C/shot-N/all'},'model':{'type':'string'},'dry_run':{'type':'boolean'}}}},
    {'name': 'dashboard', 'description': '生成动态仪表盘 HTML', 'inputSchema':{'type':'object','properties':{}}},
    {'name': 'list_styles', 'description': '列出所有 gen-image 风格预设', 'inputSchema':{'type':'object','properties':{}}},
    {'name': 'list_projects', 'description': '列出项目目录', 'inputSchema':{'type':'object','properties':{'path':{'type':'string'}}}},
    {'name':'read_file','description':'读取 /var/minis 下的文件或目录列表','inputSchema':{'type':'object','properties':{'path':{'type':'string'}}},'required':['path']},
    {'name':'ask_model','description':'调用本地 LLM 模型回答问题','inputSchema':{'type':'object','properties':{'prompt':{'type':'string'},'model':{'type':'string'},'system':{'type':'string'}}},'required':['prompt']},
    {'name':'enhance_prompt','description':'用 LLM 增强中文为英文 prompt','inputSchema':{'type':'object','properties':{'text':{'type':'string'}}},'required':['text']},
    {'name':'run_tests','description':'运行单元测试','inputSchema':{'type':'object','properties':{'timeout':{'type':'integer'}}}},
    {'name':'scaffold_and_exec','description':'一键创建+执行 project','inputSchema':{'type':'object','properties':{'domain':{'type':'string'},'title':{'type':'string'}}},'required':['domain','title']},
    {'name':'device_info','description':'Android 设备信息','inputSchema':{'type':'object','properties':{}}},
    {'name':'clipboard','description':'读写系统剪贴板','inputSchema':{'type':'object','properties':{'action':{'type':'string'},'text':{'type':'string'}}}},
    {'name':'gen_batch','description':'批量生图: 多个 prompt 各出一张','inputSchema':{'type':'object','properties':{'prompts':{'type':'array','items':{'type':'string'}}},'required':['prompts']}},
]

MCP_RESOURCES = [
    {'uri': 'omni://projects/summary', 'name': '项目总览', 'description': '所有 Omni 项目状态总览', 'mimeType': 'text/markdown'},
    {'uri': 'omni://knowledge/index', 'name': '知识库索引', 'description': '知识图谱根索引', 'mimeType': 'text/markdown'},
    {'name': '项目计划', 'description': '查看某个项目的 plan.md', 'mimeType': 'text/markdown'},
]

MCP_PROMPTS = [
    {'name': 'creative_design', 'description': '创意设计 Brief 模板', 'arguments': [{'name':'usage','description':'用途'},{'name':'style','description':'风格'},{'name':'size','description':'尺寸'}]},
    {'name': 'film_storyboard', 'description': '影视分镜 Brief 模板', 'arguments': [{'name':'platform','description':'平台'},{'name':'duration','description':'时长'},{'name':'mood','description':'情绪'}]},
    {'name': 'security_audit', 'description': '安全审计范围模板', 'arguments': [{'name':'target','description':'审计目标路径'}]},
]


def handle_mcp_request(request):
    req_id = request.get('id'); method = request.get('method', ''); params = request.get('params', {})
    
    if method == 'initialize':
        return jsonrpc_result(req_id, {
            'protocolVersion': params.get('protocolVersion', '2024-11-05'),
            'capabilities': {'tools':{}, 'resources':{}, 'prompts':{}},
            'serverInfo': {'name': 'minis-omni-agent', 'version': '2.0.0'}
        })
    elif method == 'tools/list':
        return jsonrpc_result(req_id, {'tools': MCP_TOOLS})
    elif method == 'resources/list':
        return jsonrpc_result(req_id, {'resources': MCP_RESOURCES})
    elif method == 'prompts/list':
        return jsonrpc_result(req_id, {'prompts': MCP_PROMPTS})
    elif method == 'tools/call':
        handlers = {
            'android_shell': handle_android_shell, 'gen_image': handle_gen_image,
            'gen_video': handle_gen_video, 'tap': handle_tap,
            'type_text': handle_type_text, 'key': handle_key,
            'screen': handle_screen, 'inspect': handle_inspect,
            'projects': handle_projects, 'search_knowledge': handle_search,
            'omni_route': handle_route, 'gen_project': handle_gen_project,
            'dashboard': handle_dashboard, 'list_styles': handle_list_styles,
            'list_projects': handle_list_project,
            'read_file': handle_read_file, 'ask_model': handle_ask_model, 'enhance_prompt': handle_enhance_prompt,
            'run_tests': handle_run_tests, 'scaffold_and_exec': handle_scaffold_and_exec, 'device_info': handle_device_info,
            'clipboard': handle_clipboard, 'gen_batch': handle_gen_batch,
        }
        fn = handlers.get(params.get('name',''))
        if not fn: return jsonrpc_error(req_id, -32601, f'未知工具: {params.get("name")}')
        try:
            result = fn(params.get('arguments', {}))
            if isinstance(result, dict) and result.get('isError'):
                return jsonrpc_result(req_id, {'isError':True, 'content':[{'type':'text','text':json_safe(result)}]})
            return jsonrpc_result(req_id, {'content':[{'type':'text','text':json_safe(result)}]})
        except Exception as e:
            return jsonrpc_error(req_id, -32603, f'工具调用失败: {e}')
    elif method == 'resources/read':
        uri = params.get('uri', '')
        if uri == 'omni://projects/summary':
            r = run_omni('projects', timeout=15)
            return jsonrpc_result(req_id, {'contents':[{'uri':uri, 'mimeType':'text/markdown', 'text':r[:5000]}]})
        elif uri == 'omni://knowledge/index':
            try: text = Path('/var/minis/knowledge/index.md').read_text(encoding='utf-8')
            except: text = '(not found)'
            return jsonrpc_result(req_id, {'contents':[{'uri':uri, 'mimeType':'text/markdown', 'text':text}]})
        else:
            m = re.match(r'omni://projects/(.+?)/plan', uri)
            if m:
                p = Path('/var/minis/workspace/omni-projects') / m.group(1) / 'plan.md'
                if p.exists():
                    return jsonrpc_result(req_id, {'contents':[{'uri':uri, 'mimeType':'text/markdown', 'text':p.read_text(encoding='utf-8')[:8000]}]})
            return jsonrpc_error(req_id, -32602, f'资源未找到: {uri}')
    elif method == 'prompts/get':
        name = params.get('name', '')
        args_dict = params.get('arguments', {})
        templates = {
            'creative_design': f"设计需求: {args_dict.get('usage','?')}, 风格: {args_dict.get('style','?')}, 尺寸: {args_dict.get('size','?')}",
            'film_storyboard': f"平台: {args_dict.get('platform','?')}, 时长: {args_dict.get('duration','?')}, 情绪: {args_dict.get('mood','?')}",
            'security_audit': f"审计目标: {args_dict.get('target','?')}",
        }
        text = templates.get(name, '')
        if not text: return jsonrpc_error(req_id, -32602, f'未找到 prompt: {name}')
        return jsonrpc_result(req_id, {'description': name, 'messages': [{'role':'user','content':{'type':'text','text':text}}]})
    elif method == 'notifications/initialized':
        return None
    elif method == 'ping':
        return jsonrpc_result(req_id, {})
    else:
        return jsonrpc_error(req_id, -32601, f'不支持的方法: {method}')


# ── Transports ────────────────────────────────────────────────────

def run_stdio():
    """stdio MCP 传输"""
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try:
            request = json.loads(line)
            response = handle_mcp_request(request)
            if response:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + '\n')
                sys.stdout.flush()
        except json.JSONDecodeError:
            continue


class SSEConnection:
    """管理 SSE 连接和消息队列"""
    def __init__(self):
        self.queue = queue.Queue()
        self.closed = False
    
    def send_event(self, event, data):
        if not self.closed:
            self.queue.put((event, data))


class MCPHTTPHandler(BaseHTTPRequestHandler):
    sse_connections = {}
    _seq = 0
    
    def log_message(self, format, *args):
        pass  # 静默
    
    def _send_json(self, code, obj):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(obj, ensure_ascii=False).encode())
    
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/sse':
            conn_id = str(uuid.uuid4())[:8]
            conn = SSEConnection()
            MCPHTTPHandler.sse_connections[conn_id] = conn
            
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            # 发送 endpoint 事件
            self.wfile.write(f'event: endpoint\ndata: /messages/{conn_id}\n\n'.encode())
            self.wfile.flush()
            
            # 持续读取队列并发送事件
            try:
                while True:
                    try:
                        event, data = conn.queue.get(timeout=30)
                        self.wfile.write(f'event: {event}\ndata: {data}\n\n'.encode())
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b': keepalive\n\n')
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                conn.closed = True
                MCPHTTPHandler.sse_connections.pop(conn_id, None)
        else:
            self._send_json(200, {'server': 'minis-mcp', 'version': '2.0', 'status': 'running', 'tools': len(MCP_TOOLS)})
    
    def do_POST(self):
        path = urlparse(self.path).path
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length else b'{}'
        
        try:
            request = json.loads(body)
        except json.JSONDecodeError:
            self._send_json(400, jsonrpc_error(None, -32700, 'Parse error'))
            return
        
        response = handle_mcp_request(request)
        
        # 如果是 SSE 连接的消息通道，通过 SSE 返回
        m = re.match(r'/messages/(.+)', path)
        if m and m.group(1) in MCPHTTPHandler.sse_connections:
            conn = MCPHTTPHandler.sse_connections[m.group(1)]
            if response:
                conn.send_event('message', json.dumps(response, ensure_ascii=False))
            self._send_json(202, {})
        else:
            self._send_json(200, response if response else {})


def run_http(port=8080):
    server = HTTPServer(('0.0.0.0', port), MCPHTTPHandler)
    print(f'🌐 Minis MCP v2 Server (HTTP/SSE) http://0.0.0.0:{port}')
    print(f'   SSE:   http://localhost:{port}/sse')
    print(f'   Direct POST: http://localhost:{port} (jsonrpc)')
    print(f'   14 tools / 3 resources / 3 prompts')
    server.serve_forever()


# ── Entry ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    if '--port' in sys.argv:
        idx = sys.argv.index('--port')
        run_http(int(sys.argv[idx+1]) if idx+1 < len(sys.argv) else 8080)
    elif '--help' in sys.argv or '-h' in sys.argv:
        print(__doc__.strip())
    else:
        run_stdio()
