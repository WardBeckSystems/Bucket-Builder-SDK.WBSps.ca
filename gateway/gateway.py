"""The gateway: joins plugins (/plugin) and consoles (/console). PROTOCOL.md gives the messages.

Run: python3 -m gateway.gateway [--port 8737]
Environment: BUCKETS_TOKEN (necessary token), BUCKETS_ORIGINS (browser origins that may connect, with spaces between).
"""

import argparse
import asyncio
import hmac
import json
import os
from urllib.parse import parse_qs, urlsplit

import websockets

from gateway.manifest import Refused, check_manifest, check_value, find_control, require


class Gateway:
    def __init__(self, token="", origins=()):
        self.token = token
        self.origins = set(origins)
        self.plugins = {}  # identifier → (socket, manifest)
        self.consoles = set()

    def catalogue(self):
        return {"type": "catalogue", "plugins": [manifest for _, manifest in self.plugins.values()]}

    async def send(self, socket, message):
        try:
            await socket.send(json.dumps(message))
        except websockets.ConnectionClosed:
            pass

    async def publish(self, message):
        await asyncio.gather(*(self.send(console, message) for console in list(self.consoles)))

    async def serve(self, socket, path=None):
        # The library gives the path in a different place in old and new releases.
        address = urlsplit(path or getattr(socket, "path", None) or socket.request.path)
        headers = getattr(socket, "request_headers", None) or socket.request.headers
        origin = headers.get("Origin")
        token = parse_qs(address.query).get("token", [""])[0]
        if origin is not None and origin not in self.origins:
            await socket.close(1008, "origin not permitted")
        elif self.token and not hmac.compare_digest(token.encode(), self.token.encode()):
            await socket.close(1008, "bad token")
        elif address.path == "/plugin":
            await self.serve_plugin(socket)
        elif address.path == "/console":
            await self.serve_console(socket)
        else:
            await socket.close(1008, "no such path")

    async def read(self, text):
        try:
            message = json.loads(text)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise Refused("not JSON")
        require(isinstance(message, dict), "an object is necessary")
        return message

    async def serve_plugin(self, socket):
        identifier = None
        try:
            message = await self.read(await socket.recv())
            require(message.get("type") == "declare" and message.get("protocol") == 1, "declare with protocol 1 first")
            manifest = message.get("manifest")
            check_manifest(manifest)
            require(manifest["identifier"] not in self.plugins, "this identifier is connected already")
            identifier = manifest["identifier"]
            self.plugins[identifier] = (socket, manifest)
            await self.send(socket, {"type": "welcome"})
            await self.publish(self.catalogue())
            async for text in socket:
                try:
                    message = await self.read(text)
                    require(message.get("type") == "value", "only value is permitted")
                    control = find_control(manifest, message.get("module"), message.get("control"))
                    check_value(control, message.get("value"))
                    control["value"] = message.get("value")
                    await self.publish({"type": "value", "plugin": identifier, "module": message["module"],
                                        "control": message["control"], "value": control["value"]})
                except Refused as refusal:
                    await self.send(socket, {"type": "refused", "reason": str(refusal)})
        except Refused as refusal:
            await self.send(socket, {"type": "refused", "reason": str(refusal)})
        except websockets.ConnectionClosed:
            pass
        finally:
            if identifier:
                del self.plugins[identifier]
                await self.publish(self.catalogue())

    async def request_set(self, message):
        """Checks a set from a console and sends it to the plugin."""
        require(message.get("type") == "set", "only set is permitted")
        name = message.get("plugin")
        require(isinstance(name, str) and name in self.plugins, "no such plugin")
        plugin, manifest = self.plugins[name]
        control = find_control(manifest, message.get("module"), message.get("control"))
        check_value(control, message.get("value"))
        await self.send(plugin, {"type": "set", "module": message["module"],
                                 "control": message["control"], "value": message.get("value")})

    async def serve_console(self, socket):
        self.consoles.add(socket)
        try:
            await self.send(socket, self.catalogue())
            async for text in socket:
                try:
                    await self.request_set(await self.read(text))
                except Refused as refusal:
                    await self.send(socket, {"type": "refused", "reason": str(refusal)})
        except websockets.ConnectionClosed:
            pass
        finally:
            self.consoles.discard(socket)


async def run(port):
    gateway = Gateway(os.environ.get("BUCKETS_TOKEN", ""), os.environ.get("BUCKETS_ORIGINS", "").split())
    async with websockets.serve(gateway.serve, "127.0.0.1", port, max_size=1 << 20):
        print(f"gateway: ws://127.0.0.1:{port}", flush=True)
        await asyncio.Future()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="3rd Party Buckets gateway")
    parser.add_argument("--port", type=int, default=8737)
    asyncio.run(run(parser.parse_args().port))
