import sys
from sputnik.exchange import validate_any
from sputnik.package import PackageError
if __name__ == '__main__':
    if len(sys.argv)!=2:
        print('Uso técnico: python validate_sputnik.py archivo.sputnik'); sys.exit(2)
    try:
        m,c=validate_any(sys.argv[1]); print('VÁLIDO ESTRUCTURALMENTE:',m['package_id'],m['revision'],m['schema_version']); print('No implica revisión lingüística, resolución de dependencias ni importación.'); sys.exit(0)
    except (PackageError,OSError) as e:
        print('RECHAZADO:',e); sys.exit(1)
