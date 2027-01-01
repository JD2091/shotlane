"""Records what a preview was made from and which preview was checked, and decides if a final may be made.

Used by export and critic-checks. The rules themselves live in studio/approvals.py and studio/projects.py,
so the Studio and the scripts always agree.

  _gate.py sha FILE                          print the file's SHA-256
  _gate.py final WORKSPACE INPUT OUTPUT      exit 1 and say why if this final may not be made yet
  _gate.py preview WORKSPACE INPUT SHA OUTPUT    after a preview was made: remember its source
  _gate.py checked WORKSPACE VIDEO SHA       after the quality check: remember the preview it looked at
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import approvals, projects  # noqa: E402


def is_preview(proj, path):
    return os.path.realpath(path) == os.path.join(proj, "exports", "preview.mp4")


def main(cmd, *args):
    if cmd == "sha":
        print(approvals.sha256_file(args[0]))
    elif cmd == "final":
        ws, src, out = args
        # The project the final is for decides. A final saved somewhere else belongs to the project it comes from.
        proj = projects.project_of(out, ws) or projects.project_of(src, ws)
        problem = projects.final_problem(proj, src) if proj else None
        if problem:
            print(problem)
            return 1
    elif cmd == "preview":
        ws, src, sha, out = args
        proj = projects.project_of(out, ws)
        if proj and is_preview(proj, out):
            approvals.mark_preview(proj, src, sha)
    elif cmd == "checked":
        ws, video, sha = args
        proj = projects.project_of(video, ws)
        if proj and is_preview(proj, video) and not approvals.mark_checked(proj, sha):
            print("The preview changed while I was checking it, so this check doesn't count. Run it again.")
            return 1
    else:
        raise SystemExit("unknown command: " + cmd)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
