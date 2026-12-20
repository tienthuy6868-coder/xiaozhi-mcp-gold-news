import os
import sys
import time
import threading
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok","service":"xiaozhi-mcp-vn"}')

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

    def log_message(self, format, *args):
        # Suppress noisy HTTP health-check access logs
        return


def start_health_server():
    port = int(os.environ.get("PORT", "8000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    print(f"[CLOUD] Health server listening on 0.0.0.0:{port}", flush=True)
    server.serve_forever()


def main():
    raw_endpoints = os.environ.get("MCP_ENDPOINT", "")
    endpoints = [ep.strip() for ep in raw_endpoints.split(",") if ep.strip()]
    if not endpoints:
        print("[CLOUD] ERROR: MCP_ENDPOINT environment variable is not set!", file=sys.stderr, flush=True)
        sys.exit(1)

    if not os.environ.get("MCP_CONFIG") and os.path.exists("mcp_config.cloud.json"):
        os.environ["MCP_CONFIG"] = "mcp_config.cloud.json"

    t = threading.Thread(target=start_health_server, daemon=True)
    t.start()

    procs = {}
    for idx, ep in enumerate(endpoints):
        env = os.environ.copy()
        env["MCP_ENDPOINT"] = ep
        print(f"[CLOUD] Starting mcp_pipe.py #{idx + 1} ...", flush=True)
        procs[idx] = (ep, subprocess.Popen([sys.executable, "mcp_pipe.py"], env=env))

    while True:
        time.sleep(5)
        for idx, (ep, proc) in list(procs.items()):
            code = proc.poll()
            if code is not None:
                print(f"[CLOUD] mcp_pipe.py #{idx + 1} exited with code {code}, restarting...", flush=True)
                env = os.environ.copy()
                env["MCP_ENDPOINT"] = ep
                procs[idx] = (ep, subprocess.Popen([sys.executable, "mcp_pipe.py"], env=env))


if __name__ == "__main__":
    main()
