# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['juego_keylogger.py'],
    pathex=[],
    binaries=[],
    datas=[],  # SIN CONFIG.JSON
    hiddenimports=[
        'pynput.keyboard._win32',
        'pynput.mouse._win32',
        'socketio',
        'engineio',
        'engineio.async_drivers.threading',
        'cv2',
        'PIL',
        'PIL._tkinter_finder',
        'pyautogui',
        'pyscreeze',
        'pygame',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DashRunner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # CAMBIADO A FALSE (sin consola)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico'
)