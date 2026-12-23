#ifndef PD_RESOURCES_H
#define PD_RESOURCES_H
/* Version 2, little-endian words. The application may re-open its read-only
 * resource span after handoff with the board SPI reader initialized. */
#include <appotech/spi.h>
#define PD_META_AT 0x26000u
#define PD_SLOT_AT 0x27000u
#define PD_SAVE_AT 0x1f8000u
#define PD_CAPACITY (PD_SAVE_AT - PD_SLOT_AT)
#define PD_CODE_MAX 0x20000u
#define PD_DATA_MAX 0xc0000u
#define PD_MEDIA_MAX 0x120000u
struct pd_image {
    uint32_t magic, board, version, state, code, data, body_crc;
    char build[16];
    uint32_t media, resources, header_crc;
};
_Static_assert(sizeof(struct pd_image)==56, "bad header packing");
_Static_assert(APX_SPI_CAPACITY==0x200000u, "unexpected NOR size");

static inline int pd_sizes_valid(const struct pd_image *h) {
    if (!h->code || h->code>PD_CODE_MAX || !h->data || h->data>PD_DATA_MAX ||
        h->media>PD_MEDIA_MAX) return 0;
    uint32_t loaded=h->code+h->data+h->media;
    return loaded<=PD_CAPACITY && h->resources<=PD_CAPACITY-loaded;
}

/* Caller supplies a validated header. Even an untrusted offset cannot cross
 * into settings or wrap around to startup. The SDK owns the SPI session. */
static inline int pd_read_resource(const struct pd_image *h, uint32_t off,
                                   void *dst, uint32_t len) {
    if (!pd_sizes_valid(h) || off>h->resources || len>h->resources-off)
        return APX_SPI_INVALID;
    if (!len) return APX_SPI_OK;
    return apx_spi_read(PD_SLOT_AT+h->code+h->data+h->media+off,dst,len);
}
#endif
