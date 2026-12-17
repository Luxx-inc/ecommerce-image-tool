#!/usr/bin/env python3
"""一键启动「图片识别上架小工具」：
  1. 在本机启动 HTTP 服务（默认 http://127.0.0.1:8399）
  2. 同一个服务里内置 AI 代理接口 /proxy（无需再单独跑 api_proxy.py）
  3. 自动打开浏览器进入工具页；工具页会自动探测并连接本代理

用法：
  python 启动上架工具.py            # 默认端口 8399
  python 启动上架工具.py 8400       # 指定端口
"""
import json
import sys
import os
import webbrowser
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "图片识别上架小工具.html")


class ToolHandler(SimpleHTTPRequestHandler):
    """静态服务工具页（以脚本所在目录为根）+ 内置 /proxy AI 代理。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    # ── 静态页面 ──
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            try:
                with open(HTML, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except FileNotFoundError:
                self._json(500, {"error": "找不到 图片识别上架小工具.html，请与脚本放在同一目录"})
            return
        if self.path == "/health":
            self._json(200, {"ok": True, "proxy": True})
            return
        super().do_GET()

    # ── AI 代理 ──
    def do_POST(self):
        if self.path == "/proxy":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            target = self.headers.get("X-Target-Url", "")
            auth = self.headers.get("Authorization", "")
            if not target:
                self._json(400, {"error": "缺少 X-Target-Url 头"})
                return
            req = urllib.request.Request(
                target, data=body, method="POST",
                headers={"Content-Type": "application/json", "Authorization": auth},
            )
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    self._json(resp.status, resp.read())
            except urllib.error.HTTPError as e:
                self._json(e.code, e.read())
            except Exception as e:  # noqa: BLE001
                self._json(502, json.dumps({"error": str(e)}).encode())
            return
        self._json(404, {"error": "not found"})

    # ── CORS（若页面被从其他端口打开也能用） ──
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Target-Url")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _json(self, code, data):
        if isinstance(data, (dict, list)):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):  # 静默访问日志
        pass


def try_bind(port):
    try:
        return HTTPServer(("127.0.0.1", port), ToolHandler), port
    except OSError:
        return None, port


def already_running(port):
    """端口被占用时，探测是否是我们自己的工具实例。"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8399
    if not os.path.exists(HTML):
        print("❌ 未找到 图片识别上架小工具.html，请把它和本脚本放在同一目录")
        sys.exit(1)

    server = None
    for p in [port] + [port + i for i in range(1, 10)]:
        server, bound = try_bind(p)
        if server:
            port = bound
            break
        if already_running(p):
            url = f"http://127.0.0.1:{p}/"
            print(f"ℹ 工具已在运行中: {url}")
            print("→ 正在为你打开页面…")
            if sys.platform == "win32":
                try: os.startfile(url)
                except Exception: webbrowser.open_new_tab(url)
            else:
                webbrowser.open_new_tab(url)
            print("（无需再次启动；如浏览器未弹出请手动访问上面的地址）")
            input("按回车键关闭…")
            return
        print(f"ℹ 端口 {p} 被其他程序占用，尝试下一个…")
    if server is None:
        print("❌ 8399~8408 端口均不可用，请关闭占用程序后重试")
        input("按回车键关闭…")
        return

    url = f"http://127.0.0.1:{port}/"
    print(f"✅ 工具已启动: {url}  (AI 代理内置在 /proxy，Ctrl+C 退出)")
    if port != 8399:
        print(f"ℹ 注意：8399 被占用，本次使用了备用端口 {port}")
    opened = False
    if sys.platform == "win32":
        try:
            os.startfile(url)          # Windows 最可靠的默认浏览器打开方式
            opened = True
        except Exception:
            pass
    if not opened:
        try:
            opened = webbrowser.open_new_tab(url)
        except Exception:
            pass
    if not opened:
        print(f"⚠ 未能自动打开浏览器，请手动访问: {url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已退出")


if __name__ == "__main__":
    main()
