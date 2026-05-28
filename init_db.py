# init_db.py — aman dijalankan berulang kali, TIDAK menghapus data yang sudah ada
from app import app
from models import db, Wisata, User, Member, Ulasan
import random

with app.app_context():
    # create_all: hanya buat tabel yang BELUM ADA, tidak menyentuh data existing
    db.create_all()
    print("✅ Tabel dicek/dibuat (data existing aman).")

    # ---- Admin: buat hanya kalau belum ada ----
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("👤 Akun admin dibuat: username='admin', password='admin123'")
    else:
        print("👤 Akun admin sudah ada, dilewati.")

    # ---- Wisata: buat hanya kalau tabel masih kosong ----
    if Wisata.query.count() == 0:
        data_wisata = [
            Wisata(nama="Bali", lokasi="Bali, Indonesia",
                deskripsi="Pulau Dewata dengan pantai indah dan budaya yang kaya.",
                gambar="bali.jpg",
                detail="Bali terkenal dengan pantai Kuta, Ubud, Tanah Lot, dan budaya yang sangat kental.",
                tips="Waktu terbaik April–Oktober (musim kering). Tiket masuk sekitar Rp 15.000–50.000 tergantung lokasi.",
                aktivitas="Surfing di Pantai Kuta,Trekking ke Gunung Batur,Wisata budaya di Ubud,Snorkeling di Amed",
                kuliner="Babi Guling,Ayam Betutu,Sate Lilit,Lawar",
                transport="Tersedia penerbangan langsung dari seluruh Indonesia ke Bandara Ngurah Rai. Sewa motor Rp 60–80rb/hari atau mobil Rp 300–500rb/hari."),
            Wisata(nama="Gunung Bromo", lokasi="Jawa Timur",
                deskripsi="Gunung aktif dengan pemandangan sunrise terbaik.",
                gambar="bromo.jpg",
                detail="Gunung Bromo menawarkan pemandangan matahari terbit yang luar biasa.",
                tips="Waktu terbaik Mei–Oktober. Tiket masuk Rp 29.000 (weekday) / Rp 34.000 (weekend).",
                aktivitas="Melihat sunrise dari Penanjakan,Berkuda di lautan pasir,Trekking ke kawah Bromo,Mengunjungi Air Terjun Madakaripura",
                kuliner="Sate Kelinci,Rawon,Pecel,Nasi Jagung",
                transport="Dari Surabaya naik bus ke Probolinggo (3 jam), lanjut jeep ke Bromo. Tersedia paket wisata dari Malang/Surabaya."),
            Wisata(nama="Raja Ampat", lokasi="Papua Barat",
                deskripsi="Surga bawah laut Indonesia.",
                gambar="rajaampat.jpg",
                detail="Raja Ampat memiliki keanekaragaman laut tertinggi di dunia.",
                tips="Waktu terbaik Oktober–April. Tiket masuk Rp 1.000.000 (wisatawan asing) / Rp 500.000 (domestik).",
                aktivitas="Snorkeling & diving,Island hopping,Birdwatching Cenderawasih,Kayaking",
                kuliner="Ikan Bakar Manokwari,Papeda,Ikan Kuah Kuning,Udang Selingkuh",
                transport="Terbang ke Sorong via Jakarta/Makassar, lalu naik speedboat ke Waisai (2 jam). Sewa kapal phinisi tersedia untuk island hopping."),
            Wisata(nama="Labuan Bajo", lokasi="Nusa Tenggara Timur",
                deskripsi="Gerbang menuju Pulau Komodo dan keindahan bawah laut yang memukau.",
                gambar="labuanbajo.jpg",
                detail="Labuan Bajo menawarkan pemandangan sunset terbaik, snorkeling di antara pulau-pulau cantik, serta kesempatan melihat komodo langsung di habitatnya.",
                tips="Waktu terbaik April–Agustus. Tiket Taman Nasional Komodo Rp 150.000/orang.",
                aktivitas="Trekking melihat Komodo,Snorkeling di Pink Beach,Sunset di Bukit Sylvia,Island hopping",
                kuliner="Ikan Kuah Asam,Se'i Sapi,Jagung Titi,Kue Rambut",
                transport="Terbang ke Bandara Komodo (LBJ) via Bali atau Jakarta. Kapal wisata tersedia dari pelabuhan Labuan Bajo."),
            Wisata(nama="Yogyakarta", lokasi="Daerah Istimewa Yogyakarta",
                deskripsi="Kota budaya dengan candi megah, keraton, dan seni tradisional Jawa.",
                gambar="yogyakarta.jpg",
                detail="Yogyakarta adalah pusat budaya Jawa dengan Candi Borobudur, Prambanan, Keraton Yogyakarta, dan kawasan wisata Malioboro yang ikonik.",
                tips="Waktu terbaik sepanjang tahun. Tiket Borobudur Rp 50.000 (domestik), Prambanan Rp 50.000.",
                aktivitas="Mengunjungi Candi Borobudur,Wisata Keraton Yogyakarta,Belanja di Malioboro,Melihat pertunjukan Wayang",
                kuliner="Gudeg,Bakpia,Sate Klathak,Oseng Mercon",
                transport="Tersedia kereta dari Jakarta/Surabaya ke Stasiun Tugu. Penerbangan ke Bandara YIA dari berbagai kota."),
            Wisata(nama="Danau Toba", lokasi="Sumatera Utara",
                deskripsi="Danau vulkanik terbesar di dunia dengan keindahan alam dan budaya Batak.",
                gambar="toba.jpg",
                detail="Danau Toba adalah danau kaldera terbesar di dunia dengan Pulau Samosir di tengahnya.",
                tips="Waktu terbaik Juni–September. Tidak ada tiket masuk danau, biaya penyeberangan ke Samosir Rp 10.000–15.000.",
                aktivitas="Berkeliling Pulau Samosir,Berenang di danau,Mengunjungi Desa Tomok,Menyaksikan Tari Tor-Tor",
                kuliner="Arsik Ikan Mas,Saksang,Naniura,Itak Gurgur",
                transport="Terbang ke Bandara Silangit atau Kualanamu (Medan), lanjut bus/mobil ke Parapat, kemudian feri ke Samosir."),
        ]
        db.session.add_all(data_wisata)
        db.session.commit()
        print(f"🏝️  {len(data_wisata)} data wisata ditambahkan.")

        # Seed member contoh (hanya kalau wisata baru saja dibuat = DB fresh)
        AVATAR_LIST = ['🌴', '🏄', '⛵', '🦜', '🌊', '🗺️', '🏝️', '🎭', '🌺', '🦋']
        members = [
            Member(nama='Budi Santoso',  email='budi@example.com',  telepon='08123456789', avatar='🏄'),
            Member(nama='Sari Dewi',     email='sari@example.com',   telepon='08234567890', avatar='🌺'),
            Member(nama='Andi Pratama',  email='andi@example.com',   telepon='08345678901', avatar='🗺️'),
            Member(nama='Rina Susanti',  email='rina@example.com',   telepon='08456789012', avatar='🦋'),
            Member(nama='Doni Setiawan', email='doni@example.com',   telepon='08567890123', avatar='⛵'),
            Member(nama='Maya Indah',    email='maya@example.com',   telepon='08678901234', avatar='🌊'),
        ]
        for m in members:
            m.set_password('member123')
        db.session.add_all(members)
        db.session.commit()

        # Seed ulasan
        bali, bromo, raja, labuan, jogja, toba = data_wisata
        budi, sari, andi, rina, doni, maya = members
        seed_ulasan = [
            Ulasan(wisata_id=bali.id,    member_id=budi.id, nama=budi.nama, rating=5, komentar="Bali selalu memukau! Pantainya luar biasa, budayanya kaya banget."),
            Ulasan(wisata_id=bali.id,    member_id=sari.id, nama=sari.nama, rating=4, komentar="Tempat yang indah banget, tapi lumayan rame terutama di Kuta."),
            Ulasan(wisata_id=bromo.id,   member_id=andi.id, nama=andi.nama, rating=5, komentar="Sunrise di Penanjakan itu magical banget!"),
            Ulasan(wisata_id=bromo.id,   member_id=doni.id, nama=doni.nama, rating=4, komentar="Dinginnya ekstrim tapi worth it banget."),
            Ulasan(wisata_id=raja.id,    member_id=sari.id, nama=sari.nama, rating=5, komentar="Surganya diving! Terumbu karang dan ikan-ikannya luar biasa."),
            Ulasan(wisata_id=labuan.id,  member_id=maya.id, nama=maya.nama, rating=5, komentar="Melihat komodo langsung itu pengalaman yang luar biasa!"),
            Ulasan(wisata_id=jogja.id,   member_id=rina.id, nama=rina.nama, rating=5, komentar="Borobudur pas sunrise itu magis banget."),
            Ulasan(wisata_id=toba.id,    member_id=doni.id, nama=doni.nama, rating=5, komentar="Danaunya besar banget, rasanya seperti laut!"),
        ]
        db.session.add_all(seed_ulasan)
        db.session.commit()
        print(f"⭐  {len(seed_ulasan)} ulasan seed ditambahkan.")
        print(f"👥  {len(members)} member contoh dibuat (password: member123).")
    else:
        print(f"🏝️  Data wisata sudah ada ({Wisata.query.count()} destinasi), dilewati.")

    print("\n🎉 Selesai! Database siap digunakan.")
    print("   Admin  : username='admin'  | password='admin123'")
    print("   Member : email='budi@example.com' | password='member123'")