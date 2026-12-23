// WebAssembly adapter. Only approved element types and validated boxes reach it.
#include "../../core/slip.h"
static uint8_t storage[1024*384+640*480+64];
static unsigned bins[100+52];
unsigned *profile_base(void){return bins;}
unsigned char *memory_base(void){return storage;}
void draw(int stride,int kind,int x,int y,int w,int h,int turn,int scale,int align){
    SlipBox b={x,y,w,h,turn,scale,align};
    if(kind==0)slip_photo(storage,stride,storage+1024*384,b,scale,align);
    else if(kind==1)slip_rule(storage,stride,b);
    else if(kind==4)slip_profiles(storage,stride,b,bins,bins+100);
    else if(kind==5)slip_badge(storage,stride,b,(const char*)storage+1024*384+640*480,1);
    else slip_text(storage,stride,b,(const char*)storage+1024*384+640*480,kind==2);
}
