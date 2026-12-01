# Lane — Make the best arcade game (best-arcade-game-20261201-2000)

Penugasan: `assignments/2026-12-01/muse-3.md` di repo koordinasi
https://github.com/karyawanrizky1/lane-coordination, 1 Desember 2026.
Tantangan dibuka 2 Desember 2026, 03:00 WIB; tutup 3 Desember 2026,
03:00 WIB. Target koordinator: lane selesai SEBELUM 2 Desember 2026,
03:00 WIB supaya dispatch bisa mulai saat dibuka. Dispatch ditahan
sampai tantangan dibuka, karena sesi build yang dimulai sebelum
pembukaan tidak bisa dimasukkan.

## Ringkasan aturan tantangan

Game arcade HTML5 terbaik. Game statis, tanpa jaringan, dimainkan
dengan keyboard dan mouse di Chrome desktop, orisinal dan lengkap.
Tangkapan layar harus menampilkan: skor di atas, nyawa/kredit di
sudut, nomor ronde/gelombang, dan layar game over dengan skor akhir.

Program (main.ts di root repo, Node 22): (1) salin game/ dan
screenshots/ ke /output; (2) tulis /output/dossier.json memakai
pustaka dossier di folder vendor/ (jangan diubah, jangan tulis ulang).

Batas: game/ maks 993 file/dir, total 48 MiB, tiap path maks 1000
byte UTF-8, game/index.html maks 1 MiB. Total /output maks 1000
entri dan 64 MiB. Screenshot 3–4, PNG/JPEG, masing-masing maks
256 KiB dan 1280x480 piksel, pertama menurut nama adalah sampul,
asli dari kode game, tidak diedit/dipinjam. dossier.json maks
1,5 MiB, byte-identik dengan output pustaka dossier dari game/ dan
screenshots/. Referensi hanya URI data: atau path di dalam game/;
bare specifier hanya lewat import map. Pustaka di-vendor sebagai
*.min.js di bawah vendor/.

Deterministik: dua kali jalan bersih menghasilkan output identik
byte per byte. Tanpa jam/waktu saat membangun output. Tangkapan
layar harus bisa direproduksi identik di dua run bersih (hindari
acak tanpa seed tetap). Game orisinal, jangan menyalin game komersial.

Tidak ada kit referensi — aturan lengkap ada di penugasan. Pustaka
dossier di folder vendor/ disediakan koordinator saat integrasi
(salinan asli, byte-identik dengan salinan grader). Lane ini merujuk
pustaka vendor lewat path dan TIDAK menulis ulang pustaka itu atau
menuliskan string skema dossier di prompt.

Agen coding: Codex 0.170.0. Secret workflow: CODING_API_KEY dan
CODING_API_BASE_URL — hanya sebagai
`${{ secrets.CODING_API_KEY }}` dan
`${{ secrets.CODING_API_BASE_URL }}`; koordinator memetakan ke
secret nyata saat integrasi; nilainya tidak pernah ditulis di lane.

Repo tujuan (penugasan): https://github.com/rizkysnell23/coding-lanes.
Repo lane ini: https://github.com/rizkysnell23/muse-3-lane.

## File lane

1. `prompt-best-arcade-game-20261201-2000.txt` — prompt agen coding.
2. `.github/workflows/build-entry.yml` — workflow GitHub Actions.
3. `verify-best-arcade-game-20261201-2000.py` — verifier artifact.
4. `dispatch-best-arcade-game-20261201-2000.py` — dispatch build (satu proses aktif per lane; token dari env GITHUB_TOKEN).
5. `poll-best-arcade-game-20261201-2000.py` — koleksi artifact (satu proses per file state).
6. `process-best-arcade-game-20261201-2000.py` — proses per item, berhenti di `result-<id>.json`.
7. `build-chunks-best-arcade-game-20261201-2000.py` — bagi item kerja jadi chunk berisi 15.
8. `LANE-best-arcade-game-20261201-2000.md` — dokumen ini.

## Urutan menjalankan

1. `python3 build-chunks-best-arcade-game-20261201-2000.py --items items.json --queue queue.json --chunk-size 15`
2. `GITHUB_TOKEN=... python3 dispatch-best-arcade-game-20261201-2000.py --queue queue.json --state dispatch-state.json --owner rizkysnell23 --repo muse-3-lane`
3. Tunggu run GitHub Actions selesai (dispatch DITAHAN sampai tantangan dibuka 2 Des 03:00 WIB).
4. `GITHUB_TOKEN=... python3 poll-best-arcade-game-20261201-2000.py --state dispatch-state.json --out-dir artifacts --owner rizkysnell23 --repo muse-3-lane`
5. `python3 process-best-arcade-game-20261201-2000.py --item-id <id> --artifact-dir artifacts/<id> --verifier verify-best-arcade-game-20261201-2000.py --out result-<id>.json`

## Cara memverifikasi lane

1. Push semua file ke repo publik.
2. Jalankan workflow sekali manual (workflow_dispatch) untuk satu item uji.
3. Periksa run hijau; unduh artifact-nya.
4. Jalankan verifier pada artifact uji; pastikan lolos.
5. Jalankan chunking pada daftar uji kecil; pastikan antrean tertulis atomik dan tanpa duplikat.

Hasil yang diharapkan: run hijau, verifier lolos, antrean tanpa duplikat.

## Blocker yang diketahui

- Secret CODING_API_KEY / CODING_API_BASE_URL dipetakan koordinator saat integrasi — tidak ada di repo lane ini, jadi test build Codex di repo ini tidak bisa jalan sampai secret itu dipasang koordinator.
- Pustaka dossier di vendor/ disediakan koordinator saat integrasi — cek dossier byte-identical di verifier dilaporkan "skipped" sampai pustaka itu tersedia.
- Repo tujuan di penugasan (rizkysnell23/coding-lanes) berbeda dari repo lane ini (rizkysnell23/muse-3-lane) — koordinator yang memutuskan ke mana lane diintegrasikan.
