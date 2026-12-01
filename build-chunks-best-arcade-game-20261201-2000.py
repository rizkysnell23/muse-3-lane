#!/usr/bin/env python3
"""Chunk builder — Make the best arcade game (best-arcade-game-20261201-2000).

Bagi daftar item kerja (daftar akun) menjadi chunk kecil.
Satu chunk berisi 15 item (sesuai penugasan).
Urutan: item yang belum pernah dikerjakan didahulukan.
Tulis file antrean secara atomik, buat cadangan sebelum menulis ulang,
lewati item yang sudah ada di antrean (jangan duplikat).

Pakai:
  python3 build-chunks-best-arcade-game-20261201-2000.py \
      --items items.json --queue queue.json --chunk-size 15 [--done done.json]
"""
import argparse, json, os, tempfile

CHUNK_SIZE = 15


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--queue", required=True)
    ap.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    ap.add_argument("--done", default="")
    args = ap.parse_args()

    items = json.load(open(args.items))
    done = set(json.load(open(args.done))) if args.done else set()
    existing = []
    if os.path.exists(args.queue):
        existing = json.load(open(args.queue))
    seen = {i["id"] if isinstance(i, dict) else str(i) for i in existing}

    fresh = [i for i in items
             if (i["id"] if isinstance(i, dict) else str(i)) not in done]
    rest = [i for i in items
            if (i["id"] if isinstance(i, dict) else str(i)) in done]
    ordered = fresh + rest
    new = [i for i in ordered
           if (i["id"] if isinstance(i, dict) else str(i)) not in seen]
    queue = existing + new[:args.chunk_size]
    if os.path.exists(args.queue):
        os.replace(args.queue, args.queue + ".bak")
    atomic_write(args.queue, json.dumps(queue, indent=2))
    print(f"antrean: {len(existing)} lama + {len(queue) - len(existing)} baru = {len(queue)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
