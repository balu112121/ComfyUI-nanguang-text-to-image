"""
南光AI文本转图像插件 - 将文本内容渲染为图像并保存
ComfyUI 自定义节点入口
"""

from .nanguang_text_node import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']