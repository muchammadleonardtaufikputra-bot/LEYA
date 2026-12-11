# FATIR Bubble v2 — Bubble Nyatu ke Dalam Jarvis (Satu Aplikasi)

Dulu (v1) bubble itu file terpisah (`bubble.py` + `fatir.bat`) yang harus
dijalankan sendiri — makanya waktu Leon cuma menjalankan `main.py`, bubble
tidak pernah muncul. Sekarang (v2) bubble sudah **menyatu ke dalam
LEYA**: satu aplikasi, satu proses, satu perintah jalanin.

## Cara pasang (baca dulu sebelum extract)

> **Backup dulu!** Di folder `C:\Users\user\LEYA`, copy file
> `gui\window.py` jadi `gui\window.py.bak`. Kalau ada apa-apa, tinggal
> balikin nama file itu dan semuanya kembali seperti semula.

1. Tutup Jarvis dulu (klik X di HUD) kalau sedang jalan.
2. Extract `fatir-bubble-v2.zip` ke `C:\Users\user\LEYA`
   (timpa kalau ditanya — yang ketimpa cuma `gui\window.py`).
3. Isi zip ini:
   - `gui\bubble.py` — file BARU (bubble yang sudah menyatu)
   - `gui\window.py` — file LAMA + 5 metode bubble (yang lain tidak diubah)
   - `README-INTEGRASI.md` — file ini
4. **`main.py` TIDAK diubah** — tidak ada di zip ini.
5. File v1 sudah tidak dipakai lagi: hapus `bubble.py` dan `fatir.bat`
   di folder utama LEYA (yang di dalam folder `gui\` jangan
   dihapus — itu yang baru). **Jangan jalankan `fatir.bat` lagi** —
   dia menjalankan bubble v1 yang terpisah, nanti bubble jadi dobel.
6. `bubble_config.json` (posisi + ukuran bubble) TIDAK ada di zip ini,
   jadi kalau Leon sudah punya dari v1, file itu aman tidak ketimpa.
   v2 membaca file yang sama di `C:\Users\user\LEYA\bubble_config.json`.

## Cara jalanin

Sama seperti biasa, tidak ada perintah baru:

```
cd C:\Users\user\LEYA
py -3.13 main.py
```

## Perilaku

| Yang Leon lakukan | Yang terjadi |
|---|---|
| Jalankan `py -3.13 main.py` | HUD utuh tampil seperti biasa, bubble TIDAK tampil |
| Klik minimize (_) di HUD | HUD hilang, bubble muncul (pojok kanan bawah) |
| Klik bubble | HUD kembali utuh ke depan, bubble menghilang |
| Minimize lagi | Bubble muncul lagi |
| Klik kanan bubble | Menu: Tampilkan HUD / Mute-Unmute (F4) / Ukuran bubble / Keluar |
| Klik X di HUD | Seluruh aplikasi keluar, termasuk bubble |
| Klik "Keluar" di menu bubble | Seluruh aplikasi keluar |
| Drag bubble | Bubble pindah, posisinya tersimpan otomatis |

- Titik di bubble: **hijau** = mic hidup, **kuning** = mic di-mute (F4).
- Kalau HUD diminimize dari keadaan maximized, klik bubble
  mengembalikannya ke maximized juga.
- Sesi suara tetap jalan selama bubble tampil — Jarvis tetap mendengarkan
  dan bisa dipanggil, cuma layarnya saja yang jadi bubble.

## Batasan (jujur aja)

- Klik bubble TIDAK menyalakan mic otomatis — mic tetap dikontrol HUD
  (Gemini Live / tombol F4). Bubble cuma menampilkan/menyembunyikan HUD.
- Bubble adalah satu-satunya jalan kembali saat HUD tersembunyi — tidak
  ada tombol di taskbar. Kalau bubble hilang dari layar (misal kena
  Win+D), tekan Win+D sekali lagi. Kalau tetap tidak ada, tutup lewat
  Task Manager (cari python.exe yang menjalankan main.py) lalu jalankan
  `py -3.13 main.py` lagi.
- Kalau HUD diminimize dari mode fullscreen (F11), klik bubble
  mengembalikannya ke ukuran normal (bukan fullscreen). Tekan F11 lagi
  kalau mau fullscreen.
- Di game fullscreen tertentu, Windows tidak mengizinkan window lain
  merebut fokus — bubble tetap kelihatan, tapi HUD mungkin baru muncul
  setelah gamenya di-alt-tab dulu.
- Bubble tidak dites di laptop Leon — baru dites logikanya (31 tes lolos
  dengan Qt tiruan). Kalau ada yang aneh, kirim screenshot/error-nya.

## Kalau mau balik ke semula (revert)

1. Tutup Jarvis.
2. Hapus `gui\bubble.py`.
3. Hapus `gui\window.py`, lalu ganti nama `gui\window.py.bak`
   menjadi `gui\window.py`.
4. Jalankan `py -3.13 main.py` seperti biasa — kembali ke LEYA
   asli tanpa bubble.
