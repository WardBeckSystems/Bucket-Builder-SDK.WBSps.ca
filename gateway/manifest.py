"""Checks a plugin manifest and its control values. PROTOCOL.md gives the rules."""

import math
import re

IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
BUCKET = re.compile(r"[A-Z0-9-]{1,32}")
KINDS = ("number", "switch", "text", "action")


class Refused(ValueError):
    """A message that the gateway does not accept. The text is the reason."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_value(control, value):
    """Raises Refused if `value` does not fit the `control`."""
    kind = control["kind"]
    if kind == "number":
        require(is_number(value) and control["minimum"] <= value <= control["maximum"], "number out of range")
    elif kind == "switch":
        require(isinstance(value, bool), "a switch takes true or false")
    elif kind == "text":
        require(isinstance(value, str) and len(value) <= 1024, "a text takes at most 1024 characters")
    else:
        require(value is None, "an action takes null")


def check_named(entry):
    require(isinstance(entry, dict), "an object is necessary")
    identifier = entry.get("identifier")
    require(isinstance(identifier, str) and IDENTIFIER.fullmatch(identifier), "bad identifier")
    require(isinstance(entry.get("name"), str) and 0 < len(entry["name"]) <= 64, "bad name")


def check_list(entries):
    require(isinstance(entries, list) and 0 < len(entries) <= 128, "a list of 1 to 128 entries is necessary")
    for entry in entries:
        check_named(entry)
    require(len({entry["identifier"] for entry in entries}) == len(entries), "an identifier is used two times")


def check_manifest(manifest):
    """Raises Refused if the manifest breaks a rule."""
    check_named(manifest)
    bucket = manifest.get("bucket")
    require(isinstance(bucket, str) and BUCKET.fullmatch(bucket), "bad bucket")
    check_list(manifest.get("modules"))
    for module in manifest["modules"]:
        check_list(module.get("controls"))
        for control in module["controls"]:
            require(control.get("kind") in KINDS, "bad kind")
            if control["kind"] == "number":
                limits = control.get("minimum"), control.get("maximum")
                require(all(map(is_number, limits)) and limits[0] <= limits[1], "bad limits")
            check_value(control, control.get("value"))


def find_control(manifest, module_identifier, control_identifier):
    for module in manifest["modules"]:
        if module["identifier"] == module_identifier:
            for control in module["controls"]:
                if control["identifier"] == control_identifier:
                    return control
    raise Refused("no such control")
