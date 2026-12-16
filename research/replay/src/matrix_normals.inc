    // No zeros, subnormals, nonfinite values or large magnitudes. All inputs
    // and both exact pair sums in the directed cases are normal or larger.
    if (mode == 10 || mode == 11) {
        H down[] = {1025/65536.f,1,-.125f,.125f};
        H up[] = {1055/65536.f,1,-.125f,.125f};
        H neg[] = {1023/65536.f,1025/2048.f,255/2048.f,.125f};
        H pos[] = {994/65536.f,.5f,255/2048.f,.125f};
        for(int i=0;i<m;i++)for(int t=0;t<k;t++) {
            int ix=t<4?t:2+(t&1);
            A[64+i*k+t]=(mode==10?down:up)[ix];
        }
        for(int t=0;t<k;t++)for(int j=0;j<n;j++) {
            int ix=t<4?t:2+(t&1);
            B[96+t*n+j]=(mode==10?neg:pos)[ix];
        }
        for(int i=0;i<m*n;i++)A[32000+i]=.03125f;
    }
    if (mode >= 12 && mode <= 15) {
        seed=137+mode;
        for(int i=0;i<W;i++)for(int r=0;r<2;r++){
            seed=1664525*seed+1013904223;
            uint32_t x=seed^(seed>>17);
            // Log-uniform exponent buckets [2^-7,1), dense [1/2,1),
            // coarsely quantized [1/128,1], positive log bucket values.
            uint16_t exp=mode==13?14:8+((x>>10)%7);
            uint16_t sig=(x&1023)|(exp<<10)|((mode==15)?0:((x>>16)&32768));
            H v;
            memcpy(&v,&sig,2);
            if(mode==14)v=(x&32768?-1:1)*(1+(int)(x&127))/128.f;
            (r?B:A)[i]=v;
        }
    }
    for(int r=0;r<3;r++){
        H *base=r==0?A+64:r==1?B+96:A+32000;
        for(int i=0;i<(r==0?m*k:r==1?k*n:m*n);i++){
            float mag=fabsf(base[i]);
            if(!(mag>=0x1p-7f && mag<=1.f))__builtin_trap();
        }
    }
