/* One-shot SHA-256 for our fixed, sub-MiB RAM catalogue (FIPS 180-4).
 * The allowed digests and layout are compiled into the receiver. */
static uint32_t rotr32(uint32_t x,unsigned n){return x>>n | x<<(32-n);}
static int matches(const uint8_t *src,unsigned n,const uint8_t digest[32]){
    static const uint32_t k[64]={
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    uint32_t z[]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    unsigned end=(n+72u)&~63u;
    for(unsigned off=0;off<end;off+=64){
        if(!(off&4095))DOCK_FEED();
        uint32_t w[64]={0};
        for(unsigned j=0;j<64;j++){
            unsigned l=off+j;
            unsigned v=l<n?src[l]:l==n?128:0;
            w[j/4]|=v<<(24-8*(j%4));
        }
        if(off+64==end)w[15]=n*8;
        for(unsigned i=16;i<64;i++){
            uint32_t x=w[i-15],y=w[i-2];
            w[i]=w[i-16]+(rotr32(x,7)^rotr32(x,18)^(x>>3))+w[i-7]+(rotr32(y,17)^rotr32(y,19)^(y>>10));
        }
        uint32_t a=z[0],b=z[1],c=z[2],d=z[3],e=z[4],f=z[5],g=z[6],h=z[7];
        for(unsigned i=0;i<64;i++){
            uint32_t t=h+(rotr32(e,6)^rotr32(e,11)^rotr32(e,25))+((e&f)^(~e&g))+k[i]+w[i];
            uint32_t u=(rotr32(a,2)^rotr32(a,13)^rotr32(a,22))+((a&b)^(b&c)^(c&a));
            h=g;g=f;f=e;e=d+t;d=c;c=b;b=a;a=t+u;
        }
        z[0]+=a;z[1]+=b;z[2]+=c;z[3]+=d;z[4]+=e;z[5]+=f;z[6]+=g;z[7]+=h;
    }
    for(unsigned i=0;i<32;i++)if((uint8_t)(z[i/4]>>(24-8*(i%4)))!=digest[i])return 0;
    return 1;
}
