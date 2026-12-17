#!/usr/bin/env python3
"""可选的本地 CORS 代理：浏览器直连 AI 接口被跨域拦截时使用。

用法：
  python api_proxy.py                # 默认监听 127.0.0.1:8765
  python api_proxy.py 8877           # 指定端口

然后在工具页「本地代理」填 http://127.0.0.1:<端口> 即可。
请求体中的 JSON 会原样转发到 X-Target-Url 头指定的真实接口。
"""
import json
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        target = self.headers.get("X-Target-Url", "")
        auth = self.headers.get("Authorization", "")
        if not target:
            self._reply(400, {"error": "缺少 X-Target-Url 头"})
            return
        req = urllib.request.Request(
            target, data=body, method="POST",
            headers={"Content-Type": "application/json", "Authorization": auth},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
                self._reply(resp.status, data)
        except urllib.error.HTTPError as e:
            self._reply(e.code, e.read())
        except Exception as e:  # noqa: BLE001
            self._reply(502, json.dumps({"error": str(e)}).encode())

    def _reply(self, code, data):
        if isinstance(data, (dict, list)):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Target-Url")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt, *args):  # 静默访问日志
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"API 代理已启动: http://127.0.0.1:{port}  (Ctrl+C 退出)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
