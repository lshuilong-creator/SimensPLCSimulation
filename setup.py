"""
使用 cx_Freeze 打包脚本
cx_Freeze 在处理 tkinter 时通常比 PyInstaller 更可靠
"""
import sys
from cx_Freeze import setup, Executable
import os

# 包含的文件
include_files = []
if os.path.exists('plc_config.json'):
    include_files.append('plc_config.json')

# 包含的模块
includes = ['tkinter', 'tkinter.ttk', 'tkinter.messagebox', '_tkinter']

# 排除的模块（减少打包体积）
excludes = ['matplotlib', 'numpy', 'pandas', 'scipy', 'PIL', 'pytest', 'unittest', 'email']

# 构建选项
# cx_Freeze 会自动处理 tkinter 的 DLL 依赖，无需手动添加
build_exe_options = {
    "packages": ["tkinter", "snap7", "struct", "threading", "json", "re", "ctypes"],
    "includes": includes,
    "excludes": excludes,
    "include_files": include_files,
    "optimize": 2,
}

# 可执行文件配置
executables = [
    Executable(
        "main.py",
        base="Win32GUI" if sys.platform == "win32" else None,  # Windows 下隐藏控制台
        target_name="PLCSimulator.exe",
        icon='icon.ico' if os.path.exists('icon.ico') else None
    )
]

setup(
    name="PLCSimulator",
    version="1.0",
    description="西门子PLC仿真从站软件",
    options={"build_exe": build_exe_options},
    executables=executables
)

