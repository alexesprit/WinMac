static uint32_t u32(float f){uint32_t u;memcpy(&u,&f,4);return u;}
static uint32_t expect(const char *name,const uint32_t *a,int i){
    uint32_t x=a[i];
    if(!strcmp(name,"uint"))return u32((float)x);
    if(!strcmp(name,"chain")){
        for(int j=0;j<8;j++)x+=u32((float)x);
        return u32((float)x);
    }
    if(!strcmp(name,"float") || !strcmp(name,"fma"))return u32(fmaf((float)x,0.5f,1.0f));
    if(!strcmp(name,"logic")){
        uint32_t y=a[(i&~3)|((i+1)&3)];
        return (x&y)^y;
    }
    if(!strcmp(name,"mixed") || !strcmp(name,"round") || !strcmp(name,"split")){
        if(!strcmp(name,"mixed"))x=a[i&~1];
        if(!(i&1) && strcmp(name,"round"))return expect("rne",&x,0);
        if((x&0x7fffffff)>0x7f800000)return 0x7fc00000;
        float f;memcpy(&f,&x,4);
        return u32((float)(_Float16)f);
    }
    if(!strcmp(name,"widen")){
        uint16_t h=x;
        _Float16 f;memcpy(&f,&h,2);
        return u32((float)f);
    }
    if(!strcmp(name,"rne") || !strcmp(name,"rtz")){
        if((x&0x7fffffff)>0x7f800000)return ((x>>16)&32768)|32256|((x>>13)&511);
        float f;memcpy(&f,&x,4);_Float16 h=f;
        uint16_t v;memcpy(&v,&h,2);
        if(!strcmp(name,"rtz") && fabsf((float)h)>fabsf(f))v--;
        return v;
    }
    abort();
}
