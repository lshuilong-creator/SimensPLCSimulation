"""
创建tkinter图标文件
从tkinter窗口提取图标并保存为.ico文件
"""
import tkinter as tk
from PIL import Image, ImageTk
import os

def create_tkinter_icon():
    """创建tkinter图标"""
    # 创建临时窗口来获取tkinter图标
    root = tk.Tk()
    root.withdraw()  # 隐藏窗口
    
    try:
        # 尝试获取tkinter的默认图标
        # tkinter在Windows上使用系统默认图标
        # 我们可以创建一个简单的tkinter风格的图标
        
        # 创建一个tkinter风格的图标
        # 使用tkinter的经典颜色：蓝色和白色
        from PIL import Image, ImageDraw
        
        def create_icon_image(size):
            """创建指定尺寸的图标图像"""
            img = Image.new('RGBA', (size, size), color=(255, 255, 255, 0))
            draw = ImageDraw.Draw(img)
            
            # 根据尺寸调整绘制参数
            scale = size / 32.0
            border = int(4 * scale)
            title_height = int(6 * scale)
            
            # 绘制窗口边框（tkinter经典蓝色）
            draw.rectangle([border, border, size-border, size-border], 
                          outline='#0066CC', width=max(1, int(2*scale)))
            
            # 绘制标题栏（tkinter蓝色）
            draw.rectangle([border, border, size-border, border+title_height], 
                          fill='#0066CC')
            
            # 绘制窗口内容区域（浅灰色背景）
            draw.rectangle([border+1, border+title_height+1, size-border-1, size-border-1], 
                          fill='#F0F0F0')
            
            # 绘制一些装饰线条（模拟窗口内容）
            line_y = border + title_height + int(4*scale)
            line_spacing = int(4*scale)
            line_start = border + int(4*scale)
            line_end = size - border - int(4*scale)
            
            for i in range(3):
                y = line_y + i * line_spacing
                if y < size - border - 2:
                    # 每条线稍微短一点，模拟文本效果
                    end = line_end - int(i * 2 * scale)
                    draw.line([line_start, y, end, y], fill='#0066CC', width=max(1, int(scale)))
            
            return img
        
        # 创建多个尺寸的图标
        icon_sizes = [(16, 16), (32, 32), (48, 48), (256, 256)]
        icon_images = []
        
        for size_tuple in icon_sizes:
            size = size_tuple[0]
            icon_img = create_icon_image(size)
            icon_images.append(icon_img)
        
        # 保存为ICO文件（包含所有尺寸）
        icon_path = 'icon.ico'
        # 使用第一个图像作为主图像，但包含所有尺寸
        icon_images[0].save(icon_path, format='ICO', sizes=[(img.width, img.height) for img in icon_images])
        print(f"图标已创建: {icon_path} (包含尺寸: {', '.join([f'{img.width}x{img.height}' for img in icon_images])})")
        
    except ImportError:
        print("错误: 需要安装Pillow库: pip install Pillow")
        print("尝试使用替代方法...")
        
        # 如果没有Pillow，尝试使用Windows API创建图标
        try:
            import win32gui
            import win32con
            import win32api
            
            # 获取系统默认图标
            hicon = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
            # 这里需要更复杂的处理来保存图标
            print("需要Pillow库来保存图标文件")
        except ImportError:
            print("无法创建图标文件，请安装Pillow: pip install Pillow")
    
    root.destroy()

if __name__ == "__main__":
    create_tkinter_icon()

