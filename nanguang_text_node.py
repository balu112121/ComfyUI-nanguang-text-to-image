import os
import torch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import time
import folder_paths

class NanguangTextToImage:
    """
    南光AI文本转图像节点：将文本渲染为图像并保存
    """
    def __init__(self):
        self.output_dir = folder_paths.get_output_directory()
        self.type = "output"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "文本内容": ("STRING", {"multiline": True, "default": "南光AI\n文本转图像", "tooltip": "需要渲染的文本，支持多行"}),
                "图像宽度": ("INT", {"default": 512, "min": 64, "max": 2048, "step": 1, "tooltip": "输出图像的宽度（像素）"}),
                "图像高度": ("INT", {"default": 512, "min": 64, "max": 2048, "step": 1, "tooltip": "输出图像的高度（像素）"}),
                "字体大小": ("INT", {"default": 32, "min": 8, "max": 200, "step": 1, "tooltip": "文字大小（像素）"}),
                "文字颜色": ("STRING", {"default": "#FFFFFF", "tooltip": "十六进制颜色，例如 #FFFFFF"}),
                "背景颜色": ("STRING", {"default": "#000000", "tooltip": "十六进制颜色，例如 #000000"}),
                "边距": ("INT", {"default": 40, "min": 0, "max": 200, "step": 1, "tooltip": "文字与图像边缘的最小距离"}),
                "行间距": ("INT", {"default": 4, "min": 0, "max": 50, "step": 1, "tooltip": "行与行之间的额外间距（像素）"}),
                "文件名前缀": ("STRING", {"default": "南光AI文本", "tooltip": "保存文件名的前缀"}),
                "保存到磁盘": ("BOOLEAN", {"default": True, "tooltip": "是否将生成的图像保存到ComfyUI的output目录"}),
            },
            "optional": {
                "自定义字体路径": ("STRING", {"default": "", "tooltip": "可选：指定系统上的字体文件路径（支持ttf/ttc/otf），留空则自动尝试中文字体"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("图像", "保存路径")
    FUNCTION = "text_to_image"
    CATEGORY = "南光AI/图像生成"

    def hex_to_rgb(self, hex_color):
        """将十六进制颜色字符串转换为RGB元组"""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join([c*2 for c in hex_color])
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def get_font(self, font_path, font_size):
        """尝试加载字体，优先支持中文"""
        # 尝试指定字体
        if font_path and os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, font_size)
            except:
                print(f"[南光AI] 自定义字体加载失败: {font_path}，使用备用字体")
        
        # 常用中文字体路径（根据不同操作系统）
        common_fonts = [
            # Windows
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/simkai.ttf",
            # Linux
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/truetype/arphic/uming.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            # macOS
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
        ]
        for font_file in common_fonts:
            if os.path.exists(font_file):
                try:
                    return ImageFont.truetype(font_file, font_size)
                except:
                    continue
        
        # 默认字体（可能不支持中文）
        print("[南光AI] 未找到中文字体，将使用默认字体（中文可能显示为方框）")
        return ImageFont.load_default()

    def split_text_lines(self, text, font, max_width):
        """将文本按最大宽度自动换行"""
        lines = []
        for paragraph in text.split('\n'):
            if not paragraph.strip():
                lines.append('')   # 保留空行
                continue
            # 按字符分割（支持中文、英文混合）
            chars = list(paragraph)
            current_line = []
            for ch in chars:
                test_line = ''.join(current_line + [ch])
                bbox = font.getbbox(test_line)
                text_width = bbox[2] - bbox[0]
                if text_width <= max_width:
                    current_line.append(ch)
                else:
                    if current_line:
                        lines.append(''.join(current_line))
                    current_line = [ch]
            if current_line:
                lines.append(''.join(current_line))
        return lines

    def text_to_image(self, 文本内容, 图像宽度, 图像高度, 字体大小, 文字颜色, 背景颜色,
                      边距, 行间距, 文件名前缀, 保存到磁盘, 自定义字体路径=""):
        """
        核心函数：将文本渲染为图像
        """
        # 解析颜色
        try:
            text_rgb = self.hex_to_rgb(文字颜色)
            bg_rgb = self.hex_to_rgb(背景颜色)
        except Exception as e:
            print(f"[南光AI] 颜色解析失败: {e}，使用默认黑白")
            text_rgb = (255, 255, 255)
            bg_rgb = (0, 0, 0)

        # 创建画布
        img = Image.new('RGB', (图像宽度, 图像高度), color=bg_rgb)
        draw = ImageDraw.Draw(img)

        # 加载字体
        font = self.get_font(自定义字体路径, 字体大小)

        # 计算最大文本宽度
        max_text_width = 图像宽度 - 2 * 边距
        if max_text_width <= 10:
            max_text_width = 图像宽度 - 20

        # 自动换行
        lines = self.split_text_lines(文本内容, font, max_text_width)

        # 计算每行高度和总高度
        line_heights = []
        total_text_height = 0
        for line in lines:
            bbox = font.getbbox(line)
            line_h = bbox[3] - bbox[1]
            line_heights.append(line_h)
            total_text_height += line_h
        total_text_height += 行间距 * (len(lines) - 1)

        # 垂直起始位置（居中）
        y_start = (图像高度 - total_text_height) // 2
        if y_start < 边距:
            y_start = 边距

        # 绘制每一行
        current_y = y_start
        for i, line in enumerate(lines):
            if not line:
                # 空行仅增加行间距
                current_y += line_heights[i] + 行间距 if i < len(line_heights) else 0
                continue
            bbox = font.getbbox(line)
            line_width = bbox[2] - bbox[0]
            x = (图像宽度 - line_width) // 2   # 水平居中
            draw.text((x, current_y), line, font=font, fill=text_rgb)
            current_y += line_heights[i] + 行间距

        # 转换为ComfyUI图像张量 (1, H, W, 3), 值域[0,1]
        img_array = np.array(img).astype(np.float32) / 255.0
        img_tensor = torch.from_numpy(img_array).unsqueeze(0)

        # 保存到磁盘
        save_path = ""
        if 保存到磁盘:
            # 清理文件名前缀中的非法字符
            prefix = "".join(c for c in 文件名前缀 if c.isalnum() or c in ('_', '-', ' '))
            if not prefix:
                prefix = "南光AI文本"
            timestamp = int(time.time())
            filename = f"{prefix}_{timestamp}.png"
            full_path = os.path.join(self.output_dir, filename)
            img.save(full_path, format="PNG")
            save_path = full_path
            print(f"[南光AI] 图像已保存: {save_path}")

        return (img_tensor, save_path)


# 节点注册字典
NODE_CLASS_MAPPINGS = {
    "NanguangTextToImage": NanguangTextToImage,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "NanguangTextToImage": "南光AI文本转图像",
}