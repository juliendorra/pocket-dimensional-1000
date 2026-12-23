#ifndef PD_AUDIO_LINK
#define PD_AUDIO_LINK
#include <stdint.h>
/* Mono PCM16. All lengths are in samples. No DMA or I/O in this module. */
enum { LINK_LOW, LINK_HIGH, LINK_ULTRA };
typedef struct {
    uint32_t bits[4];
    uint16_t cell, pos, phase[2], step[2];
    int32_t x[2], y[2];
    uint64_t energy;
    uint8_t run[4], votes, lane, hold;
} LinkRx;
int link_init(LinkRx *rx, unsigned rate, unsigned band);
unsigned link_send(int16_t *out,unsigned capacity,unsigned rate,unsigned band,unsigned id);
/* For parallel decoders, call link_vote exactly once when link_mix returns 1.
 * At that boundary x,y hold the two raw 5 ms quadrature sums. */
int link_mix(LinkRx *rx,int16_t sample);
unsigned link_vote(LinkRx *rx);
unsigned link_validate(uint32_t frame);
/* Call once per sample. Zero means no complete frame. */
unsigned link_sample(LinkRx *rx,int16_t sample);
#endif
