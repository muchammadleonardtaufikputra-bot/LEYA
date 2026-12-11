# PORTAL CINCIN HEXAGON — Model Tengah HUD Baru

Tengah HUD lu sekarang **PORTAL** — cincin berlapis + hexagon di tengah,
sesuai referensi yang lu pilih (bukan REACTOR, bukan FACE lagi).

## Yang berubah

- **Model tengah baru "PORTAL"**: cincin konsentris berlapis (arc
  tersegmentasi yang berputar, cincin putus-putus yang berlawanan arah,
  orbit titik-titik bercahaya), **dua hexagon** yang berputar berlawanan
  arah + tiga hexagon kecil yang mengorbit, 60 voice bar yang berdenyut
  ikut suara lu, dan cahaya inti yang "bernapas". Teks nama asisten di
  atas, **"LEYA"** di bawah — semua digambar pakai QPainter, kayak model
  lama. Warna tetap **cyan**, sesuai tema.
- **Jadi default**: instalasi baru langsung tampil PORTAL. FACE, REACTOR,
  dan ARC CORE tetap ada — tidak ada yang dihapus.
- **Animasi ikut state**: pelan saat IDLE, lebih cepat + lebih terang
  saat LISTENING/SPEAKING/THINKING, redup saat MUTE (sama kayak model
  lama).
- Yang lain tidak berubah: warna cyan tetap, nama **FATIR** tetap,
  branding **LEYA** tetap, bubble tetap, suara/engine tetap.

## Cara pasang

1. Tutup Jarvis dulu.
2. Extract zip ini ke `C:\Users\user\` (timpa folder `LEYA`
   yang lama).
3. Jalanin kayak biasa:
   ```
   cd C:\Users\user\LEYA
   py -3.13 main.py
   ```

## Cara ganti model tengah (kalau mau coba yang lain)

Paling gampang, di HUD-nya langsung:

- Klik tombol **LOOK** di bar bawah → **CENTRE** → pilih
  **PORTAL / ARC CORE / REACTOR / FACE**. Langsung berubah, tersimpan
  otomatis.
- Atau klik tombol **HUD: PORTAL RINGS** di HUD — tiap klik pindah ke
  model berikutnya (PORTAL → ARC CORE → FACE → REACTOR → PORTAL...).

Cara manual (kalau mau edit file): buka
`C:\Users\user\LEYA\config\api_keys.json`, cari baris
`"hud_style"`, ubah nilainya jadi `"portal"` (atau `"face"`,
`"core"` buat REACTOR, `"deck"` buat ARC CORE), simpan, restart
Jarvis. Hati-hati: file itu juga berisi API key lu — jangan dishare
ke siapa pun.

## Cara balik ke FACE

Settings → LOOK → CENTRE → **FACE**. Beres, tidak perlu install
ulang apa pun.

## Batasan (jujur aja)

- Belum dites di laptop Leon — ini dites di sandbox pakai stub
  (impor + logika jalan, gambarnya belum dilihat mata). Kalau ada yang
  aneh (misal portal tidak muncul atau tampilan pecah), screenshot-in
  ke Muse.
- Portal digambar 2-D pakai QPainter seperti ARC CORE — bukan model 3-D
  beneran. Jadi hexagon-nya datar, bukan kepala 3-D kayak FACE.
- Kalau mau balik ke sebelum portal: pakai zip LEYA versi lama (versi LEYA + FACE, sebelum portal).
