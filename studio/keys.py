"""The Keys page: save, check and remove API keys in the macOS Keychain.

The value goes to bin/keychain on standard input. It is never logged, never returned to the page and
never written to a file. Only names listed in setup/providers.json are accepted.
"""
import json
import os
import subprocess

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYCHAIN = os.path.join(REPO, "bin", "keychain")
MAX_VALUE = 200


def providers():
    with open(os.path.join(REPO, "setup", "providers.json"), encoding="utf-8") as f:
        return json.load(f)["providers"]


def _known(name):
    for p in providers():
        if p["key"] == name:
            return p
    raise ValueError("Unknown key.")


def _run(args, value=None):
    return subprocess.run([KEYCHAIN, *args], input=value, capture_output=True, text=True, timeout=20)


def status():
    out = []
    for p in providers():
        saved = _run(["has", p["key"]]).returncode == 0
        out.append({k: p[k] for k in ("id", "label", "key", "does", "cost", "privacy", "get_key")} | {"saved": saved})
    return out


def save(name, value):
    _known(name)
    value = value.strip() if isinstance(value, str) else ""
    if not value:
        raise ValueError("Paste the key first.")
    if len(value) > MAX_VALUE:
        raise ValueError("That is too long to be a key.")
    r = _run(["set", name], value + "\n")
    if r.returncode != 0:
        raise ValueError("That doesn't look like an API key, or the Keychain is locked. Nothing was saved.")


def remove(name):
    _known(name)
    _run(["remove", name])
