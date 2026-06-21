"""
Team Dashboard — 团队引擎实时面板（数据层）

启动: python3 team_dashboard.py [端口]
访问: http://localhost:8765
"""

import json
import socket
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

TEAM_DIR = Path(__file__).parent / '.team'
PORT = 8765


class DashboardHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/api/stats':
            self._json(self._load_stats())
        elif self.path == '/api/tasks':
            self._json(self._load_tasks())
        elif self.path == '/api/mutations':
            self._json(self._load_mutations())
        elif self.path == '/api/reports':
            self._json(self._load_reports())
        elif self.path == '/api/issues':
            self._json(self._load_issues())
        elif self.path == '/api/overview':
            self._json(self._overview())
        elif self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            import pathlib
            html = pathlib.Path(__file__).parent / 'team_dashboard_index.html'
            if html.exists():
                self.wfile.write(html.read_bytes())
            else:
                self.wfile.write(b'<h1>Dashboard</h1><p>Missing team_dashboard_index.html</p>')
        else:
            super().do_GET()

    def _json(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode('utf-8'))

    def _overview(self):
        tasks = self._load_tasks()
        stats = self._load_stats()
        return {
            'tasks': {
                'total': len(tasks),
                'pending': sum(1 for t in tasks if t.get('status') == 'pending'),
                'in_progress': sum(1 for t in tasks if t.get('status') == 'in_progress'),
                'review': sum(1 for t in tasks if t.get('status') == 'review'),
                'rework': sum(1 for t in tasks if t.get('status') == 'rework'),
                'completed': sum(1 for t in tasks if t.get('status') == 'completed'),
                'failed': sum(1 for t in tasks if t.get('status') == 'failed'),
            },
            'workers': stats.get('workers', []),
        }

    def _load_tasks(self):
        tasks_dir = TEAM_DIR / 'tasks'
        tasks = []
        if tasks_dir.exists():
            for p in sorted(tasks_dir.glob('*.json')):
                try:
                    tasks.append(json.loads(p.read_text()))
                except (json.JSONDecodeError, IOError):
                    pass
        return tasks

    def _load_stats(self):
        path = TEAM_DIR / 'stats' / 'current.json'
        if path.exists():
            try:
                return json.loads(path.read_text())
            except (json.JSONDecodeError, IOError):
                pass
        return {}

    def _load_mutations(self):
        path = TEAM_DIR / 'mutation_log.json'
        if path.exists():
            try:
                return json.loads(path.read_text())
            except (json.JSONDecodeError, IOError):
                pass
        return []

    def _load_reports(self):
        reports = []
        for sub in ['reports', 'audits']:
            d = TEAM_DIR / sub
            if d.exists():
                for p in sorted(d.glob('*.md'), reverse=True)[:20]:
                    reports.append({
                        'name': p.name,
                        'type': sub,
                        'path': str(p),
                        'mtime': p.stat().st_mtime if p.exists() else 0,
                    })
        return reports

    def _load_issues(self):
        issues = []
        d = TEAM_DIR / 'issues'
        if d.exists():
            for p in sorted(d.glob('*.json'), reverse=True):
                try:
                    issues.append({
                        'task_id': p.stem,
                        'issues': json.loads(p.read_text()),
                    })
                except (json.JSONDecodeError, IOError):
                    pass
        return issues


def find_free_port(start=8765):
    for port in range(start, start + 100):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(('', port))
            s.close()
            return port
        except OSError:
            continue
    return start


if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    port = find_free_port(port)
    server = HTTPServer(('', port), DashboardHandler)
    print(f'📊 Team Dashboard: http://localhost:{port}')
    print(f'   打开浏览器查看团队引擎实时状态')
    server.serve_forever()
