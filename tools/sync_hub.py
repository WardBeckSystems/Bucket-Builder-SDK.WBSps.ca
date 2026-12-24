"""Copies the public contracts, standards, guides and graphics of Ward-Beck Systems into this hub.

XTM (Ward-Beck XTM console) is the source of most of them.

Reads: the committed files (HEAD) of the XTM, Audio Tap and module clones in the workspace.
Writes: contracts/, standards/, guides/, graphics/ and SOURCES.md. Edit the source, not the copy.
Needs: git, and gh (to copy only from public repositories).
Usage: python3 tools/sync_hub.py --workspace ../WBSps.ca
"""

import argparse
import json
import pathlib
import posixpath
import re
import subprocess

HUB = pathlib.Path(__file__).resolve().parents[1]
ORGANIZATION = "WardBeckSystems"
XTM = "XTM.WBSps.ca"
TAP = "Ward-Beck-Audio-Tap"

COPIES = {
    XTM: {
        "docs/MODULE-CONTRACT.md": "contracts/MODULE-CONTRACT.md",
        "docs/DESIGN.md": "standards/DESIGN.md",
        "docs/DOCUMENTATION.md": "standards/DOCUMENTATION.md",
        "docs/METERS.md": "standards/METERS.md",
        "docs/PERFORMANCE.md": "standards/PERFORMANCE.md",
        "docs/CTRL-CLICK.md": "standards/CTRL-CLICK.md",
        "docs/LOGIC.md": "guides/LOGIC.md",
        "docs/MODULE-PCB.md": "guides/MODULE-PCB.md",
        "docs/build.wbs.example.json": "contracts/build.wbs.example.json",
        "css/base/tokens.css": "graphics/css/tokens.css",
        "css/components/wbs-modules.css": "graphics/css/wbs-modules.css",
        "css/components/module-face.css": "graphics/css/module-face.css",
        "css/components/panel-hardware.css": "graphics/css/panel-hardware.css",
        "public/wbs-ca-badge.svg": "graphics/badges/wbs-ca-badge.svg",
        "public/wbs-ca-badge-flat.svg": "graphics/badges/wbs-ca-badge-flat.svg",
        "src/core/domains.ts": "graphics/domains.ts",
    },
    TAP: {
        "plugin/src/lib.rs": "contracts/audio-tap-plugin/lib.rs",
        "plugin/src/params.rs": "contracts/audio-tap-plugin/params.rs",
        "plugin/src/shape.rs": "contracts/audio-tap-plugin/shape.rs",
    },
}


def run(*command):
    return subprocess.run(command, capture_output=True, check=True).stdout


def public_repositories():
    listing = run("gh", "repo", "list", ORGANIZATION, "--visibility", "public", "--limit", "1000", "--json", "name")
    return {entry["name"] for entry in json.loads(listing)}


def absolute_links(text, repository, source):
    """Points the relative links of a copied Markdown file at the source repository."""
    def replace(match):
        target = match.group(1)
        if re.match(r"[a-z]+:|#", target):
            return match.group(0)
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
        return f"](https://github.com/{ORGANIZATION}/{repository}/blob/main/{path})"
    return re.sub(r"\]\(([^)\s]+)\)", replace, text)


def copy(clone, repository, source, target, sources):
    content = run("git", "-C", str(clone), "show", f"HEAD:{source}")
    if source.endswith(".md"):
        content = absolute_links(content.decode(), repository, source).encode()
    (HUB / target).parent.mkdir(parents=True, exist_ok=True)
    (HUB / target).write_bytes(content)
    revision = run("git", "-C", str(clone), "rev-parse", "--short", "HEAD").decode().strip()
    sources.append(f"| `{target}` | [{repository}](https://github.com/{ORGANIZATION}/{repository}) `{source}` | `{revision}` |")


def domain_shapes():
    """Writes one SVG (Scalable Vector Graphics) file for each domain, from the table in domains.ts."""
    text = (HUB / "graphics/domains.ts").read_text()
    parts = dict(re.findall(r"^  (\w+): '(<.*/>)',$", text, re.MULTILINE))
    folder = HUB / "graphics/domains"
    folder.mkdir(exist_ok=True)
    for name, count, petal, colour in re.findall(r"^  ([A-Z]+): \[(\d+), '(\w+)', '(#\w+)'\],", text, re.MULTILINE):
        petals = "".join(f'<g transform="rotate({360 * number / int(count):.1f})">{parts[petal]}</g>'
                         for number in range(int(count)))
        (folder / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -50 100 100" aria-label="{name}">'
            f'<g fill="{colour}"><circle r="12"/>{petals}</g></svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", type=pathlib.Path, required=True)
    workspace = parser.parse_args().workspace.resolve()
    public = public_repositories()
    sources = []
    for repository, files in COPIES.items():
        if repository not in public:
            raise SystemExit(f"{repository} is not public: nothing more is copied")
        for source, target in files.items():
            copy(workspace / repository, repository, source, target, sources)
    # The module.json and the typed API (Application Programming Interface) schemas of each public module.
    for clone in sorted((workspace / XTM).glob("*.WBSps.ca")):
        if clone.name not in public or not (clone / ".git").exists():
            continue
        tracked = run("git", "-C", str(clone), "ls-files").decode().splitlines()
        for source in tracked:
            if source == "module.json" or source.endswith(".schema.json"):
                target = f"contracts/modules/{clone.name}/{posixpath.basename(source)}"
                copy(clone, clone.name, source, target, sources)
    domain_shapes()
    (HUB / "SOURCES.md").write_text(
        "# Sources\n\nCopied by `tools/sync_hub.py`. Change the source, then run the tool again.\n\n"
        "| Here | Source | Commit |\n|---|---|---|\n" + "\n".join(sources) + "\n")
    print(f"{len(sources)} files")


if __name__ == "__main__":
    main()
