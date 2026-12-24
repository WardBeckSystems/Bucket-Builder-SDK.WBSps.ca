import asyncio
import json
import pathlib
import unittest

import websockets

from gateway.gateway import Gateway
from sdk.bucket_plugin import run_plugin

MANIFEST = pathlib.Path(__file__).resolve().parents[1] / "plugins/example-gain/manifest.json"


class GatewayTest(unittest.IsolatedAsyncioTestCase):
    async def test_set_goes_to_plugin_and_value_comes_back(self):
        async with websockets.serve(Gateway().serve, "127.0.0.1", 0) as server:
            address = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}"
            async with websockets.connect(address + "/console") as console:
                async def receive():
                    return json.loads(await asyncio.wait_for(console.recv(), 5))

                self.assertEqual((await receive())["plugins"], [])
                manifest = json.loads(MANIFEST.read_text())
                plugin = asyncio.create_task(run_plugin(manifest, lambda module, control, value: value, address + "/plugin"))
                self.assertEqual((await receive())["plugins"][0]["identifier"], "example.gain")
                request = {"type": "set", "plugin": "example.gain", "module": "gain", "control": "level"}
                await console.send(json.dumps(dict(request, value=99)))
                self.assertEqual((await receive())["type"], "refused")
                await console.send(json.dumps(dict(request, value=-6)))
                self.assertEqual((await receive())["value"], -6)
                plugin.cancel()
                self.assertEqual((await receive())["plugins"], [])

    async def test_browser_origin_is_refused(self):
        async with websockets.serve(Gateway().serve, "127.0.0.1", 0) as server:
            address = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/console"
            async with websockets.connect(address, origin="http://example.com") as socket:
                with self.assertRaises(websockets.ConnectionClosed):
                    await socket.recv()


if __name__ == "__main__":
    unittest.main()
