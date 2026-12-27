/* The on-flash format is shared. Only installed Hunt may open these banks. */
#ifdef PD_DISCOVERY_HOST
#include "../../../../lib/printer-cam/include/journal.h"
#else
#include "journal.h"
#endif
#ifndef PD_DISCOVERY_HOST
static int did_installed(void){
    struct apx_spi_info info;
    struct pd_image header;
    uint32_t entry;
    apx_spi_get_info(&info);
    return info.jedec==0x856015u && !info.status &&
        !apx_spi_read(0x2618,&entry,4) && entry==0x4000u &&
        !apx_spi_read(PD_META_AT,&header,sizeof header) &&
        header.magic==0x31434450u && header.board==211646 &&
        header.version==2 && header.state==3 && pd_sizes_valid(&header) &&
        header.header_crc==did_crc((const uint8_t *)&header,52) &&
        !memcmp(header.build,APX_BUILD_ID,16);
}
static int remember_family(unsigned id){
    display_idle();
    int result=UNSAVED;
    if(!apx_spi_init() && did_installed())result=did_save(id);
    apx_spi_shutdown();
    return result;
}
#endif
