# Turning a plugin on

1. Run `python3 -m interface.server` and open the address that it prints.
2. Drop a `.bucket` file on the page. This installs it and runs nothing.
3. Press **Start**. Its controls show on the page.
4. **Stop** turns it off. **Remove** deletes it.

**A started plugin is a program that runs as you**, with your files and your network. Start only a plugin that you trust.

## A .bucket file

A zip with `manifest.json` and `plugin.py` at its top. Make one with `python3 tools/pack_bucket.py <folder>`.
The interface runs Python plugins only, with the packages of the interface's Python.
A plugin in another language connects to the gateway directly ([PROTOCOL.md](../contracts/PROTOCOL.md)).

## Not there yet

The XTM console and the Audio Tap do not show plugins.
