/********************************** (C) COPYRIGHT *******************************
* File Name          : oled.h
* Description        : 0.96 寸 128x64 OLED (SSD1306) 软件 I2C 驱动头文件
*
* 硬件接线（CH32V307）:
*   OLED GND ---- GND
*   OLED VCC ---- 3.3V
*   OLED SCL ---- PB10
*   OLED SDA ---- PB11
*******************************************************************************/
#ifndef __OLED_H
#define __OLED_H

#ifdef __cplusplus
extern "C" {
#endif

#include "ch32v30x.h"

#define OLED_WIDTH      128
#define OLED_PAGES      8      /* 64 行 / 8 = 8 页 */

void OLED_Init(void);
void OLED_Clear(void);
void OLED_WriteCmd(uint8_t cmd);

/*
 * 显示一幅 128x64 的页寻址位图
 *   x     : 起始列（0~127）
 *   page  : 起始页（0~7）
 *   bmp   : 位图数据，页优先、列次之；bit0 为该页最上面一行，1 = 点亮
 *           传 0 表示写入全 0（清屏用）
 *   width : 每页的列数（整屏为 128）
 *   pages : 页数（整屏为 8）
 */
void OLED_ShowBmp(uint8_t x, uint8_t page, const uint8_t *bmp, uint8_t width, uint8_t pages);

#ifdef __cplusplus
}
#endif

#endif /* __OLED_H */