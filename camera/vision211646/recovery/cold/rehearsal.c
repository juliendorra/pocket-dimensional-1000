/* Run the recovery decision without relying on a previous game in DDR.
 * The cold variant alone can use the bootstrap's saved SRAM stack page.
 * The USB rehearsal uses ordinary RAM startup and a cleared metadata page. */
extern void apx_spi_boot_recovery(void);
extern void apx_cache_flush_range(const void *,const void *);
_Noreturn void pd_stage_exit(unsigned reason){
 volatile uint32_t *mark=(volatile uint32_t *)0x02220000;
 mark[0]=0x32524450u; /* PDR2 */
 mark[1]=reason;
 mark[2]=~reason;
 mark[3]=211646u;
 apx_cache_flush_range((const void *)mark,(const void *)(mark+4));
 apx_bootrom();
}
int main(void){
 apx_spi_boot_recovery();
 const uint32_t *h=(const uint32_t *)META;
 int ok=valid(h);
 pd_stage_exit(!ok && pd_route(0,ok,PD_CONFIRMED)==PD_USB?2:3);
}
