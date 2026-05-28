import sys
print("🚀 Memulai migrasi...")
sys.stdout.flush()

from app import app
from models import db, Wisata, Paket

app.app_context().push()

# 1. Buat tabel baru
db.create_all()
print("✅ Tabel dicek/dibuat.")
sys.stdout.flush()

# 2. Tambah kolom baru ke pemesanan
cols = [
    "ALTER TABLE pemesanan ADD COLUMN wisata_id INTEGER",
    "ALTER TABLE pemesanan ADD COLUMN tipe_paket VARCHAR(20)",
    "ALTER TABLE pemesanan ADD COLUMN harga_per_orang INTEGER DEFAULT 0",
    "ALTER TABLE pemesanan ADD COLUMN harga_grup INTEGER DEFAULT 0",
    "ALTER TABLE pemesanan ADD COLUMN harga_total INTEGER DEFAULT 0",
    "ALTER TABLE pemesanan ADD COLUMN metode_harga VARCHAR(20)",
    "ALTER TABLE pemesanan ADD COLUMN status_bayar VARCHAR(20) DEFAULT 'Belum Bayar'",
    "ALTER TABLE pemesanan ADD COLUMN bukti_bayar VARCHAR(200)",
]

with db.engine.connect() as conn:
    for sql in cols:
        try:
            conn.execute(db.text(sql))
            nama_col = sql.split("ADD COLUMN ")[1].split(" ")[0]
            print(f"  ✅ Kolom ditambahkan: {nama_col}")
        except Exception as e:
            nama_col = sql.split("ADD COLUMN ")[1].split(" ")[0]
            print(f"  ⏭️  Skip (sudah ada): {nama_col}")
        sys.stdout.flush()
    conn.commit()

print()

# 3. Isi paket default
wisata_list = Wisata.query.all()
print(f"📋 Ditemukan {len(wisata_list)} destinasi.")

for w in wisata_list:
    existing = Paket.query.filter_by(wisata_id=w.id).first()
    if not existing:
        defaults = [
            ('basic',    300000, 1500000, 2, 'Pemandu wisata,Tiket masuk'),
            ('standard', 500000, 2500000, 2, 'Pemandu wisata,Tiket masuk,Transportasi,Makan siang'),
            ('premium',  800000, 4000000, 2, 'Pemandu wisata,Tiket masuk,Transportasi,Makan siang,Hotel 1 malam,Asuransi perjalanan'),
        ]
        for tipe, hpo, hgrp, min_o, fas in defaults:
            db.session.add(Paket(
                wisata_id=w.id, tipe=tipe,
                harga_per_orang=hpo, harga_grup=hgrp,
                min_orang=min_o, fasilitas=fas,
            ))
        print(f"  📦 Paket ditambahkan: {w.nama}")
    else:
        print(f"  ⏭️  Sudah ada paket: {w.nama}")
    sys.stdout.flush()

db.session.commit()

print()
print("🎉 Migrasi selesai! Data lama tetap aman.")
print("   Edit harga di: Admin → Edit Destinasi")