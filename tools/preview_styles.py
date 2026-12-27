# -*- coding: utf-8 -*-
"""生成不同取模风格的 128x64 预览图，供挑选 OLED 显示风格"""
import numpy as np
from PIL import Image
from collections import deque
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'amiya_src')
OUT = os.path.join(ROOT, '_preview')
os.makedirs(OUT, exist_ok=True)

W, H = 128, 64


def bg_mask(rgb_small):
    """从四边泛洪填充薄荷色背景"""
    r = rgb_small[..., 0].astype(int)
    g = rgb_small[..., 1].astype(int)
    b = rgb_small[..., 2].astype(int)
    cand = (g >= 235) & (b >= 210) & (r >= 110) & ((g - r) >= 25)
    h, w = cand.shape
    vis = np.zeros_like(cand, bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if cand[y, x] and not vis[y, x]:
                vis[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not vis[y, x]:
                vis[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny, nx] and not vis[ny, nx]:
                vis[ny, nx] = True
                dq.append((ny, nx))
    return vis


def load_char(i):
    """返回 64 高、等比缩放的字符灰度图（0=黑..255=白）与前景掩码"""
    im = Image.open(os.path.join(SRC, f'f{i}.png')).convert('RGB')
    w, h = im.size
    # 先缩到 200x200 做分割
    sm = im.resize((200, 200), Image.LANCZOS)
    smn = np.array(sm)
    bg = bg_mask(smn)
    # 轻微腐蚀去掉背景边缘残色
    from PIL import ImageFilter
    fg_mask = Image.fromarray(((~bg) * 255).astype(np.uint8))
    fg_mask = fg_mask.filter(ImageFilter.MinFilter(3))
    fg = np.array(fg_mask) > 128

    # 原图等比缩放到高 64
    nw = round(w * H / h)
    im64 = im.resize((nw, H), Image.LANCZOS)
    fg64 = np.array(Image.fromarray((fg * 255).astype(np.uint8)).resize((nw, H), Image.LANCZOS)) > 128
    rgb64 = np.array(im64)
    gray64 = np.array(im64.convert('L'))
    return rgb64, gray64, fg64


def fit(gray_or_rgb, fg, canvas, fg_is_mask=True):
    """把 64 高的字符贴到 128x64 画布中央"""
    h, w = gray_or_rgb.shape[:2]
    x0 = (W - w) // 2
    canvas[:, x0:x0 + w] = gray_or_rgb
    return canvas, x0


def dither_fs(gray):
    """Floyd-Steinberg 抖动 -> bool 数组 (True=亮点)"""
    a = gray.astype(float).copy()
    h, w = a.shape
    out = np.zeros((h, w), bool)
    for y in range(h):
        for x in range(w):
            v = a[y, x]
            b = 255.0 if v >= 128 else 0.0
            out[y, x] = b > 0
            err = v - b
            if x + 1 < w:
                a[y, x + 1] += err * 7 / 16
            if y + 1 < h:
                if x > 0:
                    a[y + 1, x - 1] += err * 3 / 16
                a[y + 1, x] += err * 5 / 16
                if x + 1 < w:
                    a[y + 1, x + 1] += err * 1 / 16
    return out


def style_white_dither(i):
    rgb, gray, fg = load_char(i)
    canvas = np.full((H, W), 255.0)
    fit(gray, fg, canvas)
    return dither_fs(canvas)


def style_white_thresh(i, thr=150):
    rgb, gray, fg = load_char(i)
    canvas = np.full((H, W), 255.0)
    fit(gray, fg, canvas)
    return canvas >= thr


def style_black_dither(i, gamma=0.55):
    rgb, gray, fg = load_char(i)
    g = gray.astype(float)
    g2 = 255.0 * (g / 255.0) ** gamma  # 提亮暗部
    g2[~fg] = 0
    canvas = np.zeros((H, W))
    fit(g2, fg, canvas)
    return dither_fs(canvas)


def style_black_thresh(i, thr=170):
    rgb, gray, fg = load_char(i)
    g = gray.astype(float)
    g2 = 255.0 * (g / 255.0) ** 0.55
    g2[~fg] = 0
    canvas = np.zeros((H, W))
    fit(g2, fg, canvas)
    return canvas >= thr


def save_grid(name, style_fn, frames):
    scale = 3
    pad = 8
    cw, ch = W * scale, H * scale
    sheet = Image.new('RGB', (cw * len(frames) + pad * (len(frames) + 1), ch + 2 * pad), (40, 40, 40))
    for k, i in enumerate(frames):
        b = style_fn(i)
        img = np.where(b, 255, 0).astype(np.uint8)
        # 模拟 OLED 蓝白发光：亮像素 255，暗像素 0
        im = Image.fromarray(img).resize((cw, ch), Image.NEAREST).convert('RGB')
        sheet.paste(im, (pad + k * (cw + pad), pad))
        print(name, i, 'lit ratio %.2f' % b.mean())
    path = os.path.join(OUT, name + '.png')
    sheet.save(path)
    print('saved', path)


if __name__ == '__main__':
    frames = [1, 5, 8, 10]
    save_grid('A_white_dither', style_white_dither, frames)
    save_grid('B_white_thresh', style_white_thresh, frames)
    save_grid('C_black_dither', style_black_dither, frames)
    save_grid('D_black_thresh', style_black_thresh, frames)