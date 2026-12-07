"""Kalibrasi tiap kamera, kalibrasi stereo, lalu cek rectification."""
import os
import cv2
import numpy as np

POLA = (9, 6)      
KOTAK_CM = 2.5     
titik3d = np.zeros((POLA[0] * POLA[1], 3), np.float32)
titik3d[:, :2] = np.mgrid[0:POLA[0], 0:POLA[1]].T.reshape(-1, 2) * KOTAK_CM

obj, kiri, kanan, contoh = [], [], [], None
foto = []
kriteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

for nama in sorted(os.listdir("kalib/kiri")):
    a = cv2.imread("kalib/kiri/" + nama)
    b = cv2.imread("kalib/kanan/" + nama)
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    ok1, c1 = cv2.findChessboardCorners(ga, POLA)
    ok2, c2 = cv2.findChessboardCorners(gb, POLA)
    if not (ok1 and ok2):
        print("lewati", nama, "(chessboard tidak terdeteksi di kedua kamera)")
        continue
    obj.append(titik3d)
    kiri.append(cv2.cornerSubPix(ga, c1, (11, 11), (-1, -1), kriteria))
    kanan.append(cv2.cornerSubPix(gb, c2, (11, 11), (-1, -1), kriteria))
    contoh = (a, b)
    foto.append(nama)

if len(obj) < 10:
    raise SystemExit(f"Hanya {len(obj)} pasangan valid, ambil minimal 10 (disarankan 25)")

ukuran = (contoh[0].shape[1], contoh[0].shape[0])

# error tiap foto, untuk mencari foto yang jelek
err1 = cv2.calibrateCameraExtended(obj, kiri, ukuran, None, None)[7].ravel()
err2 = cv2.calibrateCameraExtended(obj, kanan, ukuran, None, None)[7].ravel()
for nama, x, y in zip(foto, err1, err2):
    print(f"{nama}  kiri {x:.2f}  kanan {y:.2f}" + ("   <-- JELEK" if max(x, y) > 1 else ""))
e1, K1, D1, _, _ = cv2.calibrateCamera(obj, kiri, ukuran, None, None)
e2, K2, D2, _, _ = cv2.calibrateCamera(obj, kanan, ukuran, None, None)
es, K1, D1, K2, D2, R, T, E, F = cv2.stereoCalibrate(
    obj, kiri, kanan, K1, D1, K2, D2, ukuran,
    flags=cv2.CALIB_FIX_INTRINSIC, criteria=kriteria)
R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(K1, D1, K2, D2, ukuran, R, T, alpha=0)

print(f"Pasangan valid      : {len(obj)}")
print(f"RMS kiri / kanan    : {e1:.3f} / {e2:.3f} px")
print(f"RMS stereo          : {es:.3f} px  (baik jika < 1)")
print(f"Baseline            : {np.linalg.norm(T):.2f} cm  (manual: 10.9 cm)")
if P2[0, 3] > 0:
    print("PERINGATAN: kamera kiri dan kanan tertukar!")

# Bukti rectification: selisih baris (y) titik yang sama
selisih = [np.abs(cv2.undistortPoints(p, K1, D1, R=R1, P=P1)[:, 0, 1] -
                  cv2.undistortPoints(q, K2, D2, R=R2, P=P2)[:, 0, 1])
           for p, q in zip(kiri, kanan)]
print(f"Rata-rata beda baris: {np.mean(selisih):.3f} px")

hasil = []
for img, K, D, Rr, P in ((contoh[0], K1, D1, R1, P1), (contoh[1], K2, D2, R2, P2)):
    mx, my = cv2.initUndistortRectifyMap(K, D, Rr, P, ukuran, cv2.CV_32FC1)
    hasil.append(cv2.remap(img, mx, my, cv2.INTER_LINEAR))
gabung = np.hstack(hasil)
for y in range(30, gabung.shape[0], 40):
    cv2.line(gabung, (0, y), (gabung.shape[1], y), (0, 255, 0), 1)
cv2.imwrite("bukti_rectification.png", gabung)

np.savez("kalibrasi.npz", K1=K1, D1=D1, K2=K2, D2=D2, R1=R1, R2=R2,
         P1=P1, P2=P2, lebar=ukuran[0], tinggi=ukuran[1])
print("Tersimpan: kalibrasi.npz, bukti_rectification.png")
