# reset_db.py — HATI-HATI: hapus SEMUA data dan buat ulang dari nol
# Jalankan hanya kalau memang ingin reset total: python reset_db.py
import sys

konfirmasi = input("⚠️  Ini akan MENGHAPUS SEMUA DATA. Ketik 'RESET' untuk lanjut: ")
if konfirmasi != 'RESET':
    print("Dibatalkan.")
    sys.exit(0)

from app import app
from models import db

with app.app_context():
    db.drop_all()
    print("🗑️  Semua tabel dihapus.")

# Jalankan init_db untuk isi ulang
exec(open('init_db.py').read())