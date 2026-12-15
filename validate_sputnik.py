import sys
from sputnik.package import validate_package, PackageError
if __name__ == '__main__':
    if len(sys.argv)!=2:
        print('Uso técnico: python validate_sputnik.py archivo.sputnik'); sys.exit(2)
    try:
        m,c=validate_package(sys.argv[1]); print('VÁLIDO ESTRUCTURALMENTE:',m['package_id'],m['revision'],m['editorial_status']); print('No implica revisión lingüística ni importación.'); sys.exit(0)
    except PackageError as e:
        print('RECHAZADO:',e); sys.exit(1)
