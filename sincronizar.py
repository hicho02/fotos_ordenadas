"""Publicación manual o durante una sesión explícita de edición."""
import subprocess as sp
import time, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
FILES=['fotos.py','vista.py','prueba.py','requirements.txt','FotosEnOrden.spec','LEEME.txt','README.md','Publicar.cmd','sincronizar.py']
REMOTE='https://github.com/hicho02/fotos_ordenadas.git'

def git(*args):
    return sp.check_output(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential',*args],cwd=ROOT,text=True,encoding='utf-8').strip()

def snapshot():
    return tuple((ROOT/f).stat().st_mtime_ns for f in FILES)

def publish():
    if git('branch','--show-current')!='main' or git('remote','get-url','--push','origin')!=REMOTE:
        raise RuntimeError('Verifica la rama main y el destino origin.')
    if git('diff','--cached','--name-only'):
        raise RuntimeError('Hay archivos preparados en Git. Revisa el indice antes de publicar.')
    changed=git('diff','--name-only','HEAD','--',*FILES).splitlines()
    if changed:
        for f in FILES:
            p=ROOT/f
            if p.is_symlink() or not p.is_file(): raise RuntimeError('Revisa '+f)
            if f.endswith('.py'): compile(p.read_bytes(),f,'exec')
        print('Publicando:',', '.join(changed),flush=True)
        print(git('commit','-m','Actualizar '+', '.join(changed),'--only','--',*changed))
    if git('rev-list','--count','origin/main..HEAD')!='0':
        print(git('push','origin','HEAD:main'))
        print('Cambios enviados. Revisa GitHub Actions para ver el resultado de las pruebas y la release.',flush=True)
    else: print('Sin cambios pendientes.',flush=True)

if __name__=='__main__':
    try:
        state=snapshot()
        publish()
        if '--auto' in sys.argv:
            print('Activo. Publicacion tras 60 segundos sin cambios. Ctrl+C para detener.',flush=True)
            since=None
            while True:
                time.sleep(3)
                current=snapshot()
                if current!=state:
                    state=current; since=time.monotonic()
                elif since is not None and time.monotonic()-since>=60:
                    publish(); since=None
    except KeyboardInterrupt: print('Sincronizacion detenida.')
    except Exception as e: sys.exit(f'Publicacion detenida: {e}')
