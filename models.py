# models.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# =========================================
# TABEL ADMIN USER
# =========================================
class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


# =========================================
# TABEL MEMBER (pengguna publik)
# =========================================
class Member(db.Model):
    __tablename__ = 'member'
    id          = db.Column(db.Integer, primary_key=True)
    nama        = db.Column(db.String(100), nullable=False)
    email       = db.Column(db.String(120), unique=True, nullable=False)
    telepon     = db.Column(db.String(20), nullable=True)
    password    = db.Column(db.String(200), nullable=False)
    avatar      = db.Column(db.String(10), nullable=False, default='🌴')
    foto_profil = db.Column(db.String(200), nullable=True)
    dibuat_pada = db.Column(db.DateTime, default=datetime.now)

    pemesanan = db.relationship('Pemesanan', backref='member', lazy=True)
    ulasan    = db.relationship('Ulasan', backref='member', lazy=True)
    wishlist  = db.relationship('Wishlist', backref='member', lazy=True)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def foto_url(self):
        if self.foto_profil:
            return f'/static/images/profil/{self.foto_profil}'
        return None


# =========================================
# TABEL WISATA
# =========================================
class Wisata(db.Model):
    __tablename__ = 'wisata'
    id         = db.Column(db.Integer, primary_key=True)
    nama       = db.Column(db.String(100), nullable=False)
    lokasi     = db.Column(db.String(100), nullable=False)
    deskripsi  = db.Column(db.Text, nullable=False)
    gambar     = db.Column(db.String(100), nullable=False)
    detail     = db.Column(db.Text, nullable=False)
    tips       = db.Column(db.Text, nullable=False)
    transport  = db.Column(db.Text, nullable=False)
    aktivitas  = db.Column(db.Text, nullable=False)
    kuliner    = db.Column(db.Text, nullable=False)

    # Relasi ke ulasan dan paket
    ulasan = db.relationship('Ulasan', backref='wisata', lazy=True)
    paket  = db.relationship('Paket', backref='wisata', lazy=True, cascade='all, delete-orphan')

    def aktivitas_list(self):
        return [a.strip() for a in self.aktivitas.split(',')]

    def kuliner_list(self):
        return [k.strip() for k in self.kuliner.split(',')]

    def rata_rating(self):
        if not self.ulasan:
            return 0
        return round(sum(u.rating for u in self.ulasan) / len(self.ulasan), 1)

    def paket_by_tipe(self, tipe):
        """Ambil paket berdasarkan tipe: basic / standard / premium"""
        for p in self.paket:
            if p.tipe.lower() == tipe.lower():
                return p
        return None


# =========================================
# TABEL PAKET (per destinasi, 3 tipe)
# =========================================
class Paket(db.Model):
    __tablename__ = 'paket'
    id          = db.Column(db.Integer, primary_key=True)
    wisata_id   = db.Column(db.Integer, db.ForeignKey('wisata.id'), nullable=False)
    tipe        = db.Column(db.String(20), nullable=False)   # basic / standard / premium
    harga_per_orang = db.Column(db.Integer, nullable=False, default=0)
    harga_grup      = db.Column(db.Integer, nullable=False, default=0)  # harga flat per grup
    min_orang       = db.Column(db.Integer, nullable=False, default=1)
    fasilitas   = db.Column(db.Text, nullable=False, default='')  # comma-separated

    def fasilitas_list(self):
        return [f.strip() for f in self.fasilitas.split(',') if f.strip()]


# =========================================
# TABEL PEMESANAN
# =========================================
class Pemesanan(db.Model):
    __tablename__ = 'pemesanan'
    id           = db.Column(db.Integer, primary_key=True)
    member_id    = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=True)
    nama         = db.Column(db.String(100), nullable=False)
    email        = db.Column(db.String(120), nullable=False)
    telepon      = db.Column(db.String(20), nullable=False)
    destinasi    = db.Column(db.String(100), nullable=False)
    wisata_id    = db.Column(db.Integer, db.ForeignKey('wisata.id'), nullable=True)
    tanggal      = db.Column(db.String(20), nullable=False)
    jumlah_orang = db.Column(db.Integer, nullable=False)
    pesan        = db.Column(db.Text, nullable=True)
    status       = db.Column(db.String(20), default='Pending')

    # Paket & harga
    tipe_paket      = db.Column(db.String(20), nullable=True)   # basic/standard/premium
    harga_per_orang = db.Column(db.Integer, nullable=True, default=0)
    harga_grup      = db.Column(db.Integer, nullable=True, default=0)
    harga_total     = db.Column(db.Integer, nullable=True, default=0)
    metode_harga    = db.Column(db.String(20), nullable=True)    # per_orang / per_grup

    # Pembayaran
    status_bayar    = db.Column(db.String(20), default='Belum Bayar')  # Belum Bayar / Menunggu Verifikasi / Lunas
    bukti_bayar     = db.Column(db.String(200), nullable=True)         # filename bukti transfer

    dibuat_pada  = db.Column(db.DateTime, default=datetime.now)

    # Relasi ke wisata (untuk akses info wisata)
    wisata = db.relationship('Wisata', foreign_keys=[wisata_id], lazy=True)

    def harga_total_fmt(self):
        if not self.harga_total:
            return 'Belum ditetapkan'
        return f'Rp {self.harga_total:,}'.replace(',', '.')


# =========================================
# TABEL FEEDBACK
# =========================================
class Feedback(db.Model):
    __tablename__ = 'feedback'
    id          = db.Column(db.Integer, primary_key=True)
    nama        = db.Column(db.String(100), nullable=False)
    email       = db.Column(db.String(120), nullable=False)
    kategori    = db.Column(db.String(50), nullable=False)
    pesan       = db.Column(db.Text, nullable=False)
    dibuat_pada = db.Column(db.DateTime, default=datetime.now)


# =========================================
# TABEL WISHLIST
# =========================================
class Wishlist(db.Model):
    __tablename__ = 'wishlist'
    id          = db.Column(db.Integer, primary_key=True)
    member_id   = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    wisata_id   = db.Column(db.Integer, db.ForeignKey('wisata.id'), nullable=False)
    dibuat_pada = db.Column(db.DateTime, default=datetime.now)

    wisata  = db.relationship('Wisata', lazy=True)


# =========================================
# TABEL ULASAN
# =========================================
class Ulasan(db.Model):
    __tablename__ = 'ulasan'
    id          = db.Column(db.Integer, primary_key=True)
    wisata_id   = db.Column(db.Integer, db.ForeignKey('wisata.id'), nullable=False)
    member_id   = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=True)
    nama        = db.Column(db.String(100), nullable=False)
    rating      = db.Column(db.Integer, nullable=False)
    komentar    = db.Column(db.Text, nullable=False)
    dibuat_pada = db.Column(db.DateTime, default=datetime.now)