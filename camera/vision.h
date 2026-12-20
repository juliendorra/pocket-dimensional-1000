#ifndef VISION_3222538_H
#define VISION_3222538_H
#include <stdint.h>
/* Inputs to the board port. Do not initialize undocumented peripherals here. */
enum { VISION_ADC_CHANNEL=3, VISION_LCD_WIDTH=240, VISION_LCD_HEIGHT=320 };
enum vision_key { NONE=0, UP=30, DOWN=31, BACK=32, PRINT=33, MODE=34,
                  POWER=38, SHUTTER=39 };
static inline enum vision_key vision_decode(int adc){
    static const struct { short center; enum vision_key code; } keys[]={
        {15,POWER},{132,UP},{255,SHUTTER},{514,BACK},
        {712,MODE},{791,PRINT},{921,DOWN}
    };
    if(adc>=0 && adc<1024)
        for(unsigned i=0;i<sizeof(keys)/sizeof(*keys);i++)
            if(adc>=keys[i].center-29 && adc<=keys[i].center+29)return keys[i].code;
    return NONE;
}
#endif
