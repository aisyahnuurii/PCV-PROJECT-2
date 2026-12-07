"""Versi OTOMATIS (tanpa tarik kotak, tanpa pause).

Saat merekam: 3 detik pertama frame KOSONG (tanpa orang), lalu masuk.
Pegang objek menjulur ke depan, minimal 20 cm di depan badan.
Tekan Q untuk berhenti.
"""
import os
import cv2
import numpy as np

# ---- isi sesuai pengukuran manual (cm) ----
TINGGI_ORANG = 148
OBJEK_PANJANG, OBJEK_TINGGI, OBJEK_LEBAR = 12.9, 7.3, 7.5
# waktu (detik sejak awal video)
FASE_DEPAN = (5, 30)     # sisi depan menghadap kamera: panjang + tinggi
FASE_SAMPING = (35, 60)  # objek sudah diputar 90 derajat: lebar + tinggi
# Single camera tidak tahu jarak, jadi harus diasumsikan
ASUMSI_JARAK_ORANG, ASUMSI_JARAK_OBJEK = 200.0, 180.0
DETIK_LATAR = 2    # bagian awal video yang masih kosong
AMBANG = 25        # beda kecerahan agar dianggap bukan latar
NUM_DISP = 160     # kelipatan 16; naikkan kalau subjek sangat dekat

k = np.load("kalibrasi.npz")
ukuran = (int(k["lebar"]), int(k["tinggi"]))
P1, P2 = k["P1"], k["P2"]
fx, fy = P1[0, 0], P1[1, 1]
baseline = -P2[0, 3] / P2[0, 0]
map1 = cv2.initUndistortRectifyMap(k["K1"], k["D1"], k["R1"], P1, ukuran, cv2.CV_32FC1)
map2 = cv2.initUndistortRectifyMap(k["K2"], k["D2"], k["R2"], P2, ukuran, cv2.CV_32FC1)

sgbm = cv2.StereoSGBM_create(
    minDisparity=0, numDisparities=NUM_DISP, blockSize=5,
    P1=8 * 25, P2=32 * 25, disp12MaxDiff=1, uniquenessRatio=10,
    speckleWindowSize=100, speckleRange=2, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)


def terbesar(mask):
    """Komponen terbesar dari sebuah mask: (mask, x, y, w, h) atau None."""
    n, label, stat, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if n < 2:
        return None
    i = 1 + np.argmax(stat[1:, cv2.CC_STAT_AREA])
    return (label == i, *(int(v) for v in stat[i, :4]))


def abu(img):
    return cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)


def deteksi(img, latar, depth):
    """Orang = area terbesar yang beda dari latar. Objek = bagian paling depan."""
    beda = (cv2.absdiff(abu(img), latar) > AMBANG).astype(np.uint8)
    beda = cv2.morphologyEx(beda, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    beda = cv2.morphologyEx(beda, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    org = terbesar(beda)
    if org is None:
        return None, None, False
    mask, x, y, w, h = org
    valid = depth[mask & (depth > 0)]
    if h < img.shape[0] * 0.3 or valid.size < 500:    # terlalu kecil = bukan orang
        return None, None, False
    z = float(np.median(valid))
    orang = (x, y, w, h, z)
    terpotong = y <= 2 or y + h >= img.shape[0] - 2     # kepala / kaki menyentuh tepi gambar

    dekat = np.percentile(valid, 0.3)
    depan = mask & (depth >= dekat) & (depth < dekat + 6)
    ob = terbesar(cv2.morphologyEx(depan.astype(np.uint8), cv2.MORPH_OPEN,
                                   np.ones((3, 3), np.uint8)))
    objek = None
    if ob is not None:
        m, ox, oy, ow, oh = ob
        zo = float(np.median(depth[m & (depth > 0)]))
        if z - zo > 15 and m.sum() > 100:            # harus jelas di depan badan
            objek = (ox, oy, ow, oh, zo)
    return orang, objek, terpotong


cap1, cap2 = cv2.VideoCapture("kiri.mp4"), cv2.VideoCapture("kanan.mp4")
fps_asli = cap1.get(cv2.CAP_PROP_FPS) or 15

# latar = median frame kosong di awal video
awal = []
for _ in range(int(DETIK_LATAR * fps_asli)):
    ok1, a = cap1.read()
    ok2, _b = cap2.read()
    if not (ok1 and ok2):
        raise SystemExit("Video terlalu pendek")
    awal.append(abu(cv2.remap(a, *map1, cv2.INTER_LINEAR)))
latar = np.median(awal, axis=0).astype(np.uint8)
keluaran, data = None, []
t0 = cv2.getTickCount()

while True:
    ok1, a = cap1.read()
    ok2, b = cap2.read()
    if not (ok1 and ok2):
        break
    a = cv2.remap(a, *map1, cv2.INTER_LINEAR)
    b = cv2.remap(b, *map2, cv2.INTER_LINEAR)

    # padding kiri supaya tepi kiri gambar tetap punya disparity
    ga, gb = (cv2.copyMakeBorder(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY), 0, 0, NUM_DISP, 0,
                                 cv2.BORDER_CONSTANT) for i in (a, b))
    disp = sgbm.compute(ga, gb)[:, NUM_DISP:].astype(np.float32) / 16
    depth = np.zeros_like(disp)
    depth[disp > 1] = fx * baseline / disp[disp > 1]     # Z = f.B / d

    tampil = a.copy()
    baris = []
    orang, objek, terpotong = deteksi(a, latar, depth)
    for r, nama, z_asumsi, warna in zip(
            (orang, objek), ("Orang", "Objek"),
            (ASUMSI_JARAK_ORANG, ASUMSI_JARAK_OBJEK), ((0, 255, 0), (0, 200, 255))):
        if r is None:
            baris += [np.nan] * 5
            continue
        x, y, w, h, z = r
        if nama == "Orang" and terpotong:                       # tetap diukur, tapi diberi tanda
            warna = (0, 0, 255)
            cv2.putText(tampil, "TERPOTONG: tinggi = bagian terlihat saja", (10, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        lebar, tinggi = w * z / fx, h * z / fy                  # stereo
        lebar1, tinggi1 = w * z_asumsi / fx, h * z_asumsi / fy  # single
        baris += [z, lebar, tinggi, lebar1, tinggi1]
        cv2.rectangle(tampil, (x, y), (x + w, y + h), warna, 2)
        for j, teks in enumerate((
                f"{nama} Z={z:.0f}cm",
                f"stereo L={lebar:.1f} T={tinggi:.1f}",
                f"single L={lebar1:.1f} T={tinggi1:.1f}")):
            cv2.putText(tampil, teks, (x, max(60, y - 52) + 22 * j),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, warna, 2)
    detik = (len(awal) + len(data)) / fps_asli
    data.append(baris + [1 if (orang and terpotong) else 0])
    if FASE_DEPAN[0] <= detik < FASE_DEPAN[1]:
        fase = "DEPAN: panjang + tinggi"
    elif FASE_SAMPING[0] <= detik < FASE_SAMPING[1]:
        fase = "SAMPING: lebar + tinggi"
    else:
        fase = "jeda (tidak dihitung)"
    cv2.putText(tampil, f"{detik:.0f} s  {fase}", (10, 65),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    t1 = cv2.getTickCount()
    fps = cv2.getTickFrequency() / (t1 - t0)
    t0 = t1
    cv2.putText(tampil, f"FPS: {fps:.1f}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

    peta = cv2.applyColorMap(np.clip(disp * 255 / NUM_DISP, 0, 255).astype(np.uint8),
                             cv2.COLORMAP_JET)
    cv2.putText(peta, "DISPARITY", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    gabung = np.hstack([tampil, peta])                  # kiri: hasil ukur | kanan: disparity
    if keluaran is None:
        keluaran = cv2.VideoWriter("hasil.mp4", cv2.VideoWriter_fourcc(*"mp4v"),
                                   fps_asli, (gabung.shape[1], gabung.shape[0]))
    keluaran.write(gabung)
    skala = min(1.0, 1500 / gabung.shape[1])            # hanya untuk tampilan di layar agar muat
    cv2.imshow("Hasil | Disparity", cv2.resize(gabung, None, fx=skala, fy=skala))
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap1.release()
cap2.release()
cv2.destroyAllWindows()
if not data:
    raise SystemExit("Video tidak terbaca")
keluaran.release()

data = np.array(data)
np.savetxt("hasil.csv", data, delimiter=",", fmt="%.2f", comments="", header=",".join(
    f"{o}_{n}" for o in ("orang", "objek")
    for n in ("jarak", "lebar", "tinggi", "lebar_single", "tinggi_single")) + ",orang_terpotong")

print(f"\n{'Besaran':14}{'Asli':>8}{'Stereo':>9}{'Err%':>7}{'Single':>9}{'Err%':>7}")
waktu = (len(awal) + np.arange(len(data))) / fps_asli
depan = (waktu >= FASE_DEPAN[0]) & (waktu < FASE_DEPAN[1])
samping = (waktu >= FASE_SAMPING[0]) & (waktu < FASE_SAMPING[1])
semua = np.ones(len(data), bool)
potong = data[:, 10] == 1
utuh = ~potong & ~np.isnan(data[:, 2])
if utuh.any():                      # pakai frame yang badannya utuh kalau ada
    orang_pilih, catatan = utuh, ""
else:                               # kalau tidak ada sama sekali: pakai yang terpotong
    orang_pilih, catatan = potong, "  (TERPOTONG: hanya bagian terlihat, bukan tinggi penuh)"
for nama, asli, s, m, pilih in (
        ("Tinggi orang", TINGGI_ORANG, 2, 4, orang_pilih),
        ("Panjang objek", OBJEK_PANJANG, 6, 8, depan),
        ("Tinggi objek", OBJEK_TINGGI, 7, 9, depan | samping),
        ("Lebar objek", OBJEK_LEBAR, 6, 8, samping)):
    if np.all(np.isnan(data[pilih, s])):
        print(f"{nama:14} tidak terukur")
        continue
    vs, vm = np.nanmedian(data[pilih, s]), np.nanmedian(data[pilih, m])
    print(f"{nama:14}{asli:8.1f}{vs:9.1f}{abs(vs - asli) / asli * 100:7.1f}"
          f"{vm:9.1f}{abs(vm - asli) / asli * 100:7.1f}" + (catatan if nama == "Tinggi orang" else ""))
