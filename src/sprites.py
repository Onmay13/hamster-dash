"""素材加载：从 assets/images 读取 PNG 并按游戏尺寸缩放。"""

import os

import pygame

IMAGE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "images"
)


def load_image(name, size=None):
    """找不到图片时返回 None，调用方回退到代码绘制的占位图。"""
    path = os.path.join(IMAGE_DIR, name)
    if not os.path.exists(path):
        return None
    image = pygame.image.load(path)
    if size:
        image = pygame.transform.smoothscale(image, size)
    return image
