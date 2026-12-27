/********************************** (C) COPYRIGHT *******************************
* File Name          : oled.c
* Description        : 0.96 寸 128x64 OLED (SSD1306) 软件 I2C 驱动
*
* 软件模拟 I2C：不用硬件 I2C 外设，直接把 PB10 / PB11 当普通 IO 翻转
*   SCL -> PB10    SDA -> PB11    （开漏输出，靠 OLED 模块自带的板载上拉电阻拉高）
*
* 说明：开漏输出模式可以直接用 INDR 读回 SDA 电平，所以能正确读取从机应答；
*       如果手头的模块没焊上拉电阻，可以把两个脚改成 GPIO_Mode_Out_PP 并去掉应答判断。
*******************************************************************************/
#include "oled.h"
#include "debug.h"

#define OLED_ADDR       0x78        /* SSD1306 7 位地址 0x3C 左移一位；不亮可试 0x7A */

/* PB10 = SCL, PB11 = SDA（BSHR 写 1 置高/释放，BCR 写 1 拉低） */
#define SCL_H()         (GPIOB->BSHR = GPIO_Pin_10)
#define SCL_L()         (GPIOB->BCR  = GPIO_Pin_10)
#define SDA_H()         (GPIOB->BSHR = GPIO_Pin_11)
#define SDA_L()         (GPIOB->BCR  = GPIO_Pin_11)
#define SDA_READ()      (GPIOB->INDR & GPIO_Pin_11)

/* I2C 半周期延时：2us -> 约 200kHz，SSD1306 规定上限 400kHz，留有余量 */
static void I2C_Delay(void)
{
    Delay_Us(2);
}

static void I2C_Start(void)
{
    SDA_H();
    SCL_H();
    I2C_Delay();
    SDA_L();
    I2C_Delay();
    SCL_L();
    I2C_Delay();
}

static void I2C_Stop(void)
{
    SDA_L();
    I2C_Delay();
    SCL_H();
    I2C_Delay();
    SDA_H();
    I2C_Delay();
}

/* 发送一个字节并读应答，返回 0 = 收到 ACK，1 = 无应答 */
static uint8_t I2C_SendByte(uint8_t dat)
{
    uint8_t i;
    uint8_t ack;

    for(i = 0; i < 8; i++)
    {
        SCL_L();
        if(dat & 0x80)
            SDA_H();
        else
            SDA_L();
        I2C_Delay();
        SCL_H();
        I2C_Delay();
        dat <<= 1;
    }

    /* 第 9 个时钟：释放 SDA，读从机应答 */
    SCL_L();
    SDA_H();
    I2C_Delay();
    SCL_H();
    I2C_Delay();
    ack = (SDA_READ() == 0) ? 0 : 1;
    SCL_L();
    I2C_Delay();

    return ack;
}

void OLED_WriteCmd(uint8_t cmd)
{
    I2C_Start();
    I2C_SendByte(OLED_ADDR);
    I2C_SendByte(0x00);             /* 控制字节：后面是命令 */
    I2C_SendByte(cmd);
    I2C_Stop();
}

/* 设置显示位置：列 x、页 page */
static void OLED_SetPos(uint8_t x, uint8_t page)
{
    I2C_Start();
    I2C_SendByte(OLED_ADDR);
    I2C_SendByte(0x00);
    I2C_SendByte(0xB0 | (page & 0x07));          /* 页地址 */
    I2C_SendByte(0x00 | (x & 0x0F));             /* 列地址低 4 位 */
    I2C_SendByte(0x10 | ((x >> 4) & 0x0F));      /* 列地址高 4 位 */
    I2C_Stop();
}

void OLED_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure = {0};

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);

    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_10 | GPIO_Pin_11;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_OD;   /* 开漏输出 */
    GPIO_Init(GPIOB, &GPIO_InitStructure);

    SCL_H();
    SDA_H();
    Delay_Ms(120);                  /* 等 OLED 上电稳定 */

    OLED_WriteCmd(0xAE);            /* 关显示 */
    OLED_WriteCmd(0xD5);            /* 时钟分频 */
    OLED_WriteCmd(0x80);
    OLED_WriteCmd(0xA8);            /* 复用率 1/64 */
    OLED_WriteCmd(0x3F);
    OLED_WriteCmd(0xD3);            /* 显示偏移 0 */
    OLED_WriteCmd(0x00);
    OLED_WriteCmd(0x40);
    OLED_WriteCmd(0xA1);            /* 左右方向：正常 */
    OLED_WriteCmd(0xC8);            /* 上下方向：正常 */
    OLED_WriteCmd(0xDA);            /* 行管脚硬件配置 */
    OLED_WriteCmd(0x12);
    OLED_WriteCmd(0x81);            /* 对比度 */
    OLED_WriteCmd(0xCF);
    OLED_WriteCmd(0xD9);            /* 预充电周期 */
    OLED_WriteCmd(0xF1);
    OLED_WriteCmd(0xDB);            /* VCOMH 电压 */
    OLED_WriteCmd(0x30);
    OLED_WriteCmd(0xA4);            /* 按 GDDRAM 内容显示 */
    OLED_WriteCmd(0xA6);            /* 正常显示（非反色） */
    OLED_WriteCmd(0x20);            /* 页寻址模式 */
    OLED_WriteCmd(0x02);
    OLED_WriteCmd(0x8D);            /* 开启内部电荷泵 */
    OLED_WriteCmd(0x14);
    OLED_WriteCmd(0xAF);            /* 开显示 */

    OLED_Clear();
}

void OLED_Clear(void)
{
    OLED_ShowBmp(0, 0, 0, OLED_WIDTH, OLED_PAGES);
}

void OLED_ShowBmp(uint8_t x, uint8_t page, const uint8_t *bmp, uint8_t width, uint8_t pages)
{
    uint8_t p;
    uint16_t i;

    for(p = 0; p < pages; p++)
    {
        OLED_SetPos(x, page + p);

        I2C_Start();
        I2C_SendByte(OLED_ADDR);
        I2C_SendByte(0x40);         /* 控制字节：后面是显示数据 */

        for(i = 0; i < width; i++)
        {
            if(bmp)
                I2C_SendByte(bmp[(uint16_t)p * width + i]);
            else
                I2C_SendByte(0x00);
        }

        I2C_Stop();
    }
}