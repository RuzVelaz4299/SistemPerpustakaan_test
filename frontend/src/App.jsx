import {useEffect,useMemo,useState} from 'react';
import {Routes,Route,Link,NavLink,Navigate,Outlet,useNavigate,useLocation} from 'react-router-dom';
import {BookOpen,Menu,X,ArrowRight,Search,Users,ClipboardList,RotateCcw,Receipt,LayoutDashboard,Library,LogOut,Plus,Pencil,Trash2,RefreshCw,Eye,EyeOff,LockKeyhole,BookMarked,ChevronRight} from 'lucide-react';
import {api,dataOf,errorOf} from './api';
import { useAuth } from "./auth/AuthContext";

function Cover({book}){const isbn=String(book?.isbn||'').replace(/[^0-9Xx]/g,'');const [failed,setFailed]=useState(!isbn);return <div className="cover">{!failed&&<img loading="lazy" src={`https://covers.openlibrary.org/b/isbn/${encodeURIComponent(isbn)}-M.jpg`} alt={`Cover ${book?.judul||'buku'}`} onError={()=>setFailed(true)}/>}}{failed&&<div className="cover-fallback"><BookOpen size={28}/><small>{book?.judul||'Koleksi Buku'}</small></div>}</div>}
function PublicLayout({children}){const [open,setOpen]=useState(false);return <><header className="public-nav"><Link className="brand" to="/"><span className="brand-icon"><BookOpen/></span>RuangBaca</Link><button className="icon mobile-menu" onClick={()=>setOpen(!open)}>{open?<X/>:<Menu/>}</button><nav className={open?'nav-links nav-open':'nav-links'}><a href="/#beranda" onClick={()=>setOpen(false)}>Beranda</a><a href="/#katalog" onClick={()=>setOpen(false)}>Katalog</a><a href="/#fitur" onClick={()=>setOpen(false)}>Fitur</a><a href="/#tentang" onClick={()=>setOpen(false)}>Tentang</a><Link to="/login" onClick={()=>setOpen(false)}>Masuk</Link><Link className="btn btn-primary" to="/register" onClick={()=>setOpen(false)}>Daftar</Link></nav></header>{children}<footer className="footer"><b>RuangBaca</b><span>Sistem Informasi Perpustakaan · Proyek Basis Data 2026</span></footer></>}
function Landing(){const [books,setBooks]=useState([]),[loading,setLoading]=useState(true),[err,setErr]=useState(''),[query,setQuery]=useState('');useEffect(()=>{api.get('/buku').then(r=>{const d=dataOf(r);setBooks(Array.isArray(d)?d:(d?.items||[]))}).catch(e=>setErr(errorOf(e))).finally(()=>setLoading(false))},[]);const list=useMemo(()=>books.filter(b=>`${b.judul||''} ${b.penulis||''} ${b.kategori||''}`.toLowerCase().includes(query.toLowerCase())),[books,query]);const features=[[Library,'Manajemen Buku','Kelola katalog, informasi, dan ketersediaan stok.'],[Users,'Data Anggota','Kelola identitas dan status keanggotaan.'],[ClipboardList,'Peminjaman','Catat transaksi peminjaman buku.'],[RotateCcw,'Pengembalian','Catat pengembalian dan pembaruan stok.'],[Receipt,'Manajemen Denda','Pantau keterlambatan dan pembayaran denda.'],[LayoutDashboard,'Dashboard','Pantau ringkasan operasional perpustakaan.']];return <PublicLayout><section className="hero" id="beranda"><div><div className="eyebrow">PERPUSTAKAAN DALAM GENGGAMAN</div><h1>Temukan pengetahuan,<br/><em>mulai dari satu buku.</em></h1><p>Jelajahi koleksi, pantau ketersediaan, dan nikmati layanan perpustakaan yang lebih tertata melalui satu sistem.</p><div className="actions"><a className="btn btn-primary" href="#katalog">Jelajahi Koleksi <ArrowRight size={16}/></a><Link className="btn btn-plain" to="/login">Masuk ke Sistem</Link></div><div className="hero-note"><span/> Katalog terhubung ke database perpustakaan</div></div><div className="hero-visual"><div className="rings"/><div className="book-shape shape-one"/><div className="book-shape shape-two"/><div className="book-shape shape-three"/><div className="float-label"><BookOpen size={17}/> Ruang untuk bertumbuh</div></div></section><section className="section" id="katalog"><div className="section-head"><div><div className="eyebrow">KOLEKSI PERPUSTAKAAN</div><h2>Jelajahi katalog buku</h2><p>Data katalog dimuat langsung dari database perpustakaan.</p></div><div className="search"><Search size={17}/><input placeholder="Cari judul, penulis, kategori..." value={query} onChange={e=>setQuery(e.target.value)}/></div></div>{loading?<div className="empty">Memuat katalog…</div>:err?<div className="empty error">Katalog belum dapat dimuat: {err}</div>:list.length===0?<div className="empty">Tidak ada buku yang cocok.</div>:<div className="books">{list.map(b=><article className="book-card" key={b.id_buku}><Cover book={b}/><div className="book-info"><small>{b.kategori||'Koleksi'}</small><h3>{b.judul}</h3><p>{b.penulis||'Penulis tidak tersedia'}</p><div className="book-bottom"><span>Stok: <b>{b.stok_tersedia??'—'}</b></span><Link to="/login">Pinjam <ArrowRight size={13}/></Link></div></div></article>)}</div>}</section><section className="section feature-section" id="fitur"><div className="section-head centered"><div className="eyebrow">LAYANAN SISTEM</div><h2>Semua kebutuhan, satu tempat</h2><p>Fitur operasional dapat diakses setelah masuk ke sistem.</p></div><div className="features">{features.map(([Icon,title,desc])=><article className="feature" key={title}><div className="feature-icon"><Icon/></div><h3>{title}</h3><p>{desc}</p><Link to="/login">Login untuk mengakses <ArrowRight size={13}/></Link></article>)}</div></section><section className="about" id="tentang"><div><div className="eyebrow">TENTANG SISTEM</div><h2>Pengelolaan perpustakaan yang lebih terstruktur.</h2><p>Sistem mengintegrasikan MySQL dan REST API Python Flask untuk mengelola buku, anggota, peminjaman, pengembalian, dan denda.</p></div><Link className="btn btn-primary" to="/login">Mulai Sekarang <ArrowRight size={16}/></Link></section></PublicLayout>}

function Auth({ mode }) {
  const {
    login,
    register,
    authAvailable
  } = useAuth();

  const [form, setForm] = useState({
    nama: "",
    email: "",
    password: "",
    confirm: ""
  });

  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const nav = useNavigate();
  const loc = useLocation();

  async function submit(e) {
    e.preventDefault();

    setError("");
    setMessage("");

    if (mode === "register") {
      if (form.password !== form.confirm) {
        return setError(
          "Konfirmasi kata sandi tidak sama."
        );
      }

      if (form.password.length < 8) {
        return setError(
          "Kata sandi minimal 8 karakter."
        );
      }
    }

    setBusy(true);

    try {
      if (mode === "register") {
        await register({
          nama: form.nama,
          email: form.email,
          password: form.password
        });

        setMessage(
          "Pendaftaran berhasil. Silakan masuk."
        );

        setTimeout(() => nav("/login"), 1000);

      } else {
        await login({
          email: form.email,
          password: form.password
        });

        nav(
          loc.state?.from?.pathname || "/dashboard",
          { replace: true }
        );
      }

    } catch (e) {
      setError(errorOf(e));

      if (e?.response?.status === 404) {
        setError(
          "Endpoint autentikasi belum tersedia. " +
          "Periksa konfigurasi backend Flask."
        );
      }

    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">

      <Link className="back" to="/">
        ← Kembali ke beranda
      </Link>

      <form
        className="auth-card"
        onSubmit={submit}
      >

        <Link to="/" className="brand auth-brand">
          <span className="brand-icon">
            <BookOpen />
          </span>
          RuangBaca
        </Link>

        <h1>
          {mode === "login"
            ? "Selamat datang kembali"
            : "Buat akun baru"}
        </h1>

        <p>
          {mode === "login"
            ? "Masuk untuk mengelola layanan perpustakaan."
            : "Daftarkan akun untuk mengakses sistem."}
        </p>

        {!authAvailable && (
          <div className="alert error">
            Layanan autentikasi belum tersedia.
          </div>
        )}

        {mode === "register" && (
          <label>
            Nama lengkap

            <input
              type="text"
              required
              value={form.nama}
              onChange={(e) =>
                setForm({
                  ...form,
                  nama: e.target.value
                })
              }
            />
          </label>
        )}

        <label>
          Email

          <input
            type="email"
            required
            value={form.email}
            onChange={(e) =>
              setForm({
                ...form,
                email: e.target.value
              })
            }
            placeholder="nama@email.com"
          />
        </label>

        <label>
          Kata sandi

          <div className="password">
            <input
              type={show ? "text" : "password"}
              required
              minLength="8"
              value={form.password}
              onChange={(e) =>
                setForm({
                  ...form,
                  password: e.target.value
                })
              }
            />

            <button
              type="button"
              className="icon"
              onClick={() => setShow(!show)}
            >
              {show ? <EyeOff /> : <Eye />}
            </button>
          </div>
        </label>

        {mode === "register" && (
          <label>
            Konfirmasi kata sandi

            <input
              type="password"
              required
              value={form.confirm}
              onChange={(e) =>
                setForm({
                  ...form,
                  confirm: e.target.value
                })
              }
            />
          </label>
        )}

        {error && (
          <div className="alert error">
            {error}
          </div>
        )}

        {message && (
          <div className="alert success">
            {message}
          </div>
        )}

        <button
          className="btn btn-primary full"
          disabled={busy || !authAvailable}
        >
          {busy
            ? "Memproses..."
            : mode === "login"
              ? "Masuk"
              : "Daftar"}
        </button>

        <div className="switch">
          {mode === "login" ? (
            <>
              Belum memiliki akun?{" "}
              <Link to="/register">
                Daftar sekarang
              </Link>
            </>
          ) : (
            <>
              Sudah memiliki akun?{" "}
              <Link to="/login">
                Masuk
              </Link>
            </>
          )}
        </div>

      </form>

      <small className="auth-foot">
        Sistem Informasi Perpustakaan
      </small>

    </div>
  );
}


function Guard() {
  const {
    user,
    checking,
    authAvailable
  } = useAuth();

  const location = useLocation();

  if (checking) {
    return (
      <div className="empty">
        Memeriksa sesi pengguna...
      </div>
    );
  }

  if (!authAvailable) {
    return (
      <div className="empty auth-required">
        <h2>Autentikasi belum tersedia</h2>

        <p>
          Dashboard membutuhkan endpoint
          autentikasi Flask yang aktif.
        </p>

        <Link to="/" className="btn btn-primary">
          Kembali ke beranda
        </Link>
      </div>
    );
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location }}
      />
    );
  }

  return <Outlet />;
}

const navItems=[['/dashboard','Ringkasan',LayoutDashboard],['/dashboard/buku','Katalog Buku',Library],['/dashboard/anggota','Data Anggota',Users],['/dashboard/peminjaman','Peminjaman',ClipboardList],['/dashboard/pengembalian','Pengembalian',RotateCcw],['/dashboard/denda','Manajemen Denda',Receipt]];

function Shell() {
  const [open, setOpen] = useState(false);

  const { logout } = useAuth();

  async function handleLogout() {
    try {
      await logout();
      window.location.assign("/");
    } catch (error) {
      alert(errorOf(error));
    }
  }

  return (
    <div className="shell">

      {open && (
        <button
          className="backdrop"
          onClick={() => setOpen(false)}
        />
      )}

      <aside
        className={
          open
            ? "sidebar sidebar-open"
            : "sidebar"
        }
      >
        <div className="side-brand">
          <span className="brand-icon">
            <BookOpen />
          </span>

          RuangBaca

          <button
            className="icon side-close"
            onClick={() => setOpen(false)}
          >
            <X />
          </button>
        </div>

        <small className="side-label">
          MENU UTAMA
        </small>

        {navItems.map(
          ([to, label, Icon]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/dashboard"}
              onClick={() => setOpen(false)}
            >
              <Icon size={18} />
              {label}
            </NavLink>
          )
        )}

        <button
          className="side-logout"
          onClick={handleLogout}
        >
          <LogOut size={17} />
          Keluar
        </button>

      </aside>

      <main className="main-area">

        <header className="topbar">
          <button
            className="icon mobile-toggle"
            onClick={() => setOpen(true)}
          >
            <Menu />
          </button>

          <span>
            Sistem Manajemen Perpustakaan
          </span>

          <span>Dashboard</span>
        </header>

        <div className="main-content">
          <Outlet />
        </div>

        <nav className="bottom-nav">
          {navItems.slice(0, 5).map(
            ([to, label, Icon]) => (
              <NavLink
                key={to}
                to={to}
                end={to === "/dashboard"}
              >
                <Icon size={17} />
                <small>{label.split(" ")[0]}</small>
              </NavLink>
            )
          )}
        </nav>

      </main>

    </div>
  );
}

function Dashboard(){const [d,setD]=useState({b:[],a:[],p:[],f:[]}),[error,setError]=useState('');useEffect(()=>{Promise.all([api.get('/buku'),api.get('/anggota'),api.get('/peminjaman'),api.get('/denda')]).then(([b,a,p,f])=>setD({b:dataOf(b)||[],a:dataOf(a)||[],p:dataOf(p)||[],f:dataOf(f)||[]})).catch(e=>setError(errorOf(e)))},[]);const stats=[[BookOpen,'Total Buku',d.b.length,'/dashboard/buku'],[Users,'Total Anggota',d.a.length,'/dashboard/anggota'],[ClipboardList,'Peminjaman Aktif',d.p.filter(x=>x.status==='berjalan').length,'/dashboard/peminjaman'],[Receipt,'Denda Belum Lunas',d.f.filter(x=>x.status_pembayaran==='belum_bayar').length,'/dashboard/denda']];return <><PageTitle title="Dashboard" desc="Pantau aktivitas perpustakaan dari satu tempat."/>{error&&<div className="alert error">{error}</div>}<div className="stats">{stats.map(([Icon,label,val,to])=><Link to={to} className="stat" key={label}><div><Icon/></div><span>{label}</span><b>{val}</b><small>Lihat detail <ChevronRight size={13}/></small></Link>)}</div><section className="data-panel"><div className="panel-head"><div><h2>Transaksi terbaru</h2><p>Data peminjaman dari API.</p></div><Link to="/dashboard/peminjaman">Lihat semua</Link></div><div className="table-scroll"><table><thead><tr><th>ID</th><th>Anggota</th><th>Tanggal pinjam</th><th>Jatuh tempo</th><th>Status</th></tr></thead><tbody>{d.p.slice(0,8).map(x=><tr key={x.id_peminjaman}><td>#{x.id_peminjaman}</td><td>{x.nama_anggota||x.id_anggota}</td><td>{x.tanggal_pinjam}</td><td>{x.tanggal_jatuh_tempo}</td><td><span className="badge">{x.status}</span></td></tr>)}</tbody></table></div></section></>}
function PageTitle({title,desc,action}){return <div className="page-title"><div><div className="eyebrow">PENGELOLAAN PERPUSTAKAAN</div><h1>{title}</h1><p>{desc}</p></div>{action}</div>}
const resource={buku:{title:'Katalog Buku',url:'/buku',id:'id_buku',fields:[['isbn','ISBN'],['judul','Judul'],['penulis','Penulis'],['penerbit','Penerbit'],['tahun_terbit','Tahun terbit','number'],['kategori','Kategori'],['stok_total','Stok total','number'],['stok_tersedia','Stok tersedia','number']]},anggota:{title:'Data Anggota',url:'/anggota',id:'id_anggota',fields:[['nama','Nama'],['email','Email','email'],['no_hp','Nomor HP'],['alamat','Alamat'],['status','Status']]}};
function Resource({type}){const c=resource[type],[rows,setRows]=useState([]),[q,setQ]=useState(''),[error,setError]=useState(''),[form,setForm]=useState(null),[success,setSuccess]=useState('');async function load(){try{const r=await api.get(c.url);setRows(dataOf(r)||[])}catch(e){setError(errorOf(e))}}useEffect(()=>{load()},[type]);const visible=rows.filter(x=>JSON.stringify(x).toLowerCase().includes(q.toLowerCase()));async function save(e){e.preventDefault();try{const body=Object.fromEntries(c.fields.map(([k])=>[k,form[k]===''?null:form[k]]));if(form[c.id])await api.put(`${c.url}/${form[c.id]}`,body);else await api.post(c.url,body);setForm(null);setSuccess('Data berhasil disimpan.');load()}catch(e){setError(errorOf(e))}}async function del(x){if(!confirm('Hapus data ini?'))return;try{await api.delete(`${c.url}/${x[c.id]}`);load()}catch(e){setError(errorOf(e))}}return <><PageTitle title={c.title} desc="Kelola data yang tersimpan pada database." action={<button className="btn btn-primary" onClick={()=>setForm({})}><Plus size={16}/> Tambah</button>}/><div className="toolbar"><div className="search"><Search size={16}/><input placeholder="Cari data…" value={q} onChange={e=>setQ(e.target.value)}/></div><button className="btn btn-plain" onClick={load}><RefreshCw size={15}/> Muat ulang</button></div>{error&&<div className="alert error">{error}</div>}{success&&<div className="alert success">{success}</div>}{type==='buku'?<div className="books admin-books">{visible.map(x=><article className="book-card" key={x[c.id]}><Cover book={x}/><div className="book-info"><small>{x.kategori}</small><h3>{x.judul}</h3><p>{x.penulis}</p><div className="book-bottom"><span>Stok: {x.stok_tersedia}</span><button className="text-action" onClick={()=>setForm(x)}>Ubah</button><button className="text-action danger-text" onClick={()=>del(x)}>Hapus</button></div></div></article>)}</div>:<div className="data-panel table-scroll"><table><thead><tr><th>ID</th><th>Nama</th><th>Email</th><th>Telepon</th><th>Status</th><th>Aksi</th></tr></thead><tbody>{visible.map(x=><tr key={x[c.id]}><td>#{x[c.id]}</td><td>{x.nama}</td><td>{x.email}</td><td>{x.no_hp||'—'}</td><td><span className="badge">{x.status}</span></td><td><button className="text-action" onClick={()=>setForm(x)}>Ubah</button> <button className="text-action danger-text" onClick={()=>del(x)}>Hapus</button></td></tr>)}</tbody></table></div>}{form&&<div className="modal-bg"><form className="modal" onSubmit={save}><div className="panel-head"><h2>{form[c.id]?'Ubah':'Tambah'} {c.title}</h2><button type="button" className="icon" onClick={()=>setForm(null)}><X/></button></div>{c.fields.map(([k,label,t])=><label key={k}>{label}<input type={t||'text'} required={['judul','penulis','nama','email'].includes(k)} value={form[k]??''} onChange={e=>setForm({...form,[k]:(t==='number'&&e.target.value!=='')?Number(e.target.value):e.target.value})}/></label>)}<div className="modal-actions"><button type="button" className="btn btn-plain" onClick={()=>setForm(null)}>Batal</button><button className="btn btn-primary">Simpan</button></div></form></div>}</>}
function Loans(){const [rows,setRows]=useState([]),[err,setErr]=useState(''),[show,setShow]=useState(false),[members,setMembers]=useState([]),[books,setBooks]=useState([]),[f,setF]=useState({id_anggota:'',buku_ids:[],tanggal_pinjam:new Date().toISOString().slice(0,10),tanggal_jatuh_tempo:''});async function load(){try{const [p,a,b]=await Promise.all([api.get('/peminjaman'),api.get('/anggota'),api.get('/buku')]);setRows(dataOf(p)||[]);setMembers(dataOf(a)||[]);setBooks(dataOf(b)||[])}catch(e){setErr(errorOf(e))}}useEffect(()=>{load()},[]);async function submit(e){e.preventDefault();try{await api.post('/peminjaman',{id_anggota:Number(f.id_anggota),buku_ids:f.buku_ids.map(Number),tanggal_pinjam:f.tanggal_pinjam,tanggal_jatuh_tempo:f.tanggal_jatuh_tempo});setShow(false);load()}catch(e){setErr(errorOf(e))}}return <><PageTitle title="Peminjaman" desc="Catat dan pantau transaksi peminjaman." action={<button className="btn btn-primary" onClick={()=>setShow(!show)}><Plus size={16}/> Buat peminjaman</button>}/>{err&&<div className="alert error">{err}</div>}{show&&<form className="data-panel transaction-form" onSubmit={submit}><label>Anggota<select required value={f.id_anggota} onChange={e=>setF({...f,id_anggota:e.target.value})}><option value="">Pilih anggota</option>{members.map(m=><option key={m.id_anggota} value={m.id_anggota}>{m.nama} · {m.email}</option>)}</select></label><label>Tanggal pinjam<input type="date" required value={f.tanggal_pinjam} onChange={e=>setF({...f,tanggal_pinjam:e.target.value})}/></label><label>Jatuh tempo<input type="date" required value={f.tanggal_jatuh_tempo} onChange={e=>setF({...f,tanggal_jatuh_tempo:e.target.value})}/></label><label className="wide">Pilih buku (Ctrl/Command untuk memilih lebih dari satu)<select multiple value={f.buku_ids} onChange={e=>setF({...f,buku_ids:[...e.target.selectedOptions].map(o=>o.value)})}>{books.filter(b=>b.stok_tersedia>0).map(b=><option value={b.id_buku} key={b.id_buku}>{b.judul} · stok {b.stok_tersedia}</option>)}</select></label><button className="btn btn-primary">Simpan transaksi</button></form>}<DataTable rows={rows} cols={['id_peminjaman','nama_anggota','tanggal_pinjam','tanggal_jatuh_tempo','status']}/></>}
function Returns(){const [rows,setRows]=useState([]),[err,setErr]=useState(''),[msg,setMsg]=useState('');async function load(){try{const r=await api.get('/peminjaman?status=berjalan');setRows(dataOf(r)||[])}catch(e){setErr(errorOf(e))}}useEffect(()=>{load()},[]);async function ret(id){if(!confirm(`Proses pengembalian seluruh item transaksi #${id}?`))return;try{await api.post(`/peminjaman/${id}/kembali`,{});setMsg('Pengembalian berhasil diproses.');load()}catch(e){setErr(errorOf(e))}}return <><PageTitle title="Pengembalian" desc="Daftar transaksi peminjaman yang masih berjalan."/><Alerts error={err} success={msg}/><div className="data-panel table-scroll"><table><thead><tr><th>ID</th><th>Anggota</th><th>Jumlah buku</th><th>Jatuh tempo</th><th>Aksi</th></tr></thead><tbody>{rows.map(x=><tr key={x.id_peminjaman}><td>#{x.id_peminjaman}</td><td>{x.nama_anggota||x.id_anggota}</td><td>{x.jumlah_buku}</td><td>{x.tanggal_jatuh_tempo}</td><td><button className="btn btn-primary btn-sm" onClick={()=>ret(x.id_peminjaman)}>Kembalikan</button></td></tr>)}</tbody></table>{!rows.length&&<div className="empty">Tidak ada transaksi aktif.</div>}</div></>}
function Fines(){const [rows,setRows]=useState([]),[err,setErr]=useState(''),[msg,setMsg]=useState('');async function load(){try{const r=await api.get('/denda');setRows(dataOf(r)||[])}catch(e){setErr(errorOf(e))}}useEffect(()=>{load()},[]);async function pay(id){if(!confirm(`Tandai denda #${id} lunas?`))return;try{await api.put(`/denda/${id}/bayar`);setMsg('Pembayaran berhasil.');load()}catch(e){setErr(errorOf(e))}}const money=n=>new Intl.NumberFormat('id-ID',{style:'currency',currency:'IDR',maximumFractionDigits:0}).format(Number(n||0));return <><PageTitle title="Manajemen Denda" desc="Tarif denda proyek Rp2.000 per hari per buku."/><Alerts error={err} success={msg}/><div className="data-panel table-scroll"><table><thead><tr><th>ID</th><th>ID detail</th><th>Hari terlambat</th><th>Total</th><th>Status</th><th>Tanggal bayar</th><th>Aksi</th></tr></thead><tbody>{rows.map(x=><tr key={x.id_denda}><td>#{x.id_denda}</td><td>{x.id_detail}</td><td>{x.hari_terlambat}</td><td>{money(x.total_denda)}</td><td><span className="badge">{x.status_pembayaran}</span></td><td>{x.tanggal_bayar||'—'}</td><td>{x.status_pembayaran==='belum_bayar'&&<button className="btn btn-primary btn-sm" onClick={()=>pay(x.id_denda)}>Bayar</button>}</td></tr>)}</tbody></table>{!rows.length&&<div className="empty">Belum ada catatan denda.</div>}</div></>}
function DataTable({rows,cols}){return <div className="data-panel table-scroll"><table><thead><tr>{cols.map(c=><th key={c}>{c.replaceAll('_',' ')}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{cols.map(c=><td key={c}>{r[c]??'—'}</td>)}</tr>)}</tbody></table>{!rows.length&&<div className="empty">Belum ada data.</div>}</div>}
function Alerts({error,success}){return <>{error&&<div className="alert error">{error}</div>}{success&&<div className="alert success">{success}</div>}</>}
export default function App(){return <Routes><Route path="/" element={<Landing/>}/><Route path="/login" element={<Auth mode="login"/>}/><Route path="/register" element={<Auth mode="register"/>}/><Route element={<Guard/>}><Route path="/dashboard" element={<Shell/>}><Route index element={<Dashboard/>}/><Route path="buku" element={<Resource type="buku"/>}/><Route path="anggota" element={<Resource type="anggota"/>}/><Route path="peminjaman" element={<Loans/>}/><Route path="pengembalian" element={<Returns/>}/><Route path="denda" element={<Fines/>}/></Route></Route><Route path="*" element={<Navigate to="/" replace/>}/></Routes>}
