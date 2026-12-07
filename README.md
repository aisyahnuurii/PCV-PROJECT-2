Proyek 2 – Pengukuran Subjek dan Objek dengan Stereo Camera

Mata kuliah Pengolahan Citra dan Video (PCV). Program mengukur tinggi orang dan panjang / lebar / tinggi objek yang dipegang dalam satuan cm, dari video yang direkam sendiri memakai dua webcam EMEET SmartCam C960 yang dikalibrasi sendiri. Hasilnya dibandingkan dengan single camera dan dengan ukuran asli hasil meteran.

Library: OpenCV (cv2) dan NumPy saja (ditambah modul bawaan Python os dan time).

1. Hasil singkat
Besaran	Asli (cm)	Stereo (cm)	Error stereo	Single (cm)	Error single
Tinggi orang	148,0	147,6	0,3 %	118,9	19,7 %
Panjang objek	12,9	15,0	16,2 %	11,9	7,6 %
Tinggi objek	7,3	8,5	16,7 %	6,7	7,6 %
Lebar objek	7,5	9,5	26,5 %	7,4	1,7 %
Kalibrasi	Nilai
Pasangan foto valid	18
RMS kamera kiri / kanan	0,275 / 0,251 px
RMS stereo	0,299 px (syarat < 1 px terpenuhi)
Baseline hasil kalibrasi	10,54 cm (penggaris: 10,9 cm)
Rata-rata beda baris titik yang sama setelah rectification	0,194 px
FPS pengukuran stereo (1280×720)	sekitar 6,8 – 7,6

Penjelasan lengkap dan catatan kejujuran hasil ada di bagian Evaluasi.

2. Video dan foto

Video hasil (kiri: hasil pengukuran, kanan: peta disparity):

<video src="hasil.mp4" controls width="100%"></video>

Jika video tidak tampil di tempat Anda membaca README ini, buka file hasil.mp4. Video mentah: kiri.mp4 dan kanan.mp4.

Cuplikan 42 detik (fase samping)	Cuplikan 50 detik (fase samping)
hasil 42 detik	hasil 50 detik

Cuplikan 42 detik memperlihatkan bahwa angka per frame bisa meleset (lebar objek terbaca 14,4 cm, padahal 7,5 cm). Itu sebabnya hasil akhir memakai median seluruh frame pada fasenya.

Bukti rectification (garis hijau berjarak 40 px; titik yang sama berada pada garis yang sama di kiri dan kanan):

bukti rectification

Keluaran terminal:

Kalibrasi	Evaluasi
kalibrasi	evaluasi
3. Struktur proyek
p2stereo/
├── 1rekam.py            # ambil foto chessboard + rekam video 2 kamera
├── 2kalibrasi.py        # kalibrasi kamera, kalibrasi stereo, rectification
├── 3ukur_otomatis.py    # disparity, jarak, pengukuran, FPS, evaluasi
├── kalib/kiri, kalib/kanan   # foto chessboard (pasangan bernama sama)
├── kiri.mp4, kanan.mp4       # video stereo mentah
├── kalibrasi.npz             # hasil kalibrasi
├── bukti_rectification.png   # bukti rectification
├── hasil.mp4                 # video hasil (kiri: ukur | kanan: disparity)
├── hasil.csv                 # log per frame
└── 
4. Cara menjalankan
pip install opencv-python numpy
Persiapan. Cetak chessboard, tempel rata di kardus keras. Ukur sisi satu kotak dengan penggaris dan isi KOTAK_CM di 2kalibrasi.py (di proyek ini 2,5 cm, pola 9×6 sudut dalam). Pasang kedua kamera kaku dan sejajar, jangan digeser sampai pengukuran selesai.
python 1rekam.py – tekan SPASI untuk menyimpan pasangan foto chessboard (25–30 pasang, beda posisi, sudut, dan jarak). Tulisan TERDETEKSI harus muncul di kedua kamera.
python 2kalibrasi.py – menghasilkan kalibrasi.npz dan bukti_rectification.png. Periksa RMS stereo < 1 px; foto yang bertanda <-- JELEK sebaiknya dihapus lalu kalibrasi diulang.
python 1rekam.py lagi – tekan R untuk mulai/berhenti merekam kiri.mp4 dan kanan.mp4. Dua detik pertama harus kosong (tanpa orang). Lalu masuk, pegang objek menjulur ke depan (minimal 20 cm di depan badan), tahan sisi depan, kemudian putar 90° dan tahan sisi samping.
Isi ukuran asli di bagian atas 3ukur_otomatis.py (TINGGI_ORANG, OBJEK_*, ASUMSI_JARAK_*), lalu python 3ukur_otomatis.py. Tekan Q untuk berhenti. Tabel evaluasi tercetak di terminal.
5. Proses dan logika program
foto chessboard ──► kalibrasi tiap kamera ──► kalibrasi stereo ──► rectification
                                                                        │
video kiri + kanan ──► rectify ──► disparity (SGBM) ──► peta jarak Z ───┤
                                                                        ▼
                         latar kosong ──► mask orang + mask objek ──► ukuran cm ──► evaluasi
5.1 Pengambilan data (1rekam.py)
Dua kamera dibuka dengan format MJPG 1280×720 dan autofocus dimatikan (fokus yang berubah merusak kalibrasi).
grab() dipanggil untuk kedua kamera dulu, baru retrieve(), supaya selisih waktu kiri-kanan sekecil mungkin.
Deteksi chessboard digambar di salinan gambar, sehingga foto yang disimpan tetap bersih.
Saat merekam, frame diulang bila kamera lambat, sehingga durasi video sama dengan waktu nyata. Ini penting karena fase depan/samping di tahap pengukuran dihitung dari detik video.
5.2 Kalibrasi dan rectification (2kalibrasi.py)
Titik 3D papan dibuat dari grid × KOTAK_CM, sehingga hasil kalibrasi langsung dalam cm.
Sudut chessboard dicari di foto kiri dan kanan, diperhalus dengan cornerSubPix. Pasangan yang gagal terdeteksi di salah satu kamera dilewati.
Error tiap foto dihitung (calibrateCameraExtended); foto di atas 1 px ditandai JELEK.
calibrateCamera per kamera menghasilkan matriks kamera K dan distorsi D.
stereoCalibrate (dengan CALIB_FIX_INTRINSIC) menghasilkan rotasi R dan translasi T antar kamera. Panjang T adalah baseline (10,54 cm).
stereoRectify menghasilkan R1, R2, P1, P2 agar gambar kiri dan kanan sejajar: titik yang sama berada pada baris yang sama, sehingga pencarian pasangan hanya perlu bergerak horizontal.
Bukti rectification: (a) gambar contoh dengan garis horizontal, (b) angka rata-rata beda baris titik chessboard yang sama (0,194 px).
5.3 Disparity dan jarak (3ukur_otomatis.py)
Setiap frame kiri dan kanan di-remap memakai hasil rectification.
StereoSGBM (blockSize 5, 160 level disparity, mode 3-way) menghitung disparity d dalam piksel. Gambar diberi padding 160 px di kiri supaya tepi kiri gambar tetap punya disparity.
Jarak setiap piksel:
Z (cm) = fx × baseline / d          fx = 1147,2 px, baseline = 10,54 cm
Jarak terdekat yang masih terbaca ≈ fx × baseline / 160 ≈ 76 cm.
Kepekaan: pada jarak 248 cm, kesalahan disparity 1 px menggeser Z sekitar 5 cm.
5.4 Mask orang dan objek
Latar = median dari 2 detik pertama video yang kosong (frame kiri, abu-abu, di-blur).
Mask orang: piksel yang berbeda dari latar lebih dari AMBANG = 25, dibersihkan dengan operasi morfologi (OPEN 5×5 membuang bintik, CLOSE 15×15 menutup lubang), lalu diambil komponen/kontur terbesar. Jika tingginya kurang dari 30 % gambar atau data disparity kurang dari 500 piksel, dianggap bukan orang.
Mask objek: di dalam mask orang, objek yang dipegang adalah permukaan paling depan: piksel dengan jarak antara persentil 0,3 dan +6 cm darinya, dibersihkan (OPEN 3×3), lalu diambil komponen terbesar. Objek hanya diterima jika ≥ 15 cm di depan badan.
Jika kepala atau kaki menyentuh tepi gambar, orang ditandai TERPOTONG (kotak berwarna merah).
5.5 Pengukuran ukuran nyata
lebar (cm)  = lebar kotak (px)  × Z / fx
tinggi (cm) = tinggi kotak (px) × Z / fy
Z orang dan Z objek adalah median jarak di dalam masing-masing mask.
Fase depan (5–30 detik): sisi depan menghadap kamera, memberi panjang dan tinggi objek.
Fase samping (35–60 detik): objek diputar 90°, memberi lebar objek (dan tinggi lagi).
Angka akhir adalah median seluruh frame pada fasenya.
Untuk orang dipakai frame yang badannya utuh; bila tidak ada sama sekali, dipakai frame yang terpotong dan diberi catatan di tabel.
5.6 Pembanding single camera

Single camera tidak tahu jarak, jadi jarak diasumsikan (ASUMSI_JARAK_ORANG = 200 cm, ASUMSI_JARAK_OBJEK = 180 cm) lalu dipakai pada rumus yang sama. Kotak pikselnya sama persis dengan kotak stereo; satu-satunya perbedaan adalah nilai Z.

5.7 FPS dan keluaran
FPS dihitung dari selisih waktu antar frame dengan cv2.getTickCount() dan ditulis di pojok kiri atas video.
hasil.mp4 berisi hasil ukur (kiri) dan peta disparity (kanan) berdampingan; hasil.csv berisi log per frame.
6. Evaluasi

Error (%) = |ukur − asli| / asli × 100. Objek yang dipegang berukuran 12,9 × 7,3 × 7,5 cm, tinggi orang 148 cm. Jarak orang terbaca median 248 cm dan objek 224 cm.

Besaran	Asli	Stereo	Selisih	Err %	Single	Selisih	Err %
Tinggi orang	148,0	147,6	−0,4	0,3	118,9	−29,1	19,7
Panjang objek	12,9	15,0	+2,1	16,2	11,9	−1,0	7,6
Tinggi objek	7,3	8,5	+1,2	16,7	6,7	−0,6	7,6
Lebar objek	7,5	9,5	+2,0	26,5	7,4	−0,1	1,7
6.1 Pembahasan
Kalibrasi baik. RMS stereo 0,299 px (< 1 px) dan beda baris 0,194 px. Garis hijau pada gambar bukti menunjukkan titik yang sama berada pada baris yang sama. Baseline 10,54 cm berbeda sekitar 3 % dari hasil penggaris (10,9 cm); jarak antar pusat optik di dalam casing kamera memang sulit diukur dengan penggaris.
Tinggi orang sangat akurat dengan stereo (0,3 %), sedangkan single camera meleset 19,7 %. Penyebabnya jelas: jarak yang diasumsikan 200 cm, padahal jarak sebenarnya (hasil stereo) 248 cm, dan 200/248 = 0,81, sama dengan perbandingan hasil single terhadap stereo (118,9/147,6 = 0,81). Inilah keunggulan stereo: jarak diukur, bukan ditebak.
Pada objek, single tampak lebih baik, tetapi itu kebetulan. Karena kotak pikselnya sama, hasil single = hasil stereo × (180/224) ≈ × 0,80 (15,0 → 12,0; 8,5 → 6,8; 9,5 → 7,6, cocok dengan 11,9; 6,7; 7,4). Jadi jarak asumsi 180 cm yang terlalu pendek (sekitar 20 %) kebetulan menutupi kotak objek yang terlalu besar pada stereo. Jika asumsi jarak benar (224 cm), hasil single sama dengan stereo.
Kemungkinan penyebab objek terbaca terlalu besar (belum diverifikasi): selisih sekitar 2 cm setara ±10 piksel pada jarak 224 cm (1 piksel ≈ 0,195 cm). Dugaan penyebab: tepi objek pada peta disparity melebar akibat blok pencocokan SGBM; dan tangan yang memegang objek ikut masuk mask karena kedalamannya sama dengan objek (cuplikan 42 detik: lebar terbaca 14,4 cm).
Objek terdeteksi hanya di sebagian frame: 685 dari 1102 frame terukur (62 %); orang terdeteksi 999 frame (91 %). Angka per frame berfluktuasi, jadi median dipakai.
6.2 Keterbatasan yang perlu diketahui
Orang terpotong di semua frame (kaki menyentuh tepi bawah gambar), sehingga "tinggi orang" adalah tinggi bagian yang terlihat. Kecocokan 0,3 % belum membuktikan tinggi penuh terukur benar. Rekam ulang dengan seluruh badan (kepala sampai kaki) terlihat dan jarak lebih jauh.
Jarak (Z) belum dibandingkan dengan meteran. Tinggi orang yang cocok hanya bukti tidak langsung.
Mask orang dan objek belum ditampilkan di jendela debug. Keduanya dibuat di dalam fungsi deteksi() (threshold, morfologi, kontur terbesar), tetapi ketentuan proyek meminta keduanya ditampilkan.
FPS single camera belum diukur pada versi ini; hanya FPS stereo yang ditampilkan (±7 FPS pada 1280×720, murni CPU).
Satu video, satu orang, satu objek. Hasil belum diuji ulang pada kondisi lain (jarak, pencahayaan).
6.3 Saran perbaikan
Tampilkan mask orang dan mask objek (dan disparity) dalam satu jendela debug.
Kecilkan kotak objek (erosi beberapa piksel) atau pisahkan tangan dari objek sebelum menghitung ukuran.
Pegang objek lebih jauh dari badan dan hindari menutupinya dengan jari; pilih objek bertekstur.
Gunakan baseline lebih lebar bila ingin akurasi jarak yang lebih tinggi pada jarak 2–3 m.
Turunkan resolusi proses disparity (mis. skala 0,5) bila FPS perlu dinaikkan.
7. Ringkasan file
File	Fungsi utama
1rekam.py	Buka 2 kamera, simpan pasangan foto chessboard (SPASI), rekam video kiri/kanan (R).
2kalibrasi.py	Deteksi sudut, kalibrasi kamera dan stereo, stereoRectify, hitung beda baris, simpan kalibrasi.npz.
3ukur_otomatis.py	Rectify, SGBM, Z = f·B/d, deteksi() (mask orang dan objek), ukuran cm, single camera, FPS, tabel evaluasi, hasil.mp4, hasil.csv.
