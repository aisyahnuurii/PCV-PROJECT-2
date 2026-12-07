"""Ambil pasangan foto chessboard dan rekam video dari 2 webcam.

SPASI = simpan pasangan foto kalibrasi
R     = mulai / berhenti rekam video
Q     = keluar
"""
import os
import time
import cv2
import numpy as np

CAM_KIRI, CAM_KANAN = 1, 2      
LEBAR, TINGGI = 1280, 720
FPS_VIDEO = 15
POLA = (9, 6)                   


def buka(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)   
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, LEBAR)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, TINGGI)
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)   
    if not cap.isOpened():
        raise SystemExit(f"Kamera {index} tidak bisa dibuka")
    return cap


kiri, kanan = buka(CAM_KIRI), buka(CAM_KANAN)
os.makedirs("kalib/kiri", exist_ok=True)
os.makedirs("kalib/kanan", exist_ok=True)

nomor = len(os.listdir("kalib/kiri"))
tulis_kiri = tulis_kanan = None
waktu_tulis = 0.0

while True:
    # grab dulu keduanya supaya waktu pengambilannya sedekat mungkin
    kiri.grab()
    kanan.grab()
    ok1, a = kiri.retrieve()
    ok2, b = kanan.retrieve()
    if not (ok1 and ok2):
        print("Gagal membaca kamera")
        break

    # jaga agar kecepatan video yang disimpan sesuai FPS_VIDEO
    if tulis_kiri is not None:
        while waktu_tulis <= time.time():
            tulis_kiri.write(a)
            tulis_kanan.write(b)
            waktu_tulis += 1 / FPS_VIDEO

    # tanda deteksi digambar di salinan, foto yang disimpan tetap bersih
    gambar = [a.copy(), b.copy()]
    if tulis_kiri is None:
        for g in gambar:
            ok, sudut = cv2.findChessboardCorners(
                cv2.cvtColor(g, cv2.COLOR_BGR2GRAY), POLA,
                flags=cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
                + cv2.CALIB_CB_FAST_CHECK)
            if ok:
                cv2.drawChessboardCorners(g, POLA, sudut, ok)
            cv2.putText(g, "TERDETEKSI" if ok else "TIDAK TERDETEKSI", (20, g.shape[0] - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0) if ok else (0, 0, 255), 3)
    tampil = cv2.resize(np.hstack(gambar), None, fx=0.5, fy=0.5)
    status = f"REKAM {time.time() - mulai:.0f} s" if tulis_kiri is not None else f"foto: {nomor}"
    cv2.putText(tampil, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    cv2.imshow("KIRI | KANAN", tampil)

    tombol = cv2.waitKey(1) & 0xFF
    if tombol == ord("q"):
        break
    if tombol == ord(" "):
        cv2.imwrite(f"kalib/kiri/{nomor:03d}.png", a)
        cv2.imwrite(f"kalib/kanan/{nomor:03d}.png", b)
        nomor += 1
    if tombol == ord("r"):
        if tulis_kiri is None:
            kodek = cv2.VideoWriter_fourcc(*"mp4v")
            ukuran = (a.shape[1], a.shape[0])
            tulis_kiri = cv2.VideoWriter("kiri.mp4", kodek, FPS_VIDEO, ukuran)
            tulis_kanan = cv2.VideoWriter("kanan.mp4", kodek, FPS_VIDEO, ukuran)
            waktu_tulis = mulai = time.time()
        else:
            tulis_kiri.release()
            tulis_kanan.release()
            tulis_kiri = tulis_kanan = None
            print("Video tersimpan: kiri.mp4, kanan.mp4")

if tulis_kiri is not None:
    tulis_kiri.release()
    tulis_kanan.release()
kiri.release()
kanan.release()
cv2.destroyAllWindows()
