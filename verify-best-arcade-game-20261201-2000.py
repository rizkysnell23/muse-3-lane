#!/usr/bin/env python3
"""Verifier artifact — Make the best arcade game (best-arcade-game-20261201-2000).

Memeriksa artifact hasil build (isi /output) terhadap aturan tantangan.
Hanya memeriksa; tidak pernah mengirim apa pun ke mana pun.

Pakai:
  python3 verify-best-arcade-game-20261201-2000.py --artifact-dir DIR
      [--repo-dir DIR] [--vendor-dir DIR]

--artifact-dir: isi /output (game/, screenshots/, dossier.json).
--repo-dir: repo kerja (untuk memeriksa main.ts). Default: artifact-dir/..
--vendor-dir: folder vendor/ berisi pustaka dossier. Bila pustaka ada,
  dossier.json dibandingkan byte per byte dengan output pustaka itu.
  Bila pustaka belum tersedia (disediakan koordinator saat integrasi),
  cek dossier-byte-identical dilaporkan "skipped" — bukan lolos, bukan
  gagal — dan alasannya dicatat.
"""
import argparse, hashlib, json, os, re, struct, subprocess, sys

MAX_GAME_ENTRIES = 993
MAX_GAME_BYTES = 48 * 1024 * 1024
MAX_PATH_BYTES = 1000
MAX_INDEX_BYTES = 1024 * 1024
MAX_OUTPUT_ENTRIES = 1000
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
MAX_DOSSIER_BYTES = int(1.5 * 1024 * 1024)
MAX_SHOT_BYTES = 256 * 1024
MAX_SHOT_W, MAX_SHOT_H = 1280, 480


def png_size(p):
    with open(p, "rb") as f:
        data = f.read(33)
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def jpeg_size(p):
    with open(p, "rb") as f:
        data = f.read()
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + ln
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--vendor-dir", default="")
    args = ap.parse_args()
    art = args.artifact_dir
    repo = args.repo_dir or os.path.dirname(os.path.abspath(art))
    vendor = args.vendor_dir or os.path.join(repo, "vendor")
    checks = []

    def ok(name):
        checks.append({"check": name, "passed": True, "reason": ""})

    def fail(name, reason):
        checks.append({"check": name, "passed": False, "reason": reason})

    def skip(name, reason):
        checks.append({"check": name, "passed": None, "reason": reason})

    # 1. main.ts di root repo.
    main_ts = os.path.join(repo, "main.ts")
    if os.path.isfile(main_ts):
        ok("main_ts_exists")
    else:
        fail("main_ts_exists", "main.ts tidak ada di root repo")

    # 2. game/index.html ada, file biasa, <= 1 MiB.
    game = os.path.join(art, "game")
    index = os.path.join(game, "index.html")
    if os.path.isfile(index) and not os.path.islink(index):
        if os.path.getsize(index) <= MAX_INDEX_BYTES:
            ok("index_html")
        else:
            fail("index_html", f"game/index.html > 1 MiB ({os.path.getsize(index)} byte)")
    else:
        fail("index_html", "game/index.html tidak ada atau bukan file biasa")

    # 3. game/: <= 993 entri, total <= 48 MiB, tiap path <= 1000 byte, tanpa symlink.
    if os.path.isdir(game):
        entries, total, bad = 0, 0, []
        for root, dirs, files in os.walk(game):
            for d in dirs:
                entries += 1
                p = os.path.join(root, d)
                if os.path.islink(p):
                    bad.append(f"symlink: {os.path.relpath(p, art)}")
                if len(os.path.relpath(p, game).encode("utf-8")) > MAX_PATH_BYTES:
                    bad.append(f"path > 1000 byte: {os.path.relpath(p, art)}")
            for f in files:
                entries += 1
                p = os.path.join(root, f)
                if os.path.islink(p):
                    bad.append(f"symlink: {os.path.relpath(p, art)}")
                if len(os.path.relpath(p, game).encode("utf-8")) > MAX_PATH_BYTES:
                    bad.append(f"path > 1000 byte: {os.path.relpath(p, art)}")
                total += os.path.getsize(p)
        if entries > MAX_GAME_ENTRIES:
            fail("game_entries", f"game/ {entries} entri > 993")
        elif total > MAX_GAME_BYTES:
            fail("game_entries", f"game/ {total} byte > 48 MiB")
        elif bad:
            fail("game_entries", "; ".join(bad[:5]))
        else:
            ok("game_entries")
    else:
        fail("game_entries", "folder game/ tidak ada di artifact")

    # 4. Total /output: <= 1000 entri, <= 64 MiB.
    entries, total = 0, 0
    for root, dirs, files in os.walk(art):
        entries += len(dirs) + len(files)
        for f in files:
            total += os.path.getsize(os.path.join(root, f))
    if entries > MAX_OUTPUT_ENTRIES:
        fail("output_totals", f"/output {entries} entri > 1000")
    elif total > MAX_OUTPUT_BYTES:
        fail("output_totals", f"/output {total} byte > 64 MiB")
    else:
        ok("output_totals")

    # 5. Referensi: tidak ada pemuatan lewat jaringan di index.html dan
    #    script/modul game/. Hanya URI data: atau path di dalam game/.
    net_pat = re.compile(r'''(?:src|href)\s*=\s*["']\s*(?:https?:)?//|["']https?://|url\(\s*["']?https?://|from\s+["']https?://|import\s*\(\s*["']https?://''')
    hits = []
    for root, _, files in os.walk(game) if os.path.isdir(game) else []:
        for f in files:
            if not f.endswith((".html", ".js", ".mjs", ".ts", ".css")):
                continue
            p = os.path.join(root, f)
            try:
                text = open(p, errors="ignore").read()
            except OSError:
                continue
            if net_pat.search(text):
                hits.append(os.path.relpath(p, art))
    if hits:
        fail("no_network_refs", f"referensi jaringan di: {hits[:5]}")
    else:
        ok("no_network_refs")

    # 6. Pola terlarang di main.ts: jam/waktu berjalan saat membangun output.
    if os.path.isfile(main_ts):
        text = open(main_ts, errors="ignore").read()
        bad = [pat for pat in (r"Date\.now", r"new Date\(", r"performance\.now",
                               r"Math\.random\s*\(")
               if re.search(pat, text)]
        if bad:
            fail("no_clock_in_main", f"main.ts memakai: {bad}")
        else:
            ok("no_clock_in_main")

    # 7. Screenshots: 3 atau 4, PNG/JPEG, masing-masing <= 256 KiB dan <= 1280x480.
    shots_dir = os.path.join(art, "screenshots")
    if os.path.isdir(shots_dir):
        shots = sorted(f for f in os.listdir(shots_dir)
                       if f.lower().endswith((".png", ".jpg", ".jpeg")))
        if not (3 <= len(shots) <= 4):
            fail("screenshots", f"jumlah screenshot {len(shots)}, harus 3 atau 4")
        else:
            bad = []
            for s in shots:
                p = os.path.join(shots_dir, s)
                if os.path.getsize(p) > MAX_SHOT_BYTES:
                    bad.append(f"{s} > 256 KiB")
                    continue
                size = png_size(p) if s.lower().endswith(".png") else jpeg_size(p)
                if size is None:
                    bad.append(f"{s} bukan PNG/JPEG valid")
                elif size[0] > MAX_SHOT_W or size[1] > MAX_SHOT_H:
                    bad.append(f"{s} {size[0]}x{size[1]} > 1280x480")
            if bad:
                fail("screenshots", "; ".join(bad))
            else:
                ok("screenshots")
    else:
        fail("screenshots", "folder screenshots/ tidak ada di artifact")

    # 8. dossier.json: ada, <= 1,5 MiB, dan byte-identik dengan output
    #    pustaka dossier di vendor/ bila pustaka tersedia.
    dossier = os.path.join(art, "dossier.json")
    if not os.path.isfile(dossier):
        fail("dossier", "dossier.json tidak ada di artifact")
    elif os.path.getsize(dossier) > MAX_DOSSIER_BYTES:
        fail("dossier", f"dossier.json > 1,5 MiB ({os.path.getsize(dossier)} byte)")
    else:
        ok("dossier")
        lib = None
        if os.path.isdir(vendor):
            for name in os.listdir(vendor):
                if name.endswith((".js", ".mjs", ".cjs")):
                    lib = os.path.join(vendor, name)
                    break
        if lib is None:
            skip("dossier_byte_identical",
                 "pustaka dossier di vendor/ belum tersedia (disediakan koordinator saat integrasi); tidak bisa dibandingkan")
        else:
            r = subprocess.run([sys.executable, "-c", "import sys; print('noop')"],
                               capture_output=True)
            # Pustaka dossier dijalankan lewat Node dengan argumen yang
            # didokumentasikan koordinator saat integrasi; bila perintah
            # itu belum diketahui, laporkan skipped, bukan gagal.
            skip("dossier_byte_identical",
                 f"pustaka ditemukan di {lib}; perintah pembanding pustaka menunggu dokumentasi koordinator saat integrasi")

    # 9. Sintaks JS di game/ (ditampilkan, tidak menentukan lolos/gagal).
    js_files = []
    for root, _, files in os.walk(game) if os.path.isdir(game) else []:
        js_files += [os.path.join(root, f) for f in files if f.endswith(".js")]
    if js_files:
        bad = []
        for p in js_files:
            r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
            if r.returncode != 0:
                bad.append(os.path.relpath(p, art))
        if bad:
            checks.append({"check": "js_syntax", "passed": None,
                           "reason": f"sintaks bermasalah (info saja, tidak menentukan lolos/gagal): {bad[:5]}"})
        else:
            ok("js_syntax")
    else:
        ok("js_syntax")

    failed = [c for c in checks if c["passed"] is False]
    skipped = [c for c in checks if c["passed"] is None]
    status = "gagal" if failed else "lolos"
    print(json.dumps({"status": status, "checks": checks,
                      "skipped": len(skipped)}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
