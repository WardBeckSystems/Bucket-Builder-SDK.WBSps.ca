# Bucket Builder SDK

The central hub for Ward-Beck development documentation, and the APK gateway for plugin modules from other people.

| Start here | |
|---|---|
| [guides/](guides/) | First plugin, activation, logic, circuit boards |
| [contracts/](contracts/) | Protocol, schemas, module and plugin contracts |
| [standards/](standards/) | Naming, documentation, design, meters, performance |
| [graphics/](graphics/) | Bucket shapes, styles, badges |

| Code | |
|---|---|
| `interface/` | Drop a `.bucket` file, start it, control it |
| `gateway/` | Reference gateway |
| `sdk/` | Python helper for plugins |
| `plugins/example-gain/` | Template plugin |

## Run

    pip install -r requirements.txt
    python3 -m interface.server
    python3 tools/pack_bucket.py plugins/example-gain   # then drop the file on the page

A plugin declares a **bucket** and its **modules**, then sends values and receives control over one WebSocket.

    your plugin  ⇄  /plugin  [ gateway ]  /console  ⇄  console

**Status:** the gateway is a standalone reference for control only, on this machine only.
The XTM console and the Audio Tap do not connect to it yet.

[SOURCES.md](SOURCES.md) lists what is copied from other repositories. [CONTRIBUTING.md](CONTRIBUTING.md) says how to join.

Apache License 2.0.
