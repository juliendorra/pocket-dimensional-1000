#include "receiver.h"
static uint8_t buf[4096+PD_REPLY];
uint8_t *buffer(void){return buf;}
int receive(unsigned cmd,unsigned len){return pd_receiver(cmd,buf,len,buf+4096);}
