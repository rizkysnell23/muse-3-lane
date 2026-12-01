#!/usr/bin/env python3
"""Dispatch — Make the best arcade game (best-arcade-game-20261201-2000).

Membaca file antrean, lalu memicu satu workflow_dispatch GitHub Actions
untuk tiap item antrean yang belum dikirim. Dipicu oleh helper dispatch
koordinator; workflow menerima input chunk (daftar akun) dan menulis
state ke file dispatch-state.

Token GitHub dibaca dari env GITHUB_TOKEN (disediakan runner/koordinator).
Jangan pernah menulis token di file, log, atau repo.
SATU dispatcher aktif per lane. Jangan pernah menjalankan dua proses
dispatch bersamaan untuk lane yang sama.

Pakai:
  GITHUB_TOKEN=... python3 dispatch-best-arcade-game-20261201-2000.py \
      --queue queue.json --state dispatch-state.json \
      --owner rizkysnell23 --repo muse-3-lane --workflow build-entry.yml
"""
import argparse, json, os, sys, tempfile, urllib.request

LOCK_FILE = "dispatch-best-arcade-game-20261201-2000.lock"
SLUG = "best-arcade-game-20261201-2000"


def atomic_write(path, data: str):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def dispatch_one(owner, repo, workflow, token, item_id):
    url = (f"https://api.github.com/repos/{owner}/{repo}"
           f"/actions/workflows/{workflow}/dispatches")
    body = json.dumps({
        "ref": "main",
        "inputs": {"slug": SLUG, "work_item_id": item_id},
    }).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--workflow", default="build-entry.yml")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("GITHUB_TOKEN tidak diset di env; berhenti.", file=sys.stderr)
        return 2
    if os.path.exists(LOCK_FILE):
        print(f"dispatcher lain aktif ({LOCK_FILE} ada); berhenti.", file=sys.stderr)
        return 2
    open(LOCK_FILE, "w").close()
    try:
        queue = json.load(open(args.queue))
        state = json.load(open(args.state)) if os.path.exists(args.state) else {}
        sent = set(state.get("sent", []))
        for item in queue:
            item_id = item["id"] if isinstance(item, dict) else str(item)
            if item_id in sent:
                continue
            status = dispatch_one(args.owner, args.repo, args.workflow,
                                  token, item_id)
            if status not in (201, 204):
                print(f"dispatch {item_id} gagal: HTTP {status}", file=sys.stderr)
                return 1
            sent.add(item_id)
            if os.path.exists(args.state):
                os.replace(args.state, args.state + ".bak")
            atomic_write(args.state, json.dumps({"sent": sorted(sent)}, indent=2))
            print(f"dikirim: {item_id}")
        return 0
    finally:
        try:
            os.unlink(LOCK_FILE)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
