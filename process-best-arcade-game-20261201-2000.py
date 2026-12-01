#!/usr/bin/env python3
"""Proses per item — Make the best arcade game (best-arcade-game-20261201-2000).

Ambil artifact yang sudah diunduh -> jalankan verifier -> tulis
result-<id>.json berisi status (lolos/gagal), daftar cek yang dilalui,
dan cek yang di-skip (mis. dossier byte-identical bila pustaka vendor
belum tersedia).
BERHENTI di berkas putusan. Tidak ada langkah submit di script ini,
dan tidak boleh ada.

Pakai:
  python3 process-best-arcade-game-20261201-2000.py --item-id <id> \
      --artifact-dir artifacts/<id> \
      --verifier verify-best-arcade-game-20261201-2000.py \
      --out result-<id>.json [--repo-dir DIR] [--vendor-dir DIR]
"""
import argparse, json, subprocess, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--item-id", required=True)
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--verifier", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--vendor-dir", default="")
    args = ap.parse_args()

    cmd = [sys.executable, args.verifier, "--artifact-dir", args.artifact_dir]
    if args.repo_dir:
        cmd += ["--repo-dir", args.repo_dir]
    if args.vendor_dir:
        cmd += ["--vendor-dir", args.vendor_dir]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        verdict = json.loads(r.stdout)
    except ValueError:
        verdict = {"status": "gagal", "checks": [],
                   "reason": (r.stdout + r.stderr)[-500:]}
    result = {"item_id": args.item_id,
              "status": verdict.get("status", "gagal"),
              "checks": verdict.get("checks", []),
              "skipped": verdict.get("skipped", 0)}
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "lolos" else 1


if __name__ == "__main__":
    raise SystemExit(main())
