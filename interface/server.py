"""The SDK (Software Development Kit) interface: drop a .bucket file, start it, control it. Also runs the gateway.

Run: python3 -m interface.server
Then open the address that it prints. The address holds a key: each request must have that key.
Environment: BUCKETS_TOKEN, BUCKETS_ORIGINS (see gateway), BUCKETS_FOLDER (where plugins are installed).
"""

import argparse
import asyncio
import hmac
import json
import os
import pathlib
import secrets
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote

import websockets

from gateway.gateway import Gateway
from gateway.manifest import Refused, require
from interface.packages import LARGEST_FILE, install, installed

HUB = pathlib.Path(__file__).resolve().parents[1]


class Interface:
    def __init__(self, gateway, loop, folder, address):
        self.gateway = gateway
        self.loop = loop
        self.folder = pathlib.Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.address = address
        self.key = secrets.token_urlsafe(24)
        self.processes = {}  # identifier → process
        self.lock = threading.Lock()

    def running(self, identifier):
        process = self.processes.get(identifier)
        return process is not None and process.poll() is None

    async def catalogue(self):
        return self.gateway.catalogue()["plugins"]

    def on_loop(self, work):
        return asyncio.run_coroutine_threadsafe(work, self.loop).result(5)

    def state(self):
        live = {manifest["identifier"]: manifest for manifest in self.on_loop(self.catalogue())}
        plugins = [dict(live.pop(manifest["identifier"], manifest), installed=True,
                        running=self.running(manifest["identifier"])) for manifest in installed(self.folder)]
        # Plugins that the user started outside the interface.
        return plugins + [dict(manifest, installed=False, running=True) for manifest in live.values()]

    def known(self, identifier):
        require(any(manifest["identifier"] == identifier for manifest in installed(self.folder)), "no such plugin")

    def start(self, identifier):
        self.known(identifier)
        if not self.running(identifier):
            environment = dict(os.environ, BUCKETS_ADDRESS=self.address, PYTHONPATH=str(HUB))
            self.processes[identifier] = subprocess.Popen(
                [sys.executable, "plugin.py"], cwd=self.folder / identifier, env=environment)

    def stop(self, identifier):
        process = self.processes.pop(identifier, None)
        if process:
            process.terminate()
            try:
                process.wait(3)
            except subprocess.TimeoutExpired:
                process.kill()

    def remove(self, identifier):
        self.known(identifier)
        self.stop(identifier)
        shutil.rmtree(self.folder / identifier)

    def stop_all(self):
        for identifier in list(self.processes):
            self.stop(identifier)

    def act(self, path, body):
        if path == "/api/install":
            install(body, self.folder)
            return
        message = json.loads(body)
        require(isinstance(message, dict), "an object is necessary")
        if path == "/api/set":
            self.on_loop(self.gateway.request_set(dict(message, type="set")))
        elif path in ("/api/start", "/api/stop", "/api/remove"):
            identifier = message.get("plugin")
            require(isinstance(identifier, str), "no such plugin")
            getattr(self, path.rsplit("/", 1)[1])(identifier)
        else:
            raise Refused("no such path")


def handler_for(interface):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, content, kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

        def permitted(self):
            given = self.headers.get("X-Bucket-Key", "")
            if hmac.compare_digest(given.encode(), interface.key.encode()):
                return True
            self.reply(403, b'{"reason": "open the address that the server printed"}')
            return False

        def do_GET(self):
            if self.path == "/":
                self.reply(200, (HUB / "interface/index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state" and self.permitted():
                self.reply(200, json.dumps(interface.state()).encode())
            elif self.path != "/api/state":
                self.reply(404, b"{}")

        def do_POST(self):
            if not self.permitted():
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                require(0 <= length <= LARGEST_FILE, "the file is larger than 10 MB")
                body = self.rfile.read(length)
                with interface.lock:
                    interface.act(self.path, body)
                self.reply(200, b"{}")
            except ValueError as refusal:  # Refused and bad JSON (JavaScript Object Notation) are both ValueError.
                self.reply(400, json.dumps({"reason": str(refusal)}).encode())

        def log_message(self, *arguments):
            pass

    return Handler


async def run(port, gateway_port, folder):
    token = os.environ.get("BUCKETS_TOKEN", "")
    gateway = Gateway(token, os.environ.get("BUCKETS_ORIGINS", "").split())
    async with websockets.serve(gateway.serve, "127.0.0.1", gateway_port, max_size=1 << 20):
        address = f"ws://127.0.0.1:{gateway_port}/plugin" + (f"?token={quote(token)}" if token else "")
        interface = Interface(gateway, asyncio.get_running_loop(), folder, address)
        server = ThreadingHTTPServer(("127.0.0.1", port), handler_for(interface))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"open http://127.0.0.1:{port}/#{interface.key}", flush=True)
        try:
            await asyncio.Future()
        finally:
            interface.stop_all()
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bucket Builder SDK interface")
    parser.add_argument("--port", type=int, default=8738)
    parser.add_argument("--gateway-port", type=int, default=8737)
    default_folder = os.environ.get("BUCKETS_FOLDER", str(pathlib.Path.home() / ".local/share/bucket-builder/plugins"))
    parser.add_argument("--folder", default=default_folder)
    options = parser.parse_args()
    try:
        asyncio.run(run(options.port, options.gateway_port, options.folder))
    except KeyboardInterrupt:
        pass
