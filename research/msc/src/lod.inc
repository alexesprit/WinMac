static float pixel(unsigned t,unsigned x,unsigned y,unsigned level,unsigned ch){
    return (float[]){t+1,1+x+16*level,1+y+16*level,1+t+128*level}[ch];
}
static unsigned address(int a,unsigned dim,unsigned mode){
    int high=(int)dim-1;
    if(!mode)return a<0?0:a>high?high:a;
    int size=mode==2?dim*2:dim;
    int u=(a%size+size)%size;
    return u>high?size-1-u:u;
}
static float sample(unsigned t,unsigned s,float u,float v,unsigned l,unsigned ch){
    unsigned dim=8>>l;
    unsigned x=address((int)floorf(u*dim),dim,s);
    unsigned y=address((int)floorf(v*dim),dim,s==3);
    return pixel(t,x,y,l,ch);
}
