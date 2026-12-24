"""The smallest plugin: it accepts each set and prints it."""

import asyncio
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from sdk.bucket_plugin import run_plugin


def apply(module, control, value):
    print(f"{module}.{control} = {value}", flush=True)
    return value


manifest = json.loads(pathlib.Path(__file__).with_name("manifest.json").read_text())
asyncio.run(run_plugin(manifest, apply))
