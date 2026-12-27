#ifndef __AMIYA_BMP_H
#define __AMIYA_BMP_H

#include "ch32v30x.h"

#define AMIYA_FRAME_COUNT   10
#define AMIYA_BMP_WIDTH     128
#define AMIYA_BMP_PAGES     8

extern const uint8_t amiya_f0[1024];
extern const uint8_t amiya_f1[1024];
extern const uint8_t amiya_f2[1024];
extern const uint8_t amiya_f3[1024];
extern const uint8_t amiya_f4[1024];
extern const uint8_t amiya_f5[1024];
extern const uint8_t amiya_f6[1024];
extern const uint8_t amiya_f7[1024];
extern const uint8_t amiya_f8[1024];
extern const uint8_t amiya_f9[1024];

extern const uint8_t * const amiya_frames[AMIYA_FRAME_COUNT];

#endif /* __AMIYA_BMP_H */
