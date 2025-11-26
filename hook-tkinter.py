"""
Runtime hook for tkinter in PyInstaller onefile mode
This hook ensures that tkinter can find Tcl/Tk DLL files in the temporary directory
"""
import os
import sys

# 在 onefile 模式下，PyInstaller 会将文件解压到临时目录
# 我们需要确保 _tkinter 能找到 Tcl/Tk DLL
# 这个 hook 会在导入 tkinter 之前执行

def _setup_tkinter():
    """设置 tkinter 环境变量"""
    if getattr(sys, 'frozen', False):
        # 如果是打包后的程序
        if hasattr(sys, '_MEIPASS'):
            # onefile 模式的临时目录
            base_path = sys._MEIPASS
            
            # 查找 tcl 和 tk 目录
            tcl_dir = None
            tk_dir = None
            
            # 在临时目录中查找
            try:
                for item in os.listdir(base_path):
                    item_path = os.path.join(base_path, item)
                    if os.path.isdir(item_path):
                        if item == 'tcl' or (item.startswith('tcl') and os.path.isdir(item_path)):
                            tcl_dir = item_path
                        elif item == 'tk' or (item.startswith('tk') and os.path.isdir(item_path)):
                            tk_dir = item_path
            except Exception:
                pass
            
            # 如果找到了，设置环境变量
            if tcl_dir:
                os.environ['TCL_LIBRARY'] = tcl_dir
            if tk_dir:
                os.environ['TK_LIBRARY'] = tk_dir
            
            # 将临时目录添加到 DLL 搜索路径（这是关键！）
            # Windows 在加载 DLL 时会搜索 PATH 环境变量中的目录
            current_path = os.environ.get('PATH', '')
            if base_path not in current_path:
                os.environ['PATH'] = base_path + os.pathsep + current_path

# 立即执行设置（在导入 tkinter 之前）
_setup_tkinter()

