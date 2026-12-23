/* Included only by the independent WebUSB stage. All RAM addresses are
 * constants. The bootstrap copy of the dock remains untouched on failure. */
#include "resources.h"
#define MEDIA 0x022e0000u
_Static_assert(PD_CONFIRMED==3, "descriptor state");
_Static_assert(EXTRA+PD_DATA_MAX==MEDIA && MEDIA+PD_MEDIA_MAX==0x02400000u,
               "bad memory layout");

static uint32_t crc_table[256];
static uint8_t scratch[4096];

static int load_extended(const struct pd_image *h) {
    if (h->magic!=0x31434450u || h->board!=211646 || h->version!=2 ||
        h->state!=PD_CONFIRMED || crc32((const uint8_t *)h,52)!=h->header_crc ||
        !pd_sizes_valid(h)) return 0;
    if (apx_spi_init()) return 0; /* SDK restores pins on init error. */
    struct apx_spi_info info;
    apx_spi_get_info(&info);
    int ok=0;
    if (info.status & 1u) goto done;
    for (unsigned i=0;i<256;i++) {
        uint32_t x=i;
        for (int k=0;k<8;k++) x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        crc_table[i]=x;
    }
    const unsigned sizes[]={h->code,h->data,h->media,h->resources};
    uint8_t *const targets[]={(uint8_t *)RUN,(uint8_t *)EXTRA,(uint8_t *)MEDIA};
    uint32_t crc=~0u,addr=PD_SLOT_AT;
    for (unsigned bank=0;bank<4;bank++) {
        for (unsigned pos=0;pos<sizes[bank];) {
            unsigned n=sizes[bank]-pos;
            if (n>sizeof scratch) n=sizeof scratch;
            uint8_t *p=bank==3?scratch:targets[bank]+pos;
            int err=bank==3?pd_read_resource(h,pos,p,n):apx_spi_read(addr,p,n);
            if (err) goto done;
            for (unsigned i=0;i<n;i++) crc=(crc>>8)^crc_table[(crc^p[i])&255];
            addr+=n;
            pos+=n;
            apx_maintenance();
        }
        /* Require the receiver marker in executable bytes, never in assets. */
        if (!bank) {
            static const char tag[]="PD1000-USB-RAM1";
            unsigned i=0;
            while (i+sizeof tag<=h->code && memcmp(targets[0]+i,tag,sizeof tag)) i++;
            if (i+sizeof tag>h->code) goto done;
        }
    }
    ok=(~crc==h->body_crc);
done:
    apx_spi_shutdown();
    return ok;
}

/* RAM already contains the validated payload. Zero only the unused tails
 * and the three scratch banks. No second copy and no addresses from flash. */
static void handoff_extended(const struct pd_image *h) {
    uint32_t plan[]={
        6, RUN+h->code, PD_CODE_MAX-h->code, 0x02200000,0x4000, 0x02210000,0x10000,
        EXTRA+h->data,PD_DATA_MAX-h->data, 0x02080000,0x80000,
        MEDIA+h->media,PD_MEDIA_MAX-h->media, 0
    };
    handoff(plan);
}
