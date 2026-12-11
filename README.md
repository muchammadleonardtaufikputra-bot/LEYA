# LEYA 🦁

**LEYA — Leon's Electronic Youth Assistant**

Asisten AI suara pribadi untuk Windows: HUD bergaya sci-fi dengan singa emas
"Singa Gelap" di tengahnya, bisa diajak ngobrol pakai suara (Gemini Live),
punya bubble mengambang, memori jangka panjang, dan berbagai tools untuk
mengendalikan komputer.

## Cara menjalankan

Butuh **Windows** dan **Python 3.13**.

1. Clone / download repo ini, lalu masuk ke foldernya:
   ```bat
   cd LEYA
   ```
2. Install dependensi:
   ```bat
   py -3.13 -m pip install -r requirements.txt
   ```
3. Siapkan API key Gemini kamu sendiri (gratis dari
   [Google AI Studio](https://aistudio.google.com/apikey)):
   - Salin `config/api_keys.example.json` menjadi `config/api_keys.json`
   - Buka `config/api_keys.json`, ganti `ISI_API_KEY_KAMU_DI_SINI`
     dengan API key kamu.
   - ⚠️ File `config/api_keys.json` berisi key pribadi — **jangan pernah
     di-commit / di-upload**. File itu sudah masuk `.gitignore`.
4. Jalankan:
   ```bat
   py -3.13 main.py
   ```
   Atau double-click `LEYA.bat` untuk menjalankan HUD + bubble sekaligus.

## Catatan

- Tanpa API key, aplikasi membuka layar setup untuk memasukkan key.
- Data pribadi (memori, rutinitas, sesi WhatsApp, sertifikat TLS dashboard)
  dibuat otomatis saat aplikasi jalan dan semuanya sudah masuk `.gitignore`,
  jadi tidak akan ikut ter-commit.
- Model wajah/tangan di folder `models/` adalah model pihak ketiga dengan
  lisensinya masing-masing (lihat file `LICENSE-*` dan `NOTICE.md` di sana).

## Kredit & lisensi

Berdasarkan **Mark-LVIII oleh FatihMakes**, lisensi **CC BY-NC 4.0**,
**dimodifikasi** (diganti nama menjadi LEYA, tema HUD singa, bubble, dan
penyesuaian lain). File `LICENSE` asli dipertahankan apa adanya.

Penggunaan hanya untuk tujuan **non-komersial**, sesuai lisensi CC BY-NC 4.0.
