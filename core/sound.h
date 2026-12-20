#ifndef PHASME_SOUND_H
#define PHASME_SOUND_H
#include <stdint.h>
/* One mono voice, 8 kHz, signed 16-bit. No float, sample files or effects DSP.
 * The caller owns the buffer until playback completes. */
enum cue { PULSE, CONTACT, SHUTTER_SOUND, FEED };
enum { SOUND_RATE=8000, SOUND_SAMPLES=3200 };
static int wave_sample(unsigned phase){
    int x=(phase>>16)&32767;
    int y=(x*(32768-x))>>15;
    return phase>>31?-y:y;
}
static int envelope(int i,int attack,int end){
    if(i<0||i>=end)return 0;
    if(i<attack)return i*256/attack;
    int release=(end-i)*256/(end-attack);
    return release*release/256;
}
static unsigned render_sound(int16_t *pcm,unsigned cue,unsigned level){
    if(level>100)level=100;
    unsigned n=cue==PULSE?1280:cue==SHUTTER_SOUND?1920:SOUND_SAMPLES;
    unsigned a=0,b=0,noise=2387u;
    int low=0;
    for(unsigned i=0;i<n;i++){
        int j=(int)i,hz,other,e,f,air=0;
        noise=noise*1664525u+1013904223u;
        int hiss=(int)(noise>>18)-8192;
        low+=(hiss-low)/3;
        if(cue==PULSE){
            /* Gliding echo that rises in pitch as the image resolves. */
            hz=380+3*(int)level+110*(1280-j)/1280;other=hz+9;
            e=envelope(j,72,1200)/4;f=e/2;
        }else if(cue==CONTACT){
            /* Two slowly beating partials converge, then slip apart. */
            hz=655+14000/(j+35);other=647+j/60;
            e=envelope(j,96,3100)*2/3;f=envelope(j-295,340,3150)/2;
        }else if(cue==SHUTTER_SOUND){
            hz=248+77000/(j+80);other=hz*2+21;
            e=envelope(j,22,1820);f=e/3;
            air=low*(envelope(j,6,320)+envelope(j-445,5,320))/128;
        }else{
            int tooth=j%200;
            hz=315+tooth/6;other=hz*3+13;
            e=envelope(tooth,13,195)/3;f=e/4;
            air=hiss*e/384;
        }
        a+=(unsigned)hz*536871u;b+=(unsigned)other*536871u;
        int sample=(wave_sample(a)*e+wave_sample(b)*f)/256+air;
        pcm[i]=(int16_t)(i+32<n?sample:0);
    }
    return n;
}
#endif
