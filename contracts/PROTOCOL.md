# Protocol, version 1

WebSocket, one JSON (JavaScript Object Notation) object for each text message. Default address `ws://127.0.0.1:8737`.

## Token

If the gateway has `BUCKETS_TOKEN` set, add `?token=<value>` to the address.
The gateway refuses a connection that sends an `Origin` header, unless that origin is in `BUCKETS_ORIGINS`.

## Manifest

```json
{
  "identifier": "example.gain",
  "name": "Example Gain",
  "bucket": "PROCESSING",
  "modules": [
    {
      "identifier": "gain",
      "name": "Gain",
      "controls": [
        { "identifier": "level", "name": "Level", "kind": "number", "minimum": -60, "maximum": 12, "value": 0 },
        { "identifier": "mute", "name": "Mute", "kind": "switch", "value": false }
      ]
    }
  ]
}
```

| Field | Rule |
|---|---|
| `identifier` | `a-z`, `0-9`, `.`, `-`; 1 to 64 characters, starting with a letter or digit; one plugin at a time |
| `bucket` | a console domain (`INPUTS`, `PROCESSING`, …) or your own, `A-Z`, `0-9`, `-` |
| `kind` | `number` (needs `minimum`, `maximum`), `switch`, `text`, `action` |

## `/plugin`

| From | Message |
|---|---|
| plugin | `{"type":"declare","protocol":1,"manifest":{…}}` (first message) |
| gateway | `{"type":"welcome"}` |
| gateway | `{"type":"set","module":"gain","control":"level","value":-6}` |
| plugin | `{"type":"value","module":"gain","control":"level","value":-6}` |
| gateway | `{"type":"refused","reason":"…"}` |

## `/console`

| From | Message |
|---|---|
| gateway | `{"type":"catalogue","plugins":[…manifests with current values…]}` (on connect and on each join or leave) |
| console | `{"type":"set","plugin":"example.gain","module":"gain","control":"level","value":-6}` |
| gateway | `{"type":"value","plugin":"example.gain","module":"gain","control":"level","value":-6}` |
| gateway | `{"type":"refused","reason":"…"}` |

A value changes only when the plugin reports it. `set` is a request.
