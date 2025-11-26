"""
打包脚本
使用 cx_Freeze 将程序打包成exe
"""
import subprocess
import sys
import os


def build_exe():
    """打包exe"""
    print("开始打包...")
    
    # 检查是否安装了 cx_Freeze
    try:
        import cx_Freeze
        #print(f"使用 cx_Freeze 版本: {cx_Freeze.version}")
    except ImportError:
        print("错误: 未找到 cx_Freeze，请先安装: pip install cx_Freeze")
        sys.exit(1)
    
    # 使用 setup.py 打包
    if os.path.exists('setup.py'):
        print("使用 setup.py 文件打包...")
        cmd = [sys.executable, 'setup.py', 'build']
    else:
        print("错误: 未找到 setup.py 文件")
        sys.exit(1)
    
    try:
        subprocess.run(cmd, check=True)
        print("打包完成！exe文件位于 build 目录中")
        print("提示: cx_Freeze 会生成一个包含所有文件的目录，而不是单个exe文件")
    except subprocess.CalledProcessError as e:
        print(f"打包失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    build_exe()

