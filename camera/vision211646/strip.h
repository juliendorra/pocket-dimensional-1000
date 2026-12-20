#ifndef PD_STRIP_H
#define PD_STRIP_H
#include "receipt.h"
enum { HEAD=384, LINES=48, STRIP=HEAD*LINES };
/* Output in printer4 dot-major order. Returns zero when no presence was found. */
unsigned strip(uint8_t *dst,uint8_t *work,const uint8_t *src,int y,int fr);
#endif
