"""Reproducible storage/format smoke check in a disposable profile; never uses user's data."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sputnik.storage import Store
from sputnik.academic import Academy
from sputnik.exchange import PackageError,validate_any
EX=Path(__file__).resolve().parents[1]/'examples/block02'
with tempfile.TemporaryDirectory() as d:
    s=Store(Path(d)/'profile.sqlite3');a=Academy(s)
    try:
        official=EX/'SPUTNIK_CURRICULO_A1_v1.1.sputnik';p=a.preview([official]);assert len(p[0]['added'])==155 and not a.entries();a.import_files([official],expected=p);assert a.stats()['planned']==32 and a.stats()['imported']==0;assert a.import_files([official])[0]['result']=='unchanged';print('Currículo oficial: importado 155 entidades; 32 planificadas, 0 disponibles, 0 completadas; reimportación idempotente.')
        files=[next(EX.glob(f'{n:02d}-*.sputnik')) for n in range(1,8)];a.import_files(files[::-1]);assert len(a.entries('demo'))==13 and a.stats()['planned']==32 and a.stats()['imported']==0;print('7 paquetes demo: lote importado y aislado; revisiones y recursos conservados.')
        for n in [8,10,11,12,13,14,15,16]:
            f=next(EX.glob(f'{n:02d}-*.sputnik'))
            try:a.import_files([f]);raise AssertionError(f'No se rechazó {f}')
            except PackageError as e:print(f'{f.name}: rechazado correctamente ({e})')
        assert a.import_files([next(EX.glob('09-*.sputnik'))])[0]['result']=='unchanged';print('Duplicado exacto: sin cambios.')
        assert a.stats()['completed']==0
    finally:s.close()
