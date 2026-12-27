/********************************** (C) COPYRIGHT *******************************
* File Name          : main.c
* Description        : CH32V307 + 0.96" OLED 阿米娅跳舞动画（月薪喵同款逻辑）
*
* 硬件接线:
*   OLED  GND ---- GND
*   OLED  VCC ---- 3.3V   (不要接 5V)
*   OLED  SCL ---- PB10
*   OLED  SDA ---- PB11
*   按键  一端 ---- PB12，另一端 ---- GND
*
* 运行逻辑:
*   上电      : OLED 显示第 1 帧静止画面
*   按下按键  : 10 帧阿米娅跳舞动画循环播放，一直播放下去
*   再次按键  : 从第 1 帧重新开始循环
*******************************************************************************/
#include "debug.h"
#include "oled.h"
#include "amiya_bmp.h"

/* 每帧间隔(ms)。数值越小跳得越快；想要更慢可以加到 130~180 */
#define FRAME_DELAY_MS      100

/* 按键 PB12：上拉输入，按下为低电平 */
static void Key_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure = {0};

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);

    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_12;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IPU;      /* 上拉输入 */
    GPIO_Init(GPIOB, &GPIO_InitStructure);
}

/* 按键扫描：带 20ms 消抖，检测到一次按下返回 1 */
static uint8_t Key_Scan(void)
{
    static uint8_t last = 1;
    uint8_t now = GPIO_ReadInputDataBit(GPIOB, GPIO_Pin_12);

    if((last == 1) && (now == 0))
    {
        Delay_Ms(20);
        if(GPIO_ReadInputDataBit(GPIOB, GPIO_Pin_12) == 0)
        {
            last = 0;
            return 1;
        }
    }

    if(now == 1)
    {
        last = 1;
    }

    return 0;
}

int main(void)
{
    uint8_t playing = 0;        /* 0 = 静止等待，1 = 循环播放跳舞动画 */
    uint8_t frame = 0;          /* 当前帧号 0~9 */
    uint16_t timer = 0;         /* 帧计时 */

    SystemCoreClockUpdate();
    Delay_Init();
    OLED_Init();
    Key_Init();

    /* 上电先显示第 1 帧 */
    OLED_ShowBmp(0, 0, amiya_frames[0], AMIYA_BMP_WIDTH, AMIYA_BMP_PAGES);

    while(1)
    {
        /* 按下按键：开始（或重新开始）循环播放 */
        if(Key_Scan())
        {
            playing = 1;
            frame = 0;
            timer = 0;
            OLED_ShowBmp(0, 0, amiya_frames[0], AMIYA_BMP_WIDTH, AMIYA_BMP_PAGES);
        }

        if(playing)
        {
            if(timer >= FRAME_DELAY_MS)
            {
                timer = 0;
                frame++;
                if(frame >= AMIYA_FRAME_COUNT)
                {
                    frame = 0;      /* 播完 10 帧回到第 1 帧，无限循环 */
                }
                OLED_ShowBmp(0, 0, amiya_frames[frame], AMIYA_BMP_WIDTH, AMIYA_BMP_PAGES);
            }

            Delay_Ms(10);
            timer += 10;
        }
    }
}