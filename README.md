# Pengukuran Dimensi Objek & Tinggi Orang dengan Stereo Kamera (2 Webcam)

Proyek Python + OpenCV yang mengukur **tinggi orang** subjek dan **panjang / lebar / tinggi sebuah objek** menggunakan dua webcam yang dipasang berdampingan (stereo vision). Hasilnya dibandingkan dengan metode **single camera** (satu kamera + asumsi jarak) untuk menunjukkan peran informasi kedalaman.

---

## Daftar Isi
1. [Gambaran Umum](#1-gambaran-umum)
2. [Perangkat & Kebutuhan](#2-perangkat--kebutuhan)
3. [Struktur Folder](#3-struktur-folder)
4. [Tahap 1: Perekaman Data (`1rekam.py`)](#4-tahap-1-perekaman-data-1rekampy)
5. [Tahap 2: Kalibrasi Stereo (`2kalibrasi.py`)](#5-tahap-2-kalibrasi-stereo-2kalibrasipy)
6. [Tahap 3: Pengukuran Otomatis (`3ukur_otomatis.py`)](#6-tahap-3-pengukuran-otomatis-3ukur_otomatispy)
7. [Logika & Rumus](#7-logika--rumus)
8. [Evaluasi](#8-evaluasi)
9. [Keterbatasan & Saran Perbaikan](#9-keterbatasan--saran-perbaikan)
10. [Media (Foto & Video)](#10-media-foto--video)

---

## 1. Gambaran Umum

Alur kerja proyek:

```
[1] Rekam foto chessboard + video  -->  [2] Kalibrasi & rectification  -->  [3] Disparity -> Depth -> Ukur
     (1rekam.py)                             (2kalibrasi.py)                    (3ukur_otomatis.py)
     kalib/kiri, kalib/kanan                 kalibrasi.npz                      hasil.mp4, hasil.csv
     kiri.mp4, kanan.mp4                     bukti_rectification.png            tabel error di terminal
```

Prinsip dasarnya: dua kamera yang sudah dikalibrasi melihat titik yang sama pada posisi horizontal yang berbeda (**disparity**). Dari disparity itu didapat jarak (**depth**), lalu ukuran piksel diubah menjadi ukuran nyata dalam cm.

## 2. Perangkat & Kebutuhan

**Perangkat keras**
- 2 webcam USB (resolusi 1280×720), dipasang sejajar dan kaku (baseline manual ± **10,9 cm**).
- Papan chessboard kalibrasi: **9×6 sudut dalam**, ukuran kotak **2,5 cm**, ditempel pada permukaan datar.
- Objek yang akan diukur (dimensi nyata sudah diukur manual dengan penggaris).

**Perangkat lunak**
- Python 3.x (diuji di Windows, Python 3.14)
- Library:

```bash
pip install opencv-python numpy
```

>  `1rekam.py` memakai backend `cv2.CAP_DSHOW` (khusus Windows). Di Linux/macOS hapus argumen tersebut.

## 3. Struktur Folder

```
p2stereo/
├── 1rekam.py                # ambil foto kalibrasi + rekam video
├── 2kalibrasi.py            # kalibrasi kamera & stereo, cek rectification
├── 3ukur_otomatis.py        # ukur otomatis dari video
├── kalib/
│   ├── kiri/                # 000.png, 001.png, ... (hasil 1rekam.py)
│   └── kanan/
├── kiri.mp4  kanan.mp4      # video mentah (hasil 1rekam.py)
├── kalibrasi.npz            # parameter kalibrasi (hasil 2kalibrasi.py)
├── bukti_rectification.png  # bukti garis epipolar sejajar
├── hasil.mp4                # video hasil ukur + peta disparity
├── hasil.csv                # data ukur per frame
└
```

---

## 4. Tahap 1: Perekaman Data (`1rekam.py`)

Tujuan: mengambil **pasangan foto chessboard** (untuk kalibrasi) dan **video sinkron** kiri/kanan (untuk pengukuran).

### Cara
1. Pasang kedua webcam, lalu sesuaikan `CAM_KIRI` dan `CAM_KANAN` di bagian atas skrip (default `1` dan `2`).
2. Jalankan:
   ```bash
   python 1rekam.py
   ```
3. Tombol:

   | Tombol | Fungsi |
   |--------|--------|
   | `SPASI` | simpan sepasang foto ke `kalib/kiri` dan `kalib/kanan` |
   | `R` | mulai / berhenti rekam video (`kiri.mp4`, `kanan.mp4`) |
   | `Q` | keluar |

4. **Foto kalibrasi:** tekan `SPASI` hanya saat kedua jendela menampilkan tulisan hijau **TERDETEKSI**. Ambil minimal 10 pasangan (disarankan 25) dengan variasi posisi, jarak, dan kemiringan papan, termasuk di dekat tepi frame.
5. **Video pengukuran:** tekan `R` dan ikuti skenario berikut (sesuai konstanta di `3ukur_otomatis.py`):

   | Detik | Kejadian |
   |-------|----------|
   | 0 – 2 | frame **kosong** tanpa orang (dipakai sebagai latar) |
   | 5 – 30 | objek menghadap depan: ukur **panjang + tinggi** |
   | 35 – 60 | objek diputar 90°: ukur **lebar + tinggi** |

   Objek dipegang menjulur ke depan, minimal 20 cm di depan badan.

### Detail teknis yang dijaga
- Format `MJPG` + resolusi 1280×720, autofocus dimatikan (fokus tetap agar kalibrasi tidak berubah).
- `grab()` kedua kamera dulu baru `retrieve()` agar selisih waktu tangkap sekecil mungkin.
- Video ditulis dengan FPS tetap (15) memakai pengatur waktu, sehingga durasi video sesuai kenyataan.
- Tanda deteksi chessboard hanya digambar pada salinan, foto yang disimpan tetap bersih.


---

## 5. Tahap 2: Kalibrasi Stereo (`2kalibrasi.py`)

Tujuan: mendapatkan parameter internal tiap kamera (K, distorsi D) dan hubungan posisi antar kamera (R, T), lalu membuat peta rectification.

### Cara
```bash
python 2kalibrasi.py
```

### Langkah di dalam skrip
1. **Deteksi sudut chessboard** pada tiap pasangan foto (`findChessboardCorners` + `cornerSubPix` untuk presisi sub-piksel). Pasangan yang gagal terdeteksi di salah satu kamera dilewati.
2. **Cek error per foto** (`calibrateCameraExtended`). Foto dengan error > 1 px diberi tanda `<-- JELEK` agar bisa dibuang.
3. **Kalibrasi tiap kamera** (`calibrateCamera`) menghasilkan `K1, D1, K2, D2`.
4. **Kalibrasi stereo** (`stereoCalibrate`, `CALIB_FIX_INTRINSIC`) menghasilkan `R, T` (rotasi dan translasi kamera kanan terhadap kiri).
5. **Rectification** (`stereoRectify`, `alpha=0`) menghasilkan `R1, R2, P1, P2, Q`, sehingga garis epipolar menjadi horizontal.
6. **Validasi otomatis:**
   - RMS kiri / kanan / stereo (target < 1 px)
   - Baseline hasil kalibrasi dibanding ukuran manual
   - Peringatan jika kamera kiri-kanan tertukar (`P2[0,3] > 0`)
   - Rata-rata selisih baris titik yang sama setelah rectification (idealnya mendekati 0)
7. Menyimpan `kalibrasi.npz` dan `bukti_rectification.png` (garis hijau horizontal sebagai penggaris untuk memeriksa kesejajaran).

### Hasil kalibrasi

| Parameter | Hasil |
|-----------|-------|
| Pasangan valid | 18 |
| RMS kamera kiri / kanan | 0,275 / 0,251 px |
| RMS stereo | 0,299 px (baik jika < 1) |
| Baseline | 10,54 cm (manual 10,9 cm) |
| Rata-rata beda baris | 0,194 px |

![Output kalibrasi](kalibrat.png)

### Bukti rectification
Titik yang sama (mis. sudut papan chessboard) harus berada pada garis hijau yang sama di gambar kiri dan kanan.

![Bukti rectification](bukti_rectification.png)

---

## 6. Tahap 3: Pengukuran Otomatis (`3ukur_otomatis.py`)

Tujuan: memproses `kiri.mp4` dan `kanan.mp4` menjadi ukuran nyata, tanpa menarik kotak manual dan tanpa pause.

### Cara
1. Isi konstanta di bagian atas skrip sesuai pengukuran manual:
   ```python
   TINGGI_ORANG = 148                                   # cm
   OBJEK_PANJANG, OBJEK_TINGGI, OBJEK_LEBAR = 12.9, 7.3, 7.5
   FASE_DEPAN   = (5, 30)    # detik
   FASE_SAMPING = (35, 60)
   ASUMSI_JARAK_ORANG, ASUMSI_JARAK_OBJEK = 200.0, 180.0   # untuk single camera
   ```
2. Jalankan (butuh `kalibrasi.npz`, `kiri.mp4`, `kanan.mp4` di folder yang sama):
   ```bash
   python 3ukur_otomatis.py
   ```
3. Tekan `Q` untuk berhenti lebih awal. Keluaran:
   - `hasil.mp4`: kiri = hasil ukur, kanan = peta disparity
   - `hasil.csv`: jarak, lebar, tinggi (stereo dan single) per frame
   - Tabel error di terminal

### Pipeline per frame
1. **Rectify** kedua frame memakai peta dari `kalibrasi.npz`.
2. **Disparity** dengan `StereoSGBM` (mode 3WAY, `numDisparities=160`). Gambar diberi padding di kiri supaya tepi kiri tetap punya disparity.
3. **Depth** per piksel: `Z = fx · B / d`.
4. **Deteksi orang:** selisih kecerahan terhadap latar (median frame kosong 2 detik pertama), dibersihkan morfologi, lalu diambil *connected component* terbesar. Jarak orang = median depth di area tersebut.
5. **Deteksi objek:** bagian tubuh yang paling dekat kamera (persentil 0,3% depth, jendela 6 cm), diambil komponen terbesar. Dianggap objek hanya jika **> 15 cm lebih dekat** dari badan.
6. **Konversi ke cm:**
   - Stereo: `ukuran = piksel × Z / f` dengan Z dari disparity
   - Single: `ukuran = piksel × Z_asumsi / f` dengan Z tetap yang ditebak
7. **Deteksi terpotong:** bila kepala/kaki menyentuh tepi gambar, frame ditandai (kotak merah) dan tinggi orang hanya dihitung dari frame yang utuh jika ada.
8. **Agregasi:** nilai akhir = **median** dari frame pada fase yang sesuai (depan: panjang + tinggi; samping: lebar + tinggi), lalu dihitung error terhadap ukuran manual.

### Cuplikan hasil
![Frame fase depan](hasil1.png)
![Frame fase samping](hasil2.png)

---

## 7. Logika & Rumus

**Model kamera pinhole.** Objek setinggi `H` pada jarak `Z` tampil setinggi `h` piksel:

```
h = f · H / Z      ->      H = h · Z / f
```

Kalau `Z` tidak diketahui (single camera), `Z` harus ditebak. Kesalahan tebakan langsung menjadi kesalahan ukuran dengan persentase yang sama.

**Stereo disparity.** Setelah rectification, titik yang sama berada pada baris yang sama dan hanya berbeda posisi horizontal `d = xL - xR`:

```
Z = f · B / d
```

`f` = fokus dalam piksel (dari `P1[0,0]`), `B` = baseline (`-P2[0,3] / P2[0,0]`).

**Mengapa rectification penting?** Pencarian pasangan titik cukup dilakukan sepanjang satu baris, sehingga `StereoSGBM` jauh lebih cepat dan akurat. Rata-rata beda baris 0,194 px menunjukkan syarat ini terpenuhi.

**Mengapa objek = bagian terdepan?** Saat objek dipegang menjulur, objek menjadi bagian terdekat dari kamera. Segmentasi berdasarkan depth lebih kuat daripada warna karena tidak perlu tahu bentuk atau warna objek.

**Mengapa median?** Disparity sering memiliki lubang dan derau (terlihat pada peta disparity). Median tahan terhadap outlier, sehingga lebih stabil dibanding rata-rata.

---

## 8. Evaluasi

### 8.1 Kualitas kalibrasi
Semua indikator bagus: RMS stereo 0,299 px (< 1 px), beda baris 0,194 px, baseline 10,54 cm vs manual 10,9 cm (selisih ± 3%, wajar karena pengukuran manual ). Kalibrasi **bukan** sumber error utama.

### 8.2 Hasil pengukuran

| Besaran | Asli (cm) | Stereo (cm) | Err % | Single (cm) | Err % |
|---------|-----------|-------------|-------|-------------|-------|
| Tinggi orang | 148,0 | 147,6 | 0,3 | 118,9 | 19,7 |
| Panjang objek | 12,9 | 15,0 | 16,2 | 11,9 | 7,6 |
| Tinggi objek | 7,3 | 8,5 | 16,7 | 6,7 | 7,6 |
| Lebar objek | 7,5 | 9,5 | 26,5 | 7,4 | 1,7 |

Jarak terukur stereo saat pengambilan: orang ± 248 cm, objek ± 223 cm.

![Tabel error di terminal](err.png)

### 8.3 Analisis

**Tinggi orang.**
- Stereo (0,3%) tampak sangat akurat, tetapi hasil ini perlu dibaca hati-hati: pada video orang berdiri ± 2,5 m dan kakinya **terpotong** di bawah frame, sehingga yang terukur adalah bagian terlihat saja. Nilai yang mendekati 148 cm sebagian dipengaruhi kebetulan geometri (tinggi frame pada jarak tersebut), bukan bukti tinggi penuh terukur. Program sudah menandai kondisi ini dengan kotak merah dan catatan di terminal.
- Single 19,7%: error ini hampir persis sama dengan kesalahan asumsi jarak (asumsi 200 cm vs nyata ± 248 cm, selisih ± 19%). Ini mengonfirmasi bahwa error single camera berasal dari tebakan jarak.

**Objek kecil.**
- Stereo justru lebih buruk (16–27%) daripada single. Penyebab yang paling mungkin:
  1. **Bounding box terlalu besar.** Mask objek berasal dari peta disparity (block 5×5, SGBM menghaluskan tepi) plus operasi morfologi, sehingga jari/tepi ikut masuk dan kotak lebih besar dari objek. Pada objek ± 10 cm, selisih beberapa piksel saja sudah menjadi beberapa persen.
  2. **Single "kebetulan" bagus.** Asumsi 180 cm lebih kecil dari jarak nyata ± 223 cm (≈ 19% lebih kecil), sehingga mengecilkan hasil dan secara kebetulan mengoreksi box yang terlalu besar. Error kecil single pada objek **bukan** tanda metodenya lebih baik: jika jarak objek berubah, hasilnya akan langsung melenceng.
  3. **Resolusi disparity pada jarak ± 2,2 m.** Dengan baseline ± 10,5 cm, kesalahan 1 piksel disparity berarti beberapa cm pada depth, dan objek kecil sulit mendapat disparity stabil.
- Lebar objek paling buruk (26,5%): setelah diputar 90° sisi sempit objek hanya memiliki sedikit piksel, sehingga pengaruh box yang membesar paling terasa.

**Kesimpulan evaluasi:** sistem stereo sudah berfungsi (kalibrasi baik, depth masuk akal, ukuran badan akurat), keunggulan utamanya adalah **tidak bergantung asumsi jarak**. Akurasi pada objek kecil masih dibatasi kualitas segmentasi dan resolusi depth, bukan kalibrasi.

---

## 9. Keterbatasan & Saran Perbaikan

| Masalah | Saran |
|---------|-------|
| Box objek terlalu besar | Perkecil mask (erode), pakai kontur/`minAreaRect` pada gambar warna di dalam area depth, atau hitung ukuran dari persentil piksel (mis. 5–95%) |
| Depth objek kecil kasar | Dekatkan objek (± 1 m), perbesar baseline, atau naikkan resolusi |
| Orang terpotong | Mundurkan kamera / jauhkan orang agar kepala dan kaki masuk frame |
| FPS rendah (± 6–8 FPS) karena SGBM 3WAY di 720p | Turunkan resolusi, kecilkan `NUM_DISP`, atau gunakan `STEREO_SGBM_MODE_HH4` / GPU |
| Pencahayaan terang di jendela (overexposed) | Atur exposure tetap agar tekstur tetap terlihat |
| Kamera cuma 1 | antri |

---

## 10. Media (Foto & Video)


| Konten | Lokasi |
|--------|--------|
| Foto setup kamera | `cam.jpeg` |
| Output kalibrasi | `kalibrat.png` |
| Bukti rectification | `bukti_rectification.png` |
| Frame hasil ukur (depan) | `hasil1.png` |
| Frame hasil ukur (samping) | `hasil2.png` |
| Tabel error | `err.png` |

**Video:**
- Video mentah (`kiri.mp4`, `kanan.mp4`): [GANTI_DENGAN_LINK_GOOGLE_DRIVE]([https://drive.google.com/](https://drive.google.com/drive/folders/1x5EVGSW11d597WFH5byhfsqQUWO0CP6W?usp=sharing))
- Video hasil (`hasil.mp4`): [GANTI_DENGAN_LINK_GOOGLE_DRIVE](h[ttps://drive.google.com/](https://drive.google.com/drive/folders/1x5EVGSW11d597WFH5byhfsqQUWO0CP6W?usp=sharing))
- Dataset foto kalibrasi (`kalib/`): [GANTI_DENGAN_LINK_GOOGLE_DRIVE]([https://drive.google.com/](https://drive.google.com/drive/folders/1x5EVGSW11d597WFH5byhfsqQUWO0CP6W?usp=sharing))


---

## Ringkasan Perintah

```bash
pip install opencv-python numpy
python 1rekam.py            # foto kalibrasi (SPASI) + rekam video (R)
python 2kalibrasi.py        # hasilkan kalibrasi.npz
python 3ukur_otomatis.py    # hasilkan hasil.mp4, hasil.csv, dan tabel error
```
