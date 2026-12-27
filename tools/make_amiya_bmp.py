# -*- coding: utf-8 -*-
"""
把 10 张阿米娅截图转成 0.96 寸 OLED(128x64, SSD1306) 的字模数组。

取模约定（与 oled.c 里 OLED_ShowBmp 的写法一致）：
  - 128x64，页寻址（page 0~7，每页 8 行）
  - 按列存放：每个字节代表同一列、同一页内的 8 个像素
  - 低位在上：bit0 = 该页最上面一行，bit7 = 最下面一行
  - 1 = 点亮，0 = 熄灭

风格：原图深色线条提成白色线稿（黑底白线，类似“月薪喵”OLED 动画的观感）
"""
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from preview_styles import load_char, W, H  # noqa: E402

OUT_DIR = os.path.join(ROOT, 'amiya_out')
PREVIEW_DIR = os.path.join(OUT_DIR, 'preview')
os.makedirs(PREVIEW_DIR, exist_ok=True)

LINE_THR = 60      # 线条灰度阈值：原图 L < 60 的深色像素算线条
N_FRAMES = 10


def build_bitmap(idx, thr=LINE_THR):
    rgb, gray, fg = load_char(idx)
    lines = (gray < thr) & fg
    h, w = lines.shape
    canvas = np.zeros((H, W), bool)
    x0 = (W - w) // 2
    canvas[:, x0:x0 + w] = lines
    return canvas


def pack(canvas):
    """bool[H,W] -> 1024 字节，页优先、列次之、bit0 在上"""
    H_, W_ = canvas.shape
    assert (H_, W_) == (H, W)
    out = bytearray()
    for page in range(H // 8):
        for x in range(W):
            b = 0
            for k in range(8):
                if canvas[page * 8 + k, x]:
                    b |= (1 << k)
            out.append(b)
    return bytes(out)


def unpack(data):
    """pack 的逆过程，用来校验显示结果"""
    canvas = np.zeros((H, W), bool)
    i = 0
    for page in range(H // 8):
        for x in range(W):
            v = data[i]
            i += 1
            for k in range(8):
                if v & (1 << k):
                    canvas[page * 8 + k, x] = True
    return canvas


def to_c_array(name, data):
    lines = ['const uint8_t %s[%d] = {' % (name, len(data))]
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        lines.append('    ' + ', '.join('0x%02X' % b for b in chunk) + ',')
    lines.append('};')
    return '\n'.join(lines)


def main():
    packed = []
    for i in range(1, N_FRAMES + 1):
        canvas = build_bitmap(i)
        data = pack(canvas)
        packed.append(data)
        # 预览图
        img = Image.fromarray(np.where(canvas, 255, 0).astype(np.uint8))
        img.save(os.path.join(PREVIEW_DIR, 'amiya_f%d.png' % i))
        print('frame %d: lit ratio %.3f, bytes %d' % (i, canvas.mean(), len(data)))

    # 写 C 文件
    h_lines = [
        '#ifndef __AMIYA_BMP_H',
        '#define __AMIYA_BMP_H',
        '',
        '#include "ch32v30x.h"',
        '',
        '#define AMIYA_FRAME_COUNT   %d' % N_FRAMES,
        '#define AMIYA_BMP_WIDTH     128',
        '#define AMIYA_BMP_PAGES     8',
        '',
    ]
    for i in range(N_FRAMES):
        h_lines.append('extern const uint8_t amiya_f%d[1024];' % i)
    h_lines += [
        '',
        'extern const uint8_t * const amiya_frames[AMIYA_FRAME_COUNT];',
        '',
        '#endif /* __AMIYA_BMP_H */',
        '',
    ]
    with open(os.path.join(OUT_DIR, 'amiya_bmp.h'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(h_lines))

    c_lines = [
        '/*',
        ' * amiya_bmp.c -- 阿米娅跳舞 10 帧字模数据',
        ' *',
        ' * 图片：用户提供的 10 张截图，提取深色线条 -> 128x64 线稿',
        ' * 取模格式：页寻址，页优先/列次之，bit0 = 该页最上面一行，1 = 点亮',
        ' * 由 tools/make_amiya_bmp.py 自动生成，请勿手工修改',
        ' */',
        '#include "amiya_bmp.h"',
        '',
    ]
    for i, data in enumerate(packed):
        c_lines.append(to_c_array('amiya_f%d' % i, data))
        c_lines.append('')
    c_lines.append('const uint8_t * const amiya_frames[AMIYA_FRAME_COUNT] = {')
    for i in range(N_FRAMES):
        c_lines.append('    amiya_f%d%s' % (i, ',' if i < N_FRAMES - 1 else ''))
    c_lines.append('};')
    c_lines.append('')
    with open(os.path.join(OUT_DIR, 'amiya_bmp.c'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(c_lines))
    print('written amiya_bmp.c / amiya_bmp.h')

    # 反向校验：读回 C 数组 -> 还原图片
    import re
    txt = open(os.path.join(OUT_DIR, 'amiya_bmp.c'), encoding='utf-8').read()
    ok = True
    for i in range(N_FRAMES):
        m = re.search(r'amiya_f%d\[1024\]\s*=\s*\{(.*?)\};' % i, txt, re.S)
        vals = bytes(int(x, 16) for x in re.findall(r'0x[0-9A-Fa-f]{2}', m.group(1)))
        assert len(vals) == 1024, len(vals)
        back = unpack(vals)
        ref = build_bitmap(i + 1)
        same = np.array_equal(back, ref)
        ok &= same
        print('verify frame %d: %s' % (i, 'OK' if same else 'MISMATCH'))
    print('ALL OK' if ok else 'SOME FAILED')

    # 生成校验用的总览图
    scale = 2
    pad = 4
    cw, ch = W * scale, H * scale
    sheet = Image.new('RGB', (cw * 5 + pad * 6, ch * 2 + pad * 3), (70, 70, 70))
    for i in range(N_FRAMES):
        im = Image.open(os.path.join(PREVIEW_DIR, 'amiya_f%d.png' % (i + 1))).resize((cw, ch), Image.NEAREST).convert('RGB')
        sheet.paste(im, (pad + (i % 5) * (cw + pad), pad + (i // 5) * (ch + pad)))
    sheet.save(os.path.join(OUT_DIR, 'amiya_all_frames.png'))
    print('saved contact sheet')


if __name__ == '__main__':
    main()