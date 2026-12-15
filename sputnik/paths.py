from pathlib import Path
import os, sys, shutil, tempfile, sqlite3, json
from contextlib import closing
BASE = Path(__file__).resolve().parent


def data_dir(base=None):
    """Copy legacy data once, never overwrite either existing profile.
    Caller must close all old/new instances before migration.
    """
    if base is None:
        base = (Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') if sys.platform == 'win32' else Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share')))
    base=Path(base); base.mkdir(parents=True,exist_ok=True)
    old, new = base/'MOST', base/'SPUTNIK'
    marker = new/'migration-from-most.json'
    if old.exists() and new.exists():
        try:
            recorded=json.loads(marker.read_text(encoding='utf-8'))
            recognized=recorded.get('policy')=='copy-once' and Path(recorded['source']).resolve()==old.resolve()
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            recognized=False
        if not (recognized and (new/'sputnik.sqlite3').is_file()):
            raise RuntimeError(f'Existen ambos perfiles. No se modificará ninguno. Cierra las aplicaciones y consulta docs/TRANSICION.md. {old} / {new}')
    elif old.exists():
        source=old/'most.sqlite3'
        if not source.is_file():
            raise RuntimeError(f'Perfil MOST sin base de datos reconocida: {old}. No se modificará.')
        if any(p.is_symlink() for p in old.rglob('*')) or old.is_symlink():
            raise RuntimeError('Perfil MOST con enlaces simbólicos; requiere copia manual revisada.')
        stage=Path(tempfile.mkdtemp(prefix='.sputnik-migration-',dir=base))
        try:
            # SQLite backup includes committed WAL data; other files copied intact.
            for p in old.iterdir():
                if p.name in ('most.sqlite3','most.sqlite3-wal','most.sqlite3-shm','most.sqlite3-journal'): continue
                if p.name in ('sputnik.sqlite3','migration-from-most.json'): raise RuntimeError('Nombre reservado en perfil antiguo.')
                if p.is_dir(): shutil.copytree(p,stage/p.name)
                else: shutil.copy2(p,stage/p.name)
            with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage/'sputnik.sqlite3')) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or dst.execute('PRAGMA foreign_key_check').fetchall(): raise RuntimeError('Base antigua no íntegra.')
                if dst.execute('PRAGMA user_version').fetchone()[0]!=1: raise RuntimeError('Esquema antiguo no reconocido.')
                if not {'nodes','node_revisions','settings','progress','sessions','responses','content_revisions'} <= {r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}: raise RuntimeError('Tablas antiguas incompletas.')
            (stage/'migration-from-most.json').write_text(json.dumps({'source':str(old),'policy':'copy-once'},ensure_ascii=False),encoding='utf-8')
            if new.exists(): raise RuntimeError('Perfil SPUTNIK apareció durante migración; operación cancelada.')
            stage.rename(new)
        finally:
            if stage.exists(): shutil.rmtree(stage)
    elif new.exists() and not (new/'sputnik.sqlite3').is_file() and any(new.iterdir()):
        # Allow fresh empty resource directories from a previously interrupted first run only.
        if any(p.name not in ('resources','backups') or not p.is_dir() or any(p.iterdir()) for p in new.iterdir()):
            raise RuntimeError('Perfil SPUTNIK sin base reconocida; no se inicializará sobre datos existentes.')
    new.mkdir(exist_ok=True)
    for name in ('resources','backups'): (new/name).mkdir(exist_ok=True)
    return new
