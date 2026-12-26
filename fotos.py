"""Fotos en orden · organizador local de fotografías."""
import os, sys, queue, threading, hashlib, shutil, csv, re, time
from collections import Counter
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image
from pillow_heif import register_heif_opener
register_heif_opener()

FORMATS = set('.jpg .jpeg .jpe .jfif .png .webp .tif .tiff .heic .heif .avif .bmp .gif .mpo'.split())
BLOCKS = ('01 Enero-Abril', '02 Mayo-Agosto', '03 Septiembre-Diciembre')


VIDEOS = {'.mov', '.mp4'}
FORMATS.update(VIDEOS)


MONTHS = 'Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre'.split()
MODES = ((1,'Mes a mes'), (3,'Trimestre'), (4,'Cuatrimestre'), (6,'Semestre'), (12,'Solo año'))


def plans(rows, dst):
    """Calcula las cinco vistas a partir de un solo análisis mensual."""
    monthly = Counter(rel for _,rel,_ in rows)
    result, exists = {}, {}
    for n,_ in MODES:
        paths, counts = {}, Counter()
        for rel, count in monthly.items():
            key = rel if rel == Path('Otros') else period(datetime(int(rel.parts[0]),int(rel.name[:2]),1), n)
            paths[rel] = key
            counts[key] += count
        folders = set(counts) | {r.parent for r in counts if len(r.parts)>1}
        for folder in folders:
            if folder not in exists:
                exists[folder] = (dst/folder).is_dir()
        result[n] = paths, counts, {f for f in folders if not exists[f]}
    return result


def period(d, months):
    year = Path(f'{d.year:04d}')
    if months == 12:
        return year
    index = (d.month-1)//months
    first = MONTHS[index*months]
    last = '' if months == 1 else '-' + MONTHS[(index+1)*months-1]
    return year / f'{index+1:02d} {first}{last}'


def video_category(path, months=4):
    import av
    with path.open('rb') as source, av.open(source, format='mov') as container:
        videos = list(container.streams.video)
        if not videos:
            raise ValueError('No se encontró una pista de video.')
        metadata = [container.metadata] + [v.metadata for v in videos]
        for key in ('com.apple.quicktime.creationdate', 'date', 'creation_time'):
            for fields in metadata:
                value = fields.get(key, '').strip()
                if not re.match(r'^\d{4}-\d\d-\d\d(?:[ T]|$)', value):
                    continue
                try:
                    d = datetime.fromisoformat(value[:10])
                except ValueError:
                    continue
                if value.startswith(('1904-01-01', '1970-01-01T00:00:00')):
                    continue
                return period(d, months)
    return Path('Otros')


def category(path, months=4):
    if path.suffix.lower() in VIDEOS:
        return video_category(path, months)
    with Image.open(path) as im:
        ex = im.getexif()
        tags = ex.get_ifd(34665) if 34665 in ex else {}
        for value in (tags.get(36867), ex.get(36867)):
            if isinstance(value, bytes):
                value = value.decode('ascii', 'ignore')
            match = re.match(r'^(\d{4})[:-](\d\d)[:-](\d\d)(?:[ T]|$)', str(value).strip(' \x00'))
            if match:
                try:
                    d = datetime(*map(int, match.groups()))
                    return period(d, months)
                except ValueError:
                    pass
    return Path('Otros')


def link(p):
    return p.is_symlink() or getattr(p, 'is_junction', lambda: False)()


def signature(p):
    s = p.stat()
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


WORKERS = min(8, os.cpu_count() or 2)


DATE_PATTERNS = (
    (re.compile(r'(?<!\d)((?:19|20)\d{2})[-_. ](\d{1,2})[-_. ](\d{1,2})(?!\d)'), False),
    (re.compile(r'(?<!\d)((?:19|20)\d{2})(\d{2})(\d{2})(?=(?:[0-2]\d[0-5]\d[0-5]\d(?:\d{3})?)?(?!\d))'), False),
    (re.compile(r'(?<!\d)(\d{1,2})[-_. ](\d{1,2})[-_. ]((?:19|20)\d{2})(?!\d)'), True),
)


def filename_date(p):
    dates=set()
    for pattern, reverse in DATE_PATTERNS:
        for match in pattern.finditer(p.stem):
            parts=match.groups()[::-1] if reverse else match.groups()
            try: dates.add(datetime(*map(int,parts)))
            except ValueError: pass
    return dates.pop() if len(dates)==1 else None


def pending(rows, mapping, dst):
    return [(p,mapping[rel],sig) for p,rel,sig in rows if p.parent != dst/mapping[rel]]


def scan(src, dst, stop, report, months=4, use_names=False):
    from concurrent.futures import ThreadPoolExecutor
    from itertools import batched
    import stat
    rows, errors = [], []

    def candidates():
        for root, dirs, files in os.walk(src, onerror=lambda e: errors.append(str(e))):
            if stop.is_set(): return
            base = Path(root)
            dirs[:] = [d for d in dirs if not link(base/d) and (base/d).resolve() != dst]
            for name in files:
                if stop.is_set(): return
                if os.path.splitext(name)[1].lower() in FORMATS:
                    yield base/name

    def inspect(p):
        if stop.is_set(): return None, None
        try:
            s = p.lstat()
            if not stat.S_ISREG(s.st_mode): return None, None
            sig = s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns
            rel=category(p, months)
            if use_names and rel == Path('Otros'):
                date=filename_date(p)
                if date is not None: rel=period(date, months)
            return (p, rel, sig), None
        except Exception as e:
            return None, f'{p}: {e}'

    # Lotes limitados: no encolar toda la biblioteca y conservar el orden.
    Image.init()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for batch in batched(candidates(), WORKERS*8):
            for row, error in pool.map(inspect, batch):
                if stop.is_set(): return [], errors
                if error: errors.append(error)
                if row:
                    rows.append(row)
                    report(f'{len(rows):,} archivos  ·  hasta {WORKERS} hilos  ·  {row[0].name}')
    return ([] if stop.is_set() else rows), errors


def direct_move(p, target, sig):
    import errno
    try:
        if os.name == 'nt':
            # Windows rename no sustituye archivos existentes ni cruza volúmenes.
            os.rename(p, target)
            return True
        # En POSIX rename podría sobrescribir. link crea el nombre en exclusiva.
        os.link(p, target, follow_symlinks=False)
    except FileExistsError:
        raise
    except OSError as e:
        if getattr(e, 'winerror', None) == 17 or e.errno in (errno.EXDEV, errno.ENOTSUP, errno.ENOSYS, errno.EPERM, errno.EMLINK):
            return False
        raise
    if signature(target) != sig or signature(p) != sig or link(p):
        raise OSError(f'Archivo modificado; revisar ambas rutas, incluido {target}')
    try:
        p.unlink()
    except OSError as e:
        raise OSError(f'Se creó {target} pero no se pudo quitar el original: {e}') from e
    return True


def transfer(p, folder, sig):
    folder.mkdir(parents=True, exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError('Destino redirigido por un enlace.')
    same_volume = sig[0] == folder.stat().st_dev
    n = 1
    while True:
        target = folder/(p.name if n == 1 else f'{p.stem} ({n}){p.suffix}')
        if link(p) or signature(p) != sig:
            raise ValueError('El original cambió después de la revisión.')
        try:
            if same_volume and direct_move(p, target, sig):
                return target
            out = target.open('xb')
            break
        except FileExistsError:
            n += 1
    try:
        digest = hashlib.sha256()
        with out, p.open('rb') as inp:
            while chunk := inp.read(1024*1024):
                out.write(chunk)
                digest.update(chunk)
            out.flush()
            os.fsync(out.fileno())
        with target.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').digest() != digest.digest():
                raise OSError('La copia no coincide con el original.')
        if link(p) or signature(p) != sig:
            raise OSError('El original cambió durante la copia.')
        shutil.copystat(p, target)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    try:
        p.unlink()
    except OSError as e:
        raise OSError(f'Copia verificada en {target}; no se pudo quitar el original: {e}') from e
    return target


def organize(rows, dst, stop, report):
    dst.mkdir(parents=True, exist_ok=True)
    log = dst / datetime.now().strftime('Movimientos_%Y%m%d_%H%M%S_%f.csv')
    done, errors = 0, []
    with log.open('x', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['Origen', 'Destino', 'Resultado'])
        for i, (p, rel, sig) in enumerate(rows, 1):
            if stop.is_set():
                break
            report(f'{i} de {len(rows)}  ·  {p.name}')
            try:
                dest = transfer(p, dst/rel, sig)
            except Exception as e:
                errors.append(f'{p}: {e}')
                writer.writerow([str(p), '', str(e)])
            else:
                done += 1
                writer.writerow([str(p), str(dest), 'Movida'])
            f.flush()
    return done, errors, log


class App:
    def __init__(self, w):
        self.w = w
        w.title('Fotos en orden')
        from vista import build
        self.q = queue.Queue(); self.stop = threading.Event(); self.busy = False
        self.paths = []; self.controls = []; self.mode=tk.IntVar(value=4)
        build(self, MODES)
        self.reset()
        w.protocol('WM_DELETE_WINDOW',self.close); w.after(80,self.poll)

    def choose(self,i):
        path = filedialog.askdirectory(mustexist=(i==0))
        if path:
            self.paths[i].set(path)
            if not i and not self.paths[1].get():
                self.paths[1].set(str(Path(path)/'Fotos organizadas'))

    def reset(self,*args):
        self.rows=[]; self.errors=[]; self.move.config(state='disabled'); self.detail.pack_forget()
        from vista import render
        self.plans={}; self.moves=[]; self.pending=pending; render(self)
        self.status.config(text='Elige el origen y el destino. Analizar no mueve archivos.')

    def analyze(self):
        self.reset()
        try:
            if not all(v.get().strip() for v in self.paths): raise ValueError('Selecciona el origen y el destino.')
            src,dst = [Path(v.get().strip().strip('"')).expanduser().resolve() for v in self.paths]
            if not src.is_dir() or (dst.exists() and not dst.is_dir()): raise ValueError('Comprueba las rutas de las carpetas.')
            if dst in src.parents: raise ValueError('El destino no puede ser una carpeta superior al origen. Puedes elegir el mismo origen.')
            self.in_place=src==dst
        except Exception as e:
            return messagebox.showerror('Carpetas',str(e))
        self.dst = dst; self.start(scan,src,dst)

    def confirm(self):
        if not self.moves or self.busy: return
        source='Metadatos y nombre' if self.use_names.get() else 'Solo metadatos'
        place='Se reorganizará la misma carpeta y sus subcarpetas.' if self.in_place else 'Destino:'
        to_other=sum(rel==Path('Otros') for _,rel,_ in self.moves)
        prompt=(f'{source}  ·  {dict(MODES)[self.mode.get()]}\n{place}\n{self.dst}\n\n'
                f'Archivos a mover: {len(self.moves)} (a Otros: {to_other})\n'
                f'Ya en su sitio: {len(self.rows)-len(self.moves)}\nCarpetas nuevas: {len(self.plans[self.mode.get()][2])}\n\n'
                'Se recomienda tener un respaldo. ¿Continuar?')
        if messagebox.askyesno('Confirmar movimiento',prompt,default='no'):
            self.start(organize,self.moves,self.dst)

    def start(self,fn,*args):
        options = {'months':1,'use_names':self.use_names.get()} if fn==scan else {}
        self.busy=True; self.stop.clear(); self.bar.start(); self.cancel.config(state='normal')
        for c in self.controls+[self.move]: c.config(state='disabled')
        self.status.config(text='Analizando…' if fn==scan else 'Moviendo archivos…')
        def work():
            last=0
            def report(text):
                nonlocal last
                if time.monotonic()-last > .12:
                    last=time.monotonic(); self.q.put(('progress',text))
            try:
                result=fn(*args,self.stop,report,**options)
                if fn==scan: result=(*result,plans(result[0],args[1]))
                self.q.put((fn,result))
            except Exception as e: self.q.put(('error',str(e)))
        threading.Thread(target=work).start()

    def poll(self):
        self.w.after(80,self.poll)
        while not self.q.empty():
            key,result=self.q.get()
            if key=='progress': self.status.config(text=result[:90]); continue
            self.busy=False; self.bar.stop(); self.cancel.config(state='disabled')
            for c in self.controls: c.config(state='normal')
            self.reset()
            if key=='error':
                self.status.config(text='Proceso interrumpido. Vuelve a analizar.')
                messagebox.showerror('No se pudo completar',result); continue
            if key==scan:
                from vista import render
                self.rows,self.errors,self.plans=result
                render(self)
                text=('Elige una opción para comparar sin volver a analizar.' if self.rows else 'No se encontraron archivos compatibles.')
                if self.stop.is_set(): text='Análisis detenido.'; self.move.config(state='disabled')
            else:
                done,self.errors,log=result
                text=('Detenido' if self.stop.is_set() else 'Finalizado')+f'  ·  {done} archivos movidos  ·  {len(self.errors)} incidencias'
                messagebox.showinfo('Fotos en orden',f'{text}\n\nRegistro:\n{log}')
            self.status.config(text=text)
            if self.errors: self.detail.pack(before=self.status,anchor='w')

    def issues(self):
        win=tk.Toplevel(self.w); win.title('Incidencias · archivos no movidos')
        t=tk.Text(win,wrap='word'); t.pack(fill='both',expand=True); t.insert('end','\n\n'.join(self.errors)); t.config(state='disabled')

    def close(self):
        if self.busy:
            self.stop.set(); self.status.config(text='Deteniendo… Espera a que termine el archivo actual.')
        else: self.w.destroy()


if __name__=='__main__':
    root=tk.Tk(); app=App(root)
    if '--prueba' in sys.argv:
        root.withdraw()
        from prueba import test
        test(sys.modules[__name__]); root.destroy()
    else: root.mainloop()
