#ifndef HUNT_H
#define HUNT_H
#include <stdint.h>
/* Input 320x240 Y8. Bits 0..7 strength, bits 8..9 band (0 = absent). */
unsigned scan(const uint8_t *y,int stride,int x,int row);
/* Private printer buffer, Y8 at 320x240 or 640x480. Never show in preview. */
unsigned expose(uint8_t *paper,int scale,int x,int row,int band);
/* Session-local identity for overlapping views. expose() remains stateless. */
unsigned encounter(uint8_t *paper,int scale,int x,int row,int band);
#ifdef PD_ZONE
int species(void);
const char *codename(int id,int french);
/* Full-size 640 x 480 Y8 + 40 x 30 VU pairs. */
unsigned encounter_color(uint8_t *p,int band,const uint8_t *vu);
#endif
int matched(void);
int morphology(void);
void forget(void);
unsigned palette(unsigned value);
#endif
