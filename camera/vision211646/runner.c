/* Compile the upstream headless emulator unchanged, then read two symbols
 * from its private DDR after scheduled execution. No board I/O. */
#define main run_vpc
#include <main.c>
#undef main

int main(int argc,char **argv){
    int result=run_vpc(argc,argv);
    if(result||stop_reason)return 1;
    unsigned long ready=strtoul(getenv("PD_READY"),NULL,0)-DDR_BASE;
    unsigned long off=strtoul(getenv("PD_PAPER"),NULL,0)-DDR_BASE;
    if(ready>=DDR_SIZE||off>DDR_SIZE-384*672)return 2;
#ifdef MOCK_SENSOR
    extern int check_frames(void);
    if(!check_frames())return ddr[ready]?6:0;
#endif
    if(ddr[ready]!=1){fprintf(stderr,"No receipt produced\n");return 3;}
    FILE *f=fopen("receipt.pgm","wb");
    if(!f)return 4;
    fprintf(f,"P5\n384 672\n255\n");
    for(int i=0;i<384*672;i++)fputc(255-ddr[off+i]*255/32,f);
    return fclose(f)!=0;
}
