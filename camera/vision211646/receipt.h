#ifndef PD_RECEIPT_H
#define PD_RECEIPT_H
#include <stdint.h>
enum { PAPER_W=384, PAPER_H=672, DOTS=PAPER_W*PAPER_H };
/* Tenths of a percent, second, hertz and a count of planes. */
typedef struct {int anchor,drift,pulse,planes;} Readings;
unsigned develop_scene(uint8_t *scratch,const uint8_t *src,int x,int y,Readings *r);
/* Output in paper feed order. 0 = white, 32 = black, no electrical timing. */
unsigned receipt(uint8_t *dots,uint8_t *scratch,const uint8_t *src,int x,int y,int fr);
#endif
