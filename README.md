# CH32V307 阿米娅 OLED 跳舞动画

沁恒 CH32V307-R1-1v0 + 0.96 寸四针 OLED（SSD1306，128×64）+ 1 个独立按键，复刻“月薪喵出逃计划，STM32+OLED 显示”的交互效果：

**上电显示第 1 帧静止画面 → 按一下按键 → 10 帧阿米娅跳舞线稿无限循环 → 再按一下从第 1 帧重播**

![动画预览](preview/amiya_preview.gif)

## 接线

| 器件 | 引脚 | CH32V307 |
| --- | --- | --- |
| OLED | GND | GND |
| OLED | VCC | 3.3V（不要接 5V） |
| OLED | SCL | PB10 |
| OLED | SDA | PB11 |
| 按键 | 一侧引脚 | PB12 |
| 按键 | 另一侧引脚 | GND |

PB10/PB11 用软件模拟 I2C，开漏输出，地址 `0x78`（不亮可试 `0x7A`），约 200 kHz；PB12 为上拉输入，按下为低电平，程序做 20 ms 消抖。

## 文件说明

| 路径 | 说明 |
| --- | --- |
| `src/main.c` | 主程序：上电显示第 1 帧、PB12 按键扫描、10 帧循环播放；`FRAME_DELAY_MS` 默认 100，可改 60～180 |
| `src/oled.c` / `src/oled.h` | SSD1306 软件模拟 I2C 驱动：初始化序列、写命令、设置位置、`OLED_ShowBmp` |
| `src/amiya_bmp.c` / `src/amiya_bmp.h` | 10 帧字模 `amiya_f0`～`amiya_f9`（每帧 1024 字节）与帧表 `amiya_frames[10]` |
| `firmware/CH32V307_Amiya.hex` | 编译好的烧录固件（text 12756 B、data 24 B、bss 2052 B、hex 0x39F0） |
| `preview/amiya_preview.gif` | 动画预览（128×64 放大 3 倍，140 ms/帧，循环） |
| `preview/amiya_all_frames.png` | 10 帧总览 |
| `tools/make_amiya_bmp.py` | 把 `amiya_src/f1~f10.png` 重新生成字模的脚本（依赖同目录 `preview_styles.py`，需要 numpy、Pillow） |

## 在 MounRiver Studio 3 中使用

1. 新建 CH32V307VCT 模板工程（NoneOS，工程名 `CH32V307_Amiya`）；
2. 把 `src/` 下的 5 个文件放入工程 `User/` 目录，替换模板的 `main.c`，模板自带的 `ch32v30x_conf.h`、`ch32v30x_it.c`、`system_ch32v30x.c`、`Debug/debug.c` 保持不变；
3. 编译（约 1.3 秒），接 WCH-Link 后按 F8 下载；也可以直接用 `firmware/CH32V307_Amiya.hex` 通过 WCHISPTool 烧录。

## 字模格式

- 128×64，页寻址（8 页 × 128 列），每个字节表示同一列、同一页内的 8 个像素；
- **bit0 在该页最上面一行**，bit7 在最下面一行；**1 = 点亮，0 = 熄灭**；
- 一帧 1024 字节，10 帧共 10 240 字节；
- 由 10 张截图先做薄荷色背景分离（四边泛洪 + 3×3 腐蚀），把角色缩到 64 像素高（宽约 65）居中，再把灰度 < 60 的深色线条提成白色线稿。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 完全黑屏 | 确认 VCC 接 3.3 V、SCL=PB10、SDA=PB11；把 `oled.c` 的 `OLED_ADDR` 从 `0x78` 改成 `0x7A` 再试 |
| 花屏 / 偶尔不亮 | 杜邦线接触不良；或模块没有板载上拉电阻（改 `GPIO_Mode_Out_PP` 并去掉应答判断，或外接 4.7 kΩ 上拉） |
| 按键没反应 | 检查 PB12 与 GND 是否接好，按下时 PB12 对地应为 0 V |
| 图案方向反了 | 修改 `OLED_Init` 中的 `0xA1`（左右）/ `0xC8`（上下） |
| 动画太快或太慢 | 调整 `FRAME_DELAY_MS`（每帧刷新本身约 45 ms） |

## 说明

- 状态：在 MounRiver Studio 3 中编译通过，10 帧字模与 ELF 的 .text 段逐字节核对一致；制作时没有连接实物板子，尚未做烧录点亮验证。
- 字模由用户提供的 10 张阿米娅跳舞截图转换而来，仅在本地学习交流使用。