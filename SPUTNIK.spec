# -*- mode: python ; coding: utf-8 -*-
a = Analysis(['main.py'], pathex=[], binaries=[], datas=[('sputnik/assets','sputnik/assets'),('sputnik/schemas','sputnik/schemas')], hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='SPUTNIK', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon='sputnik/assets/sputnik.ico')
