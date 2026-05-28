from flask import Flask, render_template, abort, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Wisata, User, Member, Pemesanan, Feedback, Ulasan, Paket, Wishlist
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import os, random

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'pariwisata-indonesia-2026'

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'images')
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    flash('❌ Ukuran file terlalu besar! Maksimal 5 MB.', 'error')
    return redirect(request.referrer or url_for('home'))

PROFIL_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'images', 'profil')
BUKTI_FOLDER  = os.path.join(os.path.dirname(__file__), 'static', 'images', 'bukti')
os.makedirs(PROFIL_FOLDER, exist_ok=True)
os.makedirs(BUKTI_FOLDER,  exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def simpan_foto(file):
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        return filename
    return None

def simpan_foto_profil(file, member_id):
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f'member_{member_id}.{ext}'
        file.save(os.path.join(PROFIL_FOLDER, filename))
        return filename
    return None

def simpan_bukti_bayar(file, pemesanan_id):
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f'bukti_{pemesanan_id}.{ext}'
        file.save(os.path.join(BUKTI_FOLDER, filename))
        return filename
    return None

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'masuk'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_current_member():
    member_id = session.get('member_id')
    if member_id:
        return Member.query.get(member_id)
    return None

@app.context_processor
def inject_member():
    member = get_current_member()
    wishlist_ids = set()
    if member:
        wishlist_ids = {w.wisata_id for w in Wishlist.query.filter_by(member_id=member.id).all()}
    return dict(current_member=member, wishlist_ids=wishlist_ids)


# =========================================
# ROUTE WISHLIST
# =========================================

@app.route('/wishlist/toggle/<int:wisata_id>', methods=['POST'])
def wishlist_toggle(wisata_id):
    member = get_current_member()
    if not member:
        return jsonify({'status': 'error', 'message': 'Login dulu'}), 401

    existing = Wishlist.query.filter_by(member_id=member.id, wisata_id=wisata_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'status': 'removed'})
    else:
        db.session.add(Wishlist(member_id=member.id, wisata_id=wisata_id))
        db.session.commit()
        return jsonify({'status': 'added'})


# =========================================
# ROUTE PUBLIK
# =========================================

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/wisata')
def wisata():
    semua_wisata = Wisata.query.all()
    return render_template("wisata.html", wisata=semua_wisata)

@app.route('/wisata/<int:id>', methods=['GET', 'POST'])
def detail(id):
    tempat = Wisata.query.get_or_404(id)
    member = get_current_member()

    if request.method == 'POST':
        if not member:
            flash('⚠️ Kamu harus masuk ke akun dulu untuk menulis ulasan.', 'warning')
            return redirect(url_for('masuk') + '?next=' + url_for('detail', id=id))

        ulasan_baru = Ulasan(
            wisata_id = id,
            member_id = member.id,
            nama      = member.nama,
            rating    = int(request.form['rating']),
            komentar  = request.form['komentar'],
        )
        db.session.add(ulasan_baru)
        db.session.commit()
        flash('✅ Ulasan kamu berhasil dikirim!', 'success')
        return redirect(url_for('detail', id=id) + '#ulasan')

    semua_ulasan = Ulasan.query.filter_by(wisata_id=id).order_by(Ulasan.dibuat_pada.desc()).all()
    return render_template("detail.html", tempat=tempat, ulasan=semua_ulasan)

@app.route('/galeri')
def galeri():
    return render_template("galeri.html")

@app.route('/pesan', methods=['GET', 'POST'])
def pesan():
    member = get_current_member()
    if not member:
        flash('⚠️ Kamu harus masuk ke akun dulu untuk memesan paket wisata.', 'warning')
        return redirect(url_for('masuk') + '?next=/pesan')

    semua_wisata = Wisata.query.all()

    if request.method == 'POST':
        wisata_id    = request.form.get('wisata_id')
        tipe_paket   = request.form.get('tipe_paket')
        metode_harga = request.form.get('metode_harga', 'per_orang')
        harga_total  = int(request.form.get('harga_total', 0))
        jumlah_orang = int(request.form.get('jumlah_orang', 1))

        # Ambil info paket
        harga_per_orang = 0
        harga_grup      = 0
        if wisata_id and tipe_paket:
            paket_obj = Paket.query.filter_by(wisata_id=int(wisata_id), tipe=tipe_paket).first()
            if paket_obj:
                harga_per_orang = paket_obj.harga_per_orang
                harga_grup      = paket_obj.harga_grup

        # Cari nama destinasi
        w = Wisata.query.get(int(wisata_id)) if wisata_id else None
        nama_destinasi = w.nama if w else request.form.get('destinasi', '')

        pemesanan_baru = Pemesanan(
            member_id       = member.id,
            nama            = member.nama,
            email           = member.email,
            telepon         = request.form.get('telepon', member.telepon or ''),
            destinasi       = nama_destinasi,
            wisata_id       = int(wisata_id) if wisata_id else None,
            tanggal         = request.form['tanggal'],
            jumlah_orang    = jumlah_orang,
            pesan           = request.form.get('pesan', ''),
            tipe_paket      = tipe_paket,
            harga_per_orang = harga_per_orang,
            harga_grup      = harga_grup,
            harga_total     = harga_total,
            metode_harga    = metode_harga,
            status          = 'Pending',
            status_bayar    = 'Belum Bayar',
        )
        db.session.add(pemesanan_baru)
        db.session.commit()

        # Simpan bukti bayar jika ada
        bukti = request.files.get('bukti_bayar')
        if bukti and bukti.filename:
            nama_file = simpan_bukti_bayar(bukti, pemesanan_baru.id)
            if nama_file:
                pemesanan_baru.bukti_bayar  = nama_file
                pemesanan_baru.status_bayar = 'Menunggu Verifikasi'
                db.session.commit()

        flash('✅ Pemesanan kamu berhasil dikirim! Kami akan menghubungi kamu segera.', 'success')
        return redirect(url_for('member_profil'))

    # Ambil paket data untuk semua wisata (kirim ke template sebagai JSON)
    paket_data = {}
    for w in semua_wisata:
        paket_data[w.id] = {}
        for p in w.paket:
            paket_data[w.id][p.tipe] = {
                'harga_per_orang': p.harga_per_orang,
                'harga_grup':      p.harga_grup,
                'min_orang':       p.min_orang,
                'fasilitas':       p.fasilitas_list(),
            }

    import json
    return render_template("pesan.html", wisata=semua_wisata, member=member,
                           paket_data_json=json.dumps(paket_data))

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        feedback_baru = Feedback(
            nama     = request.form['nama'],
            email    = request.form['email'],
            kategori = request.form['kategori'],
            pesan    = request.form['pesan'],
        )
        db.session.add(feedback_baru)
        db.session.commit()
        flash('✅ Terima kasih! Pesan kamu sudah kami terima.', 'success')
        return redirect(url_for('feedback'))
    return render_template("feedback.html")


# =========================================
# ROUTE UPLOAD BUKTI BAYAR (setelah pesan)
# =========================================
@app.route('/ulasan/hapus/<int:id>', methods=['POST'])
def member_hapus_ulasan(id):
    member = get_current_member()
    if not member:
        return redirect(url_for('masuk'))
    u = Ulasan.query.get_or_404(id)
    if u.member_id != member.id:
        abort(403)
    db.session.delete(u)
    db.session.commit()
    flash('🗑️ Ulasan berhasil dihapus.', 'success')
    return redirect(url_for('member_profil'))


@app.route('/pemesanan/<int:id>/bayar', methods=['POST'])
def upload_bukti(id):
    member = get_current_member()
    if not member:
        return redirect(url_for('masuk'))

    p = Pemesanan.query.get_or_404(id)
    if p.member_id != member.id:
        abort(403)

    bukti = request.files.get('bukti_bayar')
    if bukti and bukti.filename:
        nama_file = simpan_bukti_bayar(bukti, p.id)
        if nama_file:
            p.bukti_bayar  = nama_file
            p.status_bayar = 'Menunggu Verifikasi'
            db.session.commit()
            flash('✅ Bukti pembayaran berhasil dikirim. Menunggu verifikasi admin.', 'success')
    else:
        flash('❌ Pilih file bukti transfer terlebih dahulu.', 'error')

    return redirect(url_for('member_profil'))


# =========================================
# ROUTE AUTH
# =========================================

@app.route('/masuk', methods=['GET', 'POST'])
def masuk():
    if get_current_member():
        return redirect(url_for('home'))
    if current_user.is_authenticated:
        return redirect(url_for('admin_index'))

    next_url = request.args.get('next', '')

    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']
        next_url = request.form.get('next', '')

        admin = User.query.filter_by(username=email).first()
        
        if admin and admin.check_password(password):
            login_user(admin)
            flash(f'👋 Selamat datang, Admin {admin.username}!', 'success')
            return redirect(url_for('admin_index'))

        member = Member.query.filter_by(email=email).first()
        if member and member.check_password(password):
            session['member_id'] = member.id
            flash(f'👋 Selamat datang kembali, {member.nama}!', 'success')
            if next_url:
                return redirect(next_url)
            return redirect(url_for('member_profil'))

        flash('❌ Email/username atau password salah.', 'error')

    return render_template("auth/masuk.html", next=next_url)


@app.route('/keluar')
def keluar():
    session.pop('member_id', None)
    if current_user.is_authenticated:
        logout_user()
    flash('✅ Kamu berhasil keluar.', 'success')
    return redirect(url_for('home'))

@app.route('/keluar-member')
def member_logout():
    return redirect(url_for('keluar'))


@app.route('/daftar', methods=['GET', 'POST'])
def member_daftar():
    if get_current_member():
        return redirect(url_for('home'))

    AVATAR_LIST = ['🌴', '🏄', '⛵', '🦜', '🌊', '🗺️', '🏝️', '🎭', '🌺', '🦋']

    if request.method == 'POST':
        nama     = request.form['nama'].strip()
        email    = request.form['email'].strip().lower()
        telepon  = request.form.get('telepon', '').strip()
        password = request.form['password']
        konfirm  = request.form['konfirmasi']

        if password != konfirm:
            flash('❌ Password dan konfirmasi tidak cocok.', 'error')
            return render_template("auth/daftar.html")

        if len(password) < 6:
            flash('❌ Password minimal 6 karakter.', 'error')
            return render_template("auth/daftar.html")

        if Member.query.filter_by(email=email).first():
            flash('❌ Email ini sudah terdaftar. Silakan masuk.', 'error')
            return render_template("auth/daftar.html")

        avatar = random.choice(AVATAR_LIST)
        member_baru = Member(nama=nama, email=email, telepon=telepon, avatar=avatar)
        member_baru.set_password(password)
        db.session.add(member_baru)
        db.session.commit()

        session['member_id'] = member_baru.id
        flash(f'🎉 Selamat datang, {nama}! Akun kamu berhasil dibuat.', 'success')
        return redirect(url_for('home'))

    return render_template("auth/daftar.html")


@app.route('/profil')
def member_profil():
    member = get_current_member()
    if not member:
        return redirect(url_for('masuk'))

    pemesanan_saya = Pemesanan.query.filter_by(member_id=member.id).order_by(Pemesanan.dibuat_pada.desc()).all()
    ulasan_saya    = Ulasan.query.filter_by(member_id=member.id).order_by(Ulasan.dibuat_pada.desc()).all()
    wishlist_saya  = Wishlist.query.filter_by(member_id=member.id).order_by(Wishlist.dibuat_pada.desc()).all()
    return render_template("auth/profil.html", member=member,
                           pemesanan=pemesanan_saya, ulasan=ulasan_saya,
                           wishlist=wishlist_saya)


@app.route('/profil/edit', methods=['GET', 'POST'])
def member_edit_profil():
    member = get_current_member()
    if not member:
        return redirect(url_for('masuk'))

    if request.method == 'POST':
        aksi = request.form.get('aksi', 'simpan')

        if aksi == 'hapus_foto':
            if member.foto_profil:
                path_lama = os.path.join(PROFIL_FOLDER, member.foto_profil)
                if os.path.exists(path_lama):
                    os.remove(path_lama)
                member.foto_profil = None
                db.session.commit()
                flash('🗑️ Foto profil berhasil dihapus.', 'success')
            return redirect(url_for('member_profil'))

        nama_baru    = request.form.get('nama', '').strip()
        telepon_baru = request.form.get('telepon', '').strip()

        if not nama_baru:
            flash('❌ Nama tidak boleh kosong.', 'error')
            return render_template("auth/edit_profil.html", member=member)

        member.nama    = nama_baru
        member.telepon = telepon_baru

        foto = request.files.get('foto_profil')
        if foto and foto.filename:
            if not allowed_file(foto.filename):
                flash('❌ Format foto tidak valid. Gunakan jpg, jpeg, png, atau webp.', 'error')
                return render_template("auth/edit_profil.html", member=member)

            if member.foto_profil:
                path_lama = os.path.join(PROFIL_FOLDER, member.foto_profil)
                if os.path.exists(path_lama):
                    os.remove(path_lama)

            nama_file = simpan_foto_profil(foto, member.id)
            if nama_file:
                member.foto_profil = nama_file

        db.session.commit()
        flash('✅ Profil berhasil diperbarui!', 'success')
        return redirect(url_for('member_profil'))

    return render_template("auth/edit_profil.html", member=member)


# =========================================
# SOCIAL LOGIN (Demo)
# =========================================

AVATAR_LIST = ['🌴', '🏄', '⛵', '🦜', '🌊', '🗺️', '🏝️', '🎭', '🌺', '🦋']

FAKE_GOOGLE_USERS = [
    {'nama': 'Andi Pratama',   'email': 'andi.pratama@gmail.com',   'avatar': '🏄'},
    {'nama': 'Sari Dewi',      'email': 'sari.dewi@gmail.com',      'avatar': '🌺'},
    {'nama': 'Budi Gunawan',   'email': 'budi.gunawan@gmail.com',   'avatar': '🗺️'},
    {'nama': 'Rina Susanti',   'email': 'rina.susanti@gmail.com',   'avatar': '🦋'},
    {'nama': 'Doni Setiawan',  'email': 'doni.setiawan@gmail.com',  'avatar': '⛵'},
]

FAKE_FB_USERS = [
    {'nama': 'Citra Lestari',  'email': 'citra.lestari@facebook.com',  'avatar': '🌊'},
    {'nama': 'Raka Putra',     'email': 'raka.putra@facebook.com',     'avatar': '🏝️'},
    {'nama': 'Maya Indah',     'email': 'maya.indah@facebook.com',     'avatar': '🎭'},
    {'nama': 'Hendra Wijaya',  'email': 'hendra.wijaya@facebook.com',  'avatar': '🦜'},
    {'nama': 'Putri Amalia',   'email': 'putri.amalia@facebook.com',   'avatar': '🌴'},
]

def _social_login(fake_users):
    data = random.choice(fake_users)
    member = Member.query.filter_by(email=data['email']).first()
    if not member:
        member = Member(
            nama    = data['nama'],
            email   = data['email'],
            avatar  = data['avatar'],
            telepon = '',
        )
        member.set_password(os.urandom(16).hex())
        db.session.add(member)
        db.session.commit()
    session['member_id'] = member.id
    flash(f'👋 Masuk sebagai {member.nama}!', 'success')
    return redirect(url_for('home'))

@app.route('/auth/google')
def auth_google():
    return _social_login(FAKE_GOOGLE_USERS)

@app.route('/auth/facebook')
def auth_facebook():
    return _social_login(FAKE_FB_USERS)


# =========================================
# ROUTE ADMIN
# =========================================

@app.route('/admin/login')
def admin_login():
    return redirect(url_for('masuk'))

@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    flash('✅ Berhasil logout.', 'success')
    return redirect(url_for('masuk'))

@app.route('/admin')
@login_required
def admin_index():
    semua_wisata  = Wisata.query.all()
    jml_pemesanan = Pemesanan.query.count()
    jml_feedback  = Feedback.query.count()
    jml_ulasan    = Ulasan.query.count()
    jml_member    = Member.query.count()
    return render_template("admin/index.html",
                           wisata=semua_wisata,
                           jml_pemesanan=jml_pemesanan,
                           jml_feedback=jml_feedback,
                           jml_ulasan=jml_ulasan,
                           jml_member=jml_member)

@app.route('/admin/tambah', methods=['GET', 'POST'])
@login_required
def admin_tambah():
    if request.method == 'POST':
        foto = request.files.get('gambar')
        nama_file = simpan_foto(foto)
        if not nama_file:
            flash('❌ Foto wajib diupload!', 'error')
            return render_template("admin/tambah.html")

        wisata_baru = Wisata(
            nama      = request.form['nama'],
            lokasi    = request.form['lokasi'],
            deskripsi = request.form['deskripsi'],
            gambar    = nama_file,
            detail    = request.form['detail'],
            tips      = request.form['tips'],
            aktivitas = request.form['aktivitas'],
            kuliner   = request.form['kuliner'],
            transport = request.form['transport'],
        )
        db.session.add(wisata_baru)
        db.session.commit()

        # Simpan paket (3 tipe)
        for tipe in ['basic', 'standard', 'premium']:
            hpo  = int(request.form.get(f'harga_per_orang_{tipe}', 0) or 0)
            hgrp = int(request.form.get(f'harga_grup_{tipe}', 0) or 0)
            min_o = int(request.form.get(f'min_orang_{tipe}', 1) or 1)
            fas  = request.form.get(f'fasilitas_{tipe}', '')
            paket_baru = Paket(
                wisata_id       = wisata_baru.id,
                tipe            = tipe,
                harga_per_orang = hpo,
                harga_grup      = hgrp,
                min_orang       = min_o,
                fasilitas       = fas,
            )
            db.session.add(paket_baru)
        db.session.commit()

        flash(f'✅ Destinasi "{wisata_baru.nama}" berhasil ditambahkan!', 'success')
        return redirect(url_for('admin_index'))
    return render_template("admin/tambah.html")

@app.route('/admin/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_edit(id):
    tempat = Wisata.query.get_or_404(id)
    if request.method == 'POST':
        tempat.nama      = request.form['nama']
        tempat.lokasi    = request.form['lokasi']
        tempat.deskripsi = request.form['deskripsi']
        tempat.detail    = request.form['detail']
        tempat.tips      = request.form['tips']
        tempat.aktivitas = request.form['aktivitas']
        tempat.kuliner   = request.form['kuliner']
        tempat.transport = request.form['transport']

        foto = request.files.get('gambar')
        nama_file = simpan_foto(foto)
        if nama_file:
            tempat.gambar = nama_file

        # Update / buat paket
        for tipe in ['basic', 'standard', 'premium']:
            hpo  = int(request.form.get(f'harga_per_orang_{tipe}', 0) or 0)
            hgrp = int(request.form.get(f'harga_grup_{tipe}', 0) or 0)
            min_o = int(request.form.get(f'min_orang_{tipe}', 1) or 1)
            fas  = request.form.get(f'fasilitas_{tipe}', '')
            paket_obj = Paket.query.filter_by(wisata_id=tempat.id, tipe=tipe).first()
            if paket_obj:
                paket_obj.harga_per_orang = hpo
                paket_obj.harga_grup      = hgrp
                paket_obj.min_orang       = min_o
                paket_obj.fasilitas       = fas
            else:
                db.session.add(Paket(wisata_id=tempat.id, tipe=tipe,
                                     harga_per_orang=hpo, harga_grup=hgrp,
                                     min_orang=min_o, fasilitas=fas))

        db.session.commit()
        flash(f'✅ Destinasi "{tempat.nama}" berhasil diperbarui!', 'success')
        return redirect(url_for('admin_index'))
    return render_template("admin/edit.html", tempat=tempat)

@app.route('/admin/hapus/<int:id>', methods=['POST'])
@login_required
def admin_hapus(id):
    tempat = Wisata.query.get_or_404(id)
    nama = tempat.nama
    db.session.delete(tempat)
    db.session.commit()
    flash(f'🗑️ Destinasi "{nama}" berhasil dihapus.', 'info')
    return redirect(url_for('admin_index'))

@app.route('/admin/pemesanan')
@login_required
def admin_pemesanan():
    semua = Pemesanan.query.order_by(Pemesanan.dibuat_pada.desc()).all()
    return render_template("admin/pemesanan.html", pemesanan=semua)

@app.route('/admin/pemesanan/status/<int:id>', methods=['POST'])
@login_required
def admin_pemesanan_status(id):
    p = Pemesanan.query.get_or_404(id)
    p.status = request.form.get('status', p.status)
    # Update status bayar jika ada
    status_bayar = request.form.get('status_bayar')
    if status_bayar:
        p.status_bayar = status_bayar
    db.session.commit()
    flash(f'✅ Status pemesanan #{id} diperbarui.', 'success')
    return redirect(url_for('admin_pemesanan'))

@app.route('/admin/pemesanan/hapus/<int:id>', methods=['POST'])
@login_required
def admin_pemesanan_hapus(id):
    p = Pemesanan.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash('🗑️ Pemesanan berhasil dihapus.', 'info')
    return redirect(url_for('admin_pemesanan'))

@app.route('/admin/feedback')
@login_required
def admin_feedback():
    semua = Feedback.query.order_by(Feedback.dibuat_pada.desc()).all()
    return render_template("admin/feedback.html", feedback=semua)

@app.route('/admin/feedback/hapus/<int:id>', methods=['POST'])
@login_required
def admin_feedback_hapus(id):
    f = Feedback.query.get_or_404(id)
    db.session.delete(f)
    db.session.commit()
    flash('🗑️ Feedback berhasil dihapus.', 'info')
    return redirect(url_for('admin_feedback'))

@app.route('/admin/ulasan')
@login_required
def admin_ulasan():
    semua = Ulasan.query.order_by(Ulasan.dibuat_pada.desc()).all()
    return render_template("admin/ulasan.html", ulasan=semua)

@app.route('/admin/ulasan/hapus/<int:id>', methods=['POST'])
@login_required
def admin_ulasan_hapus(id):
    u = Ulasan.query.get_or_404(id)
    db.session.delete(u)
    db.session.commit()
    flash('🗑️ Ulasan berhasil dihapus.', 'info')
    return redirect(url_for('admin_ulasan'))

@app.route('/admin/member')
@login_required
def admin_member():
    semua = Member.query.order_by(Member.id.asc()).all()
    return render_template("admin/member.html", members=semua)

@app.route('/admin/member/hapus/<int:id>', methods=['POST'])
@login_required
def admin_member_hapus(id):
    m = Member.query.get_or_404(id)
    if m.foto_profil:
        path_foto = os.path.join(PROFIL_FOLDER, m.foto_profil)
        if os.path.exists(path_foto):
            os.remove(path_foto)
    db.session.delete(m)
    db.session.commit()
    flash('🗑️ Member berhasil dihapus.', 'info')
    return redirect(url_for('admin_member'))


if __name__ == '__main__':
    app.run(debug=True)