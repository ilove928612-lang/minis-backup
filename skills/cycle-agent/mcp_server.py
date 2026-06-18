#!/usr/bin/env python3
"""
Minis MCP Server — 轻量级 Model Context Protocol 实现

将 Minis 的 Android 工具和 Omni-Agent 能力暴露为 MCP 工具，
可通过 stdio 或 HTTP/SSE 被任何 MCP 客户端 (Claude Desktop、Claude Code 等) 发现和调用。

启动方式:
  1. stdio 模式 (用于 Claude Desktop / Claude Code)
     uvx /path/to/mcp_server.py
     或在 Claude Code 中: claude mcp add --transport stdio ...
  
  2. HTTP/SSE 模式 (独立服务)
     python3 mcp_server.py --port 8080

支持的工具:
  - android_shell: 执行 Android shell 命令 (需 Shizuku)
  - gen_image: 生成图片 (Agnes API)
  - gen_video: 生成短视频 (Agnes API)
  - tap/text/key: Android 界面操作 (需 AccessibilityService)
  - screen: 截图 + 屏幕结构
  - inspect: 代码审查
  - projects: 项目总览
  - search_knowledge: 知识库搜索
  - omni_route: 需求路由
  - gen_project: 项目出图
"""

import json, subprocess, sys, os, re, tempfile, time, threading
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

ROOT = Path('/var/minis/skills/cycle-agent')
OMNI = ROOT / 'omni.py'


# ── JSON-RPC helpers ──────────────────────────────────────────────

def jsonrpc_error(id_, code, message):
    return {'jsonrpc': '2.0', 'id': id_, 'error': {'code': code, 'message': message}}

def jsonrpc_result(id_, result):
    return {'jsonrpc': '2.0', 'id': id_, 'result': result}

def jsonrpc_notification(method, params=None):
    msg = {'jsonrpc': '2.0', 'method': method}
    if params is not None:
        msg['params'] = params
    return msg


# ── Tool implementations ──────────────────────────────────────────

TOOL_DEFINITIONS = []

def tool(name, description, input_schema):
    """注册工具定义"""
    TOOL_DEFINITIONS.append({
        'name': name,
        'description': description,
        'inputSchema': {'type': 'object', 'properties': input_schema, 'required': list(input_schema.keys())}
    })
    def decorator(fn):
        return fn
    return decorator


def run_omni(*args, timeout=60):
    """调用 omni.py"""
    try:
        r = subprocess.run([sys.executable, str(OMNI), *args], capture_output=True, text=True, timeout=timeout)
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return '(timeout)'
    except Exception as e:
        return f'(error: {e})'


def run_shell(cmd, timeout=30):
    """执行 shell 命令"""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {'stdout': r.stdout[:5000], 'stderr': r.stderr[:2000], 'exitCode': r.returncode}
    except subprocess.TimeoutExpired:
        return {'stdout': '', 'stderr': '(timeout)', 'exitCode': -1}
    except Exception as e:
        return {'stdout': '', 'stderr': str(e), 'exitCode': -1}


def run_a11y(*args, timeout=15):
    """调用 android-a11y-cli"""
    try:
        r = subprocess.run(['android-a11y-cli', '--compact', *args], capture_output=True, text=True, timeout=timeout)
        return json.loads(r.stdout) if r.stdout.strip() else {'ok': False, 'error': {'message': r.stderr[:200]}}
    except Exception as e:
        return {'ok': False, 'error': {'message': str(e)}}


def run_shizuku(*args, timeout=15):
    """调用 android-shizuku-cli"""
    try:
        r = subprocess.run(['android-shizuku-cli', *args], capture_output=True, text=True, timeout=timeout)
        return json.loads(r.stdout) if r.stdout.strip() else {'ok': False, 'error': {'message': r.stderr[:200]}}
    except Exception as e:
        return {'ok': False, 'error': {'message': str(e)}}


# ── Tool Implementations ──────────────────────────────────────────

def handle_tool_call(name, arguments):
    handlers = {
        'android_shell': handle_android_shell,
        'gen_image': handle_gen_image,
        'gen_video': handle_gen_video,
        'tap': handle_tap,
        'type_text': handle_type_text,
        'key': handle_key,
        'screen': handle_screen,
        'inspect': handle_inspect,
        'projects': handle_projects,
        'search_knowledge': handle_search,
        'omni_route': handle_route,
        'gen_project': handle_gen_project,
    }
    handler = handlers.get(name)
    if not handler:
        return jsonrpc_error(None, -32601, f'Unknown tool: {name}')
    try:
        result = handler(arguments)
        if isinstance(result, dict) and 'isError' in result:
            return jsonrpc_result(None, result)
        return jsonrpc_result(None, {'content': [{'type': 'text', 'text': json.dumps(result, ensure_ascii=False)[:10000]}]})
    except Exception as e:
        return jsonrpc_error(None, -32603, str(e))


def handle_android_shell(args):
    cmd = args.get('command', '')
    if cmd.startswith('pm ') or cmd.startswith('am ') or cmd.startswith('cmd '):
        r = run_shizuku('exec', cmd)
        return r if isinstance(r, dict) and 'stdout' in r else {'stdout': str(r)[:5000], 'exitCode': 0}
    timeout = min(args.get('timeout', 30), 60)
    return run_shell(cmd, timeout)


def handle_gen_image(args):
    prompt = args.get('prompt', '')
    dry_run = args.get('dry_run', False)
    extra = ''
    style = args.get('style', '')
    if style:
        extra += f' --style {style}'
    neg = args.get('negative', '')
    if neg:
        extra += f' --negative "{neg}"'
    if dry_run:
        extra += ' --dry-run'
    count = args.get('count', 1)
    r = run_omni('gen-image', prompt + extra, timeout=180)
    return {'result': r[:5000], 'dry_run': dry_run, 'count': count}


def handle_gen_video(args):
    prompt = args.get('prompt', '')
    duration = args.get('duration', 2)
    dry_run = args.get('dry_run', True)
    r = run_omni('gen-video', prompt, f'--duration', str(duration), '--dry-run' if dry_run else '', timeout=300)
    return {'result': r[:3000], 'prompt': prompt, 'duration': duration}


def handle_tap(args):
    text = args.get('text', '')
    x = args.get('x')
    y = args.get('y')
    if text:
        r = run_a11y('tap', 'text', text)
    elif x is not None and y is not None:
        r = run_a11y('tap', 'xy', str(x), str(y))
    else:
        return {'isError': True, 'result': 'Provide text or x,y coordinates'}
    return dict(r)


def handle_type_text(args):
    text = args.get('text', '')
    if not text:
        return {'isError': True, 'result': 'Provide text to type'}
    r = run_a11y('input', 'text', text)
    return dict(r)


def handle_key(args):
    key = args.get('key', 'enter')
    r = run_a11y('input', 'key', key)
    return dict(r)


def handle_screen(args):
    r = run_a11y('ui', 'screenshot')
    screenshots = []
    if r.get('ok'):
        screenshots.append(r['data'].get('path', ''))
    d = run_a11y('ui', 'dump')
    texts = []
    if d.get('ok'):
        def extract(node):
            t = node.get('text', '') or node.get('contentDescription', '')
            if t:
                texts.append(t)
            for c in node.get('children', []):
                extract(c)
        data = d.get('data', {})
        if isinstance(data, dict):
            extract(data)
    return {'texts': texts[:60], 'screenshots': screenshots, 'text_count': len(texts)}


def handle_inspect(args):
    path = args.get('path', '/var/minis/skills/cycle-agent')
    ptype = args.get('type', 'auto')
    r = run_omni('inspect', path, '--type', ptype, timeout=30)
    return {'report': r[:8000]}


def handle_projects(args):
    r = run_omni('projects', timeout=15)
    return {'projects': r[:5000]}


def handle_search(args):
    query = args.get('query', '')
    if not query:
        return {'isError': True, 'result': 'Provide query'}
    r = run_omni('exsearch', query, timeout=15)
    return {'results': r[:5000]}


def handle_route(args):
    query = args.get('query', '')
    r = run_omni('route', query, timeout=15)
    return {'route': r[:3000]}


def handle_gen_project(args):
    pdir = args.get('project_dir', '')
    direction = args.get('direction', '')
    dry_run = args.get('dry_run', False)
    if not pdir:
        return {'isError': True, 'result': 'Provide project_dir'}
    extra = ' --dry-run' if dry_run else ''
    cmd = ['generate', pdir, direction, args, '--dry-run' if dry_run else '']
    cmd = ['generate', pdir, direction] if direction else ['generate', pdir]
    if dry_run:
        cmd.append('--dry-run')
    r = run_omni(*cmd, timeout=180)
    return {'result': r[:5000]}


# ── MCP Protocol Engine ──────────────────────────────────────────

MCP_TOOLS = [
    {
        'name': 'android_shell',
        'description': '执行 Android shell 命令 (支持 pm/am/cmd 通过 Shizuku 特权执行)',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'command': {'type': 'string', 'description': '要执行的命令'},
                'timeout': {'type': 'integer', 'description': '超时秒数 (默认 30, 最大 60)'}
            },
            'required': ['command']
        }
    },
    {
        'name': 'gen_image',
        'description': '使用 Agnes API 生成图片 (支持中文、风格、多张变体)',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'prompt': {'type': 'string', 'description': '图片描述 (中文或英文)'},
                'style': {'type': 'string', 'description': '风格 (ghibli/cyberpunk/anime/ink-wash 等)'},
                'negative': {'type': 'string', 'description': '不希望出现的内容'},
                'count': {'type': 'integer', 'description': '生成张数 (1-6)'},
                'dry_run': {'type': 'boolean', 'description': '只看 prompt 不调用 API'}
            },
            'required': ['prompt']
        }
    },
    {
        'name': 'gen_video',
        'description': '使用 Agnes API 生成短视频 (异步任务)',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'prompt': {'type': 'string', 'description': '视频描述'},
                'duration': {'type': 'number', 'description': '时长 (秒)'},
                'dry_run': {'type': 'boolean', 'description': '只看 prompt 不调用 API'}
            },
            'required': ['prompt']
        }
    },
    {
        'name': 'tap',
        'description': '点击屏幕元素 (文字或坐标). 需要 Android AccessibilityService',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'text': {'type': 'string', 'description': '要点击的文字 (与坐标二选一)'},
                'x': {'type': 'integer', 'description': 'X 坐标'},
                'y': {'type': 'integer', 'description': 'Y 坐标'}
            }
        }
    },
    {
        'name': 'type_text',
        'description': '输入文字. 需要 Android AccessibilityService',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'text': {'type': 'string', 'description': '要输入的文字'}
            },
            'required': ['text']
        }
    },
    {
        'name': 'key',
        'description': '模拟按键 (home/back/enter/del). 需要 Android AccessibilityService',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'key': {'type': 'string', 'description': '键名 (home/back/enter/del)'}
            },
            'required': ['key']
        }
    },
    {
        'name': 'screen',
        'description': '截取屏幕截图并获取屏幕上的文字. 需要 Android AccessibilityService',
        'inputSchema': {
            'type': 'object',
            'properties': {}
        }
    },
    {
        'name': 'inspect',
        'description': '审查项目目录结构、识别问题、给出修复建议',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'path': {'type': 'string', 'description': '项目路径'},
                'type': {'type': 'string', 'description': '项目类型 (python/web/generic/auto)'}
            }
        }
    },
    {
        'name': 'projects',
        'description': '查看所有 Omni Agent 项目状态总览',
        'inputSchema': {
            'type': 'object',
            'properties': {}
        }
    },
    {
        'name': 'search_knowledge',
        'description': '搜索知识库和 external 参考文件',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'query': {'type': 'string', 'description': '搜索关键词'}
            },
            'required': ['query']
        }
    },
    {
        'name': 'omni_route',
        'description': '路由用户需求到合适的 Phase 和能力域',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'query': {'type': 'string', 'description': '用户需求描述'}
            },
            'required': ['query']
        }
    },
    {
        'name': 'gen_project',
        'description': '项目内出图 (creative/film 项目)',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'project_dir': {'type': 'string', 'description': '项目目录'},
                'direction': {'type': 'string', 'description': '方向 (A/B/C 或 shot-1/shot-2/all)'},
                'dry_run': {'type': 'boolean', 'description': '只显示 prompt 不调用 API'}
            }
        }
    }
]


def handle_mcp_request(request):
    """处理单个 JSON-RPC 请求"""
    req_id = request.get('id')
    method = request.get('method', '')
    params = request.get('params', {})
    
    if method == 'initialize':
        protocol_version = params.get('protocolVersion', '2024-11-05')
        capabilities = {'tools': {}, 'resources': {}, 'prompts': {}}
        return jsonrpc_result(req_id, {
            'protocolVersion': protocol_version,
            'capabilities': capabilities,
            'serverInfo': {'name': 'minis-omni-agent', 'version': '1.0.0'}
        })
    
    elif method == 'tools/list':
        return jsonrpc_result(req_id, {'tools': MCP_TOOLS})
    
    elif method == 'tools/call':
        tool_name = params.get('name', '')
        arguments = params.get('arguments', {})
        return handle_tool_call(tool_name, arguments)
    
    elif method == 'notifications/initialized':
        return None  # no response needed
    
    elif method == 'ping':
        return jsonrpc_result(req_id, {})
    
    else:
        return jsonrpc_error(req_id, -32601, f'Method not found: {method}')


def run_stdio():
    """在 stdio 上运行 MCP 服务器 (用于 Claude Desktop / Claude Code)"""
    # 发送 initial 通知
    initialize_msg = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05', 'capabilities': {}, 'clientInfo': {'name': 'minis-stdio', 'version': '1.0'}}}
    # 读取客户端初始化
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_mcp_request(request)
            if response:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + '\n')
                sys.stdout.flush()
        except json.JSONDecodeError:
            continue


class MCPHTTPHandler(BaseHTTPRequestHandler):
    """HTTP/SSE 传输处理"""
    sse_clients = []
    
    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/sse':
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.end_headers()
            # 发送 endpoint
            self.wfile.write(f'event: endpoint\ndata: /messages\n\n'.encode())
            self.wfile.flush()
            MCPHTTPHandler.sse_clients.append(self.wfile)
            # 保持连接
            while True:
                time.sleep(30)
                try:
                    self.wfile.write(b':keepalive\n\n')
                    self.wfile.flush()
                except:
                    break
            MCPHTTPHandler.sse_clients.remove(self.wfile)
        elif path == '/messages':
            self.send_response(202)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{}')
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'not found'}).encode())
    
    def do_POST(self):
        path = urlparse(self.path).path
        if path == '/mcp' or path == '/messages':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length) if content_length else b'{}'
            try:
                request = json.loads(body)
                response = handle_mcp_request(request)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self.do_GET()


def run_http(port=8080):
    """启动 HTTP MCP 服务器 (SSE 传输)"""
    server = HTTPServer(('0.0.0.0', port), MCPHTTPHandler)
    print(f'🌐 Minis MCP Server (HTTP/SSE) running on http://0.0.0.0:{port}')
    print(f'   Connect via SSE: http://localhost:{port}/sse')
    print(f'   Or POST to:      http://localhost:{port}/mcp')
    server.serve_forever()


# ── Entry ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    if '--port' in sys.argv:
        idx = sys.argv.index('--port')
        port = int(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) else 8080
        run_http(port)
    elif '--help' in sys.argv or '-h' in sys.argv:
        print(__doc__.strip())
    else:
        run_stdio()
