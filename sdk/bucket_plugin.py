"""Connects a plugin to the gateway."""

import json
import os

import websockets


async def run_plugin(manifest, apply, address=None):
    """Declares `manifest`, then calls apply(module, control, value) for each set.

    `apply` gives the value that is now in effect. The gateway gets that value.
    """
    address = address or os.environ.get("BUCKETS_ADDRESS", "ws://127.0.0.1:8737/plugin")
    async with websockets.connect(address) as socket:
        await socket.send(json.dumps({"type": "declare", "protocol": 1, "manifest": manifest}))
        async for text in socket:
            message = json.loads(text)
            if message["type"] == "refused":
                raise RuntimeError(message["reason"])
            if message["type"] == "set":
                value = apply(message["module"], message["control"], message["value"])
                await socket.send(json.dumps(dict(message, type="value", value=value)))
