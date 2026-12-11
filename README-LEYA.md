# LEYA

**LEYA = Leon's Electronic Youth Assistant.** Asisten suara FATIR, jalan di laptop Windows (Python 3.13, PyQt6, Gemini Live).

## Nama proyek

- Nama sistem: **LEYA**
- Nama asisten: **FATIR** (tetap)
- Nama folder: **LEYA** — jalankan dari `C:\Users\user\LEYA`
- Dulu proyek ini bernama lain. Nama lama itu sudah tidak dipakai lagi di mana pun di folder ini — kecuali di file `LICENSE` dan satu baris credit di `README.md` (lihat bawah), yang sengaja dipertahankan karena syarat lisensi CC BY-NC 4.0.

## Tema HUD: Singa Gelap

- Tengah HUD: **SINGA** — singa chibi bersurai emas, digambar pakai QPainter. Mata amber menyala, napas pelan, kedip tiap beberapa detik, mulut kebuka dikit pas SPEAKING, meredup pas MUTE.
- Aksen utama: **EMAS** `#ffc233`. Cyan lama masih bisa dipilih lagi lewat pengaturan warna.
- CENTRE lain tetap ada: **PORTAL** (cincin hexagon), ARC CORE, REACTOR, FACE. Ganti di Settings → LOOK → CENTRE.

## Cara pasang

1. Tutup FATIR/LEYA yang lagi jalan.
2. Extract zip ini ke `C:\Users\user\` (timpa folder `LEYA` yang lama).
3. Jalankan:
   ```
   cd C:\Users\user\LEYA
   py -3.13 main.py
   ```

## Cara revert (balik ke sebelum rename)

Pakai zip LEYA versi sebelumnya (versi sebelum folder ini di-rename dari nama lama). Extract ke `C:\Users\user\`, jalanin `py -3.13 main.py` lagi.

## Yang TIDAK berubah

- `config/api_keys.json` TIDAK diubah sama sekali (API key Leon aman).
- Engine/suara (Gemini Live), bubble v2, dan semua perilaku tombol/settings tetap sama.

## Lisensi

Proyek ini turunan dari karya asli FatihMakes, lisensi **CC BY-NC 4.0** (non-komersial). File `LICENSE` wajib dipertahankan utuh. Atribusi ada di `README.md`.
