"""Prints what is done, what is missing and the next step of a project. Used by whats-next. Only reads.

The rules are in studio/projects.py (next_step), so the Studio and this script use the same ones.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import projects  # noqa: E402

WHO = {"creator": "Next, for the creator: ", "Claude": "Next, for Claude: ", "nobody": "Next: "}


def one(r):
    print(r["slug"])
    print("  Done: " + (", ".join(r["done"]) or "nothing yet"))
    if r["missing"]:
        print("  Still to do: " + ", ".join(r["missing"]))
    print("  " + WHO[r["who"]] + r["next"])
    if r["skill"]:
        print("  Skill: " + r["skill"])
    for n in r["notes"]:
        print("  Note: " + n)


def main(ws, slug=""):
    if slug:
        r = projects.next_step(ws, slug)
        if r is None:
            return 1
        one(r)
        return 0
    found = [projects.next_step(ws, i["slug"]) for i in projects.list_all(ws)]
    if not found:
        print("There are no projects yet. Start one with the new-video skill.")
    for r in sorted(found, key=lambda r: r["who"] == "nobody"):
        print("%s: %s%s" % (r["slug"], WHO[r["who"]], r["next"]) + (" (%d to note: ask for this project by name)" % len(r["notes"]) if r["notes"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(os.path.realpath(sys.argv[1]), *sys.argv[2:]))
