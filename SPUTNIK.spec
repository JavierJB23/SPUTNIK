# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from pathlib import Path
import docx.parts
# docx resolves headers and footers via parts/../templates. Materialize parts in onefile.
docx_data = collect_data_files('docx') + [(str(Path(docx.parts.__file__)), 'docx/parts')]
a = Analysis(['main.py'], pathex=[], binaries=[], datas=[('sputnik/assets','sputnik/assets'),('sputnik/schemas','sputnik/schemas')] + docx_data, hiddenimports=['docx','lxml.etree'], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='SPUTNIK', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon='sputnik/assets/sputnik.ico')
