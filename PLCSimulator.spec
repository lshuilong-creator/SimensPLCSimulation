# -*- mode: python ; coding: utf-8 -*-
import os
import sys

datas = []
binaries = []
hiddenimports = ['tkinter', 'tkinter.ttk', 'tkinter.messagebox', '_tkinter']

# 使用 collect_all 收集 tkinter 的所有依赖（包括 DLL 和 tcl/tk 目录）
try:
    from PyInstaller.utils.hooks import collect_all
    print("使用 collect_all 收集 tkinter 依赖...")
    tmp_ret = collect_all('tkinter')
    datas += tmp_ret[0]  # 包括 tcl 和 tk 目录
    binaries += tmp_ret[1]  # 包括 DLL 文件
    hiddenimports += tmp_ret[2]  # 隐藏导入
    print(f"收集到 {len(tmp_ret[0])} 个数据文件，{len(tmp_ret[1])} 个二进制文件")
except Exception as e:
    print(f"警告: collect_all 失败: {e}")
    # 如果 collect_all 失败，手动查找
    python_dir = sys.base_prefix
    dll_dir = os.path.join(python_dir, 'DLLs')
    
    print(f"手动查找DLL文件，Python目录: {python_dir}")
    print(f"DLL目录: {dll_dir}")
    
    if os.path.exists(dll_dir):
        for file in os.listdir(dll_dir):
            file_path = os.path.join(dll_dir, file)
            if file.startswith('tcl') and file.endswith('.dll'):
                binaries.append((file_path, '.'))
                print(f"找到 Tcl DLL: {file_path}")
            elif file.startswith('tk') and file.endswith('.dll'):
                binaries.append((file_path, '.'))
                print(f"找到 Tk DLL: {file_path}")
            elif file == '_tkinter.pyd' or file == '_tkinter.dll':
                binaries.append((file_path, '.'))
                print(f"找到 _tkinter: {file_path}")
    
    # 查找 tcl 和 tk 目录
    try:
        import tkinter
        tkinter_path = os.path.dirname(tkinter.__file__)
        tcl_path = os.path.join(tkinter_path, 'tcl')
        tk_path = os.path.join(tkinter_path, 'tk')
        
        if os.path.exists(tcl_path):
            datas.append((tcl_path, 'tcl'))
            print(f"找到 tcl 目录: {tcl_path}")
        if os.path.exists(tk_path):
            datas.append((tk_path, 'tk'))
            print(f"找到 tk 目录: {tk_path}")
    except Exception as e:
        print(f"查找 tcl/tk 目录失败: {e}")

# 添加配置文件
if os.path.exists('plc_config.json'):
    datas.append(('plc_config.json', '.'))


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['hook-tkinter.py'],  # 使用 runtime hook 来设置 tkinter 环境
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# 使用onefile模式
# 关键：通过binaries添加Tcl/Tk DLL，确保它们被正确打包

# 检查图标文件是否存在
icon_file = 'icon.ico' if os.path.exists('icon.ico') else None

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='PLCSimulator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # 禁用UPX压缩，避免DLL加载问题
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)
