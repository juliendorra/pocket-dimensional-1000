/* Host integration test against SDK declarations using simulated I/O. */
#include <assert.h>
#define main camera_entry
#include "main.c"
#undef main

static uint8_t lcd[320*240],uv[320*120],sensor[640*480];
static int stopped,submitted;
uint32_t apx_ticks(void){return 900;}
enum apx_display_state apx_display_status(void){return APX_DISPLAY_READY;}
int apx_camera_files_suspend(void){stopped=1;return 0;}
uint32_t apx_camera_command(unsigned c,const uint8_t *i,size_t l,uint8_t *o,size_t *n){
    assert(c==6&&!i&&!l&&o&&n);return 0;
}
int apx_camera_files_raw_frame(const uint8_t **out,size_t *n){
    *out=sensor;*n=sizeof sensor;return 0;
}
int apx_printer_submit_photo_luma(const uint8_t *buf,size_t n,unsigned w,unsigned h,
                                 unsigned pitch,unsigned ow,unsigned oh){
    assert(stopped&&buf==sensor&&n==sizeof sensor);
    assert(w==640&&h==480&&pitch==640&&ow==384&&oh==512);
    submitted++;return 0;
}
int main(void){
    apx_camera_preview_overlay(lcd,uv,320);shutter();assert(state==LIVE);
    for(unsigned i=0;i<sizeof lcd;i++)lcd[i]=i%4<2?255:0;
    apx_camera_preview_overlay(lcd,uv,320);shutter();assert(state==SNAP);
    for(unsigned i=0;i<sizeof sensor;i++)sensor[i]=i%4<2?255:0;
    uint8_t before[sizeof lcd];memcpy(before,lcd,sizeof lcd);
    process_photo();shutter();
    assert(state==PRINTING&&submitted==1);
    assert(memcmp(before,lcd,sizeof lcd)==0);
    unsigned altered=0;
    for(unsigned i=0;i<434*640;i++)altered+=sensor[i]!=(i%4<2?255:0);
    assert(altered>500);
    assert(memchr(sensor+434*640,12,20*640)!=NULL);
    assert(memchr(sensor+454*640,12,26*640)!=NULL);
}
