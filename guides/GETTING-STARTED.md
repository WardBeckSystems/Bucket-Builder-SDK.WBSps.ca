# Your first plugin

Python 3.10 or later.

    git clone https://github.com/WardBeckSystems/Bucket-Builder-SDK.WBSps.ca.git
    cd Bucket-Builder-SDK.WBSps.ca
    pip install -r requirements.txt
    python3 -m gateway.gateway                 # terminal 1
    python3 plugins/example-gain/plugin.py     # terminal 2

1. Copy `plugins/example-gain` and `sdk/` into your own repository.
2. Edit `manifest.json`. The [schema](../contracts/manifest.schema.json) gives the rules.
3. Change `apply(module, control, value)` in `plugin.py`. Give back the value that is in effect.
4. Choose a bucket. The [domain shapes](../graphics/domains/) are the console's buckets.

5. Pack it: `python3 tools/pack_bucket.py <folder>`, and [drop the file on the interface](ACTIVATION.md).

Another language: follow [PROTOCOL.md](../contracts/PROTOCOL.md).
