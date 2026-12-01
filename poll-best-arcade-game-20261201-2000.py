#!/usr/bin/env python3
"""Koleksi artifact — Make the best arcade game (best-arcade-game-20261201-2000).

Memeriksa status run GitHub Actions secara berkala dan mengunduh artifact
dari run yang sudah selesai. Satu proses menangani satu file state;
beberapa proses boleh berjalan bersamaan selama masing-masing menangani
file state yang berbeda. Hanya membaca status + mengunduh artifact
miliknya — tidak pernah mengirim build baru.

Token GitHub dibaca dari env GITHUB_TOKEN. Jangan pernah menulis token
di file, log, atau repo.

Pakai:
  GITHUB_TOKEN=... python3 poll-best-arcade-game-20261201-2000.py \
      --state dispatch-state.json --out-dir artifacts \
      --owner rizkysnell23 --repo muse-3-lane
"""
import argparse, json, os, urllib.request, zipfile

SLUG = "best-arcade-game-20261201-2000"


def gh_get(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def gh_download(url, token, path):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=300) as resp, open(path, "wb") as f:
        f.write(resp.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("GITHUB_TOKEN tidak diset di env; berhenti.")
        return 2
    state = json.load(open(args.state)) if os.path.exists(args.state) else {}
    sent = state.get("sent", [])
    os.makedirs(args.out_dir, exist_ok=True)
    downloaded = []
    runs = gh_get(
        f"https://api.github.com/repos/{args.owner}/{args.repo}"
        f"/actions/workflows/build-entry.yml/runs?per_page=100", token)
    for run in runs.get("workflow_runs", []):
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            continue
        arts = gh_get(
            f"https://api.github.com/repos/{args.owner}/{args.repo}"
            f"/actions/runs/{run['id']}/artifacts", token)
        for art in arts.get("artifacts", []):
            name = art["name"]
            item_id = name.rsplit(f"-{SLUG}", 1)[0] if name.endswith(f"-{SLUG}") else name
            if item_id not in sent:
                continue
            dest_dir = os.path.join(args.out_dir, item_id)
            if os.path.exists(os.path.join(dest_dir, ".downloaded")):
                continue
            os.makedirs(dest_dir, exist_ok=True)
            zip_path = os.path.join(dest_dir, "artifact.zip")
            gh_download(art["archive_download_url"], token, zip_path)
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(dest_dir)
            os.unlink(zip_path)
            open(os.path.join(dest_dir, ".downloaded"), "w").write(str(run["id"]))
            downloaded.append(item_id)
    print(json.dumps({"downloaded": downloaded}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
