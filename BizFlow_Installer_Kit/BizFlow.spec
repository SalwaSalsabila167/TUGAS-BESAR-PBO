# PyInstaller build specification for BizFlow (Windows)
from PyInstaller.utils.hooks import collect_all, collect_submodules

webview_datas, webview_binaries, webview_hidden = collect_all('webview')
flask_datas, flask_binaries, flask_hidden = collect_all('flask')
werkzeug_datas, werkzeug_binaries, werkzeug_hidden = collect_all('werkzeug')

hidden = (collect_submodules('webview') + webview_hidden + flask_hidden + werkzeug_hidden + [
    'webview.platforms.edgechromium',
    'webview.platforms.winforms',
    'clr_loader',
])

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=webview_binaries + flask_binaries + werkzeug_binaries,
    datas=[('frontend', 'frontend'), ('data', 'data')] + webview_datas + flask_datas + werkzeug_datas,
    hiddenimports=hidden,
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['tkinter'],
    noarchive=False, optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='BizFlow',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=True,
          console=False, disable_windowed_traceback=False, argv_emulation=False,
          target_arch=None, codesign_identity=None, entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=True, upx_exclude=[],
               name='BizFlow')
