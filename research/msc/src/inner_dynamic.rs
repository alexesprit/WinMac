#[test]
fn dynamic_images(){
    use crate::resource::tests::WATERFALL_INDEXED_WAVE32 as base;
    let dst=std::path::PathBuf::from(std::env::var_os("INNER_OUT").unwrap());
    let kind=std::env::var("VARIANT").unwrap();
    for (label,masked,reordered) in [("keys",false,false),("partial",true,false),("reverse",true,true)]{
        let mut w=base[..4].to_vec();
        w.extend([base[6],0xfa00_0400,base[8],base[9],base[10],
                  0x7e24_0202, 0x3424_2487, 0x3820_2112]); // output at 32, v16 = id*4
        w.extend([0xf408_0b02,0xfa00_0420,0xe030_1000,0x800b_1310]); // s[44:47] at 33. v19=keys[id]
        w.extend([0x360e_269f,base[12], // image = (v19 & 31) << 5
                  0x2c22_2685,0x3622_2283,0x3422_2284]); // sampler = ((v19>>5) & 3)<<4
        w.extend([0x7e18_0280,0xbe97_037e]); // v12=0, s23 saves full EXEC
        if masked {w.extend([0x2c2c_2687,0x7da4_2c81,0xbf88_0000]);} // cmpx 1,(v19>>7), skip empty
        let skip=w.len()-1;
        w.push(0xbe99_037e);
        let outer=w.len();
        w.extend([0x7e38_0511,0x7da4_221c,0xbe9a_037e,0xbe95_037e]);
        let inner=w.len();
        w.extend([base[16],base[17],base[4],0x3800_0000,base[18],base[19],base[21],base[22],base[24]]);
        if reordered{w[inner+2..inner+6].rotate_left(2);}
        let back=|pos:usize,len:usize|0xbf89_0000|((pos as i32-len as i32-1)as u16 as u32);
        w.push(back(inner,w.len()));
        w.extend([0xbefe_031a,0xbe99_4719]);
        w.push(back(outer,w.len()));
        if masked {w[skip]=0xbf88_0000+(w.len()-skip-1) as u32;}
        w.extend_from_slice(&base[26..]);
        let f=dst.join(format!("tex_{label}_{kind}"));
        std::fs::write(f.with_extension("gfx"),w.iter().flat_map(|v|v.to_le_bytes()).collect::<Vec<_>>()).unwrap();
        let shader=build(&w,false,0);
        std::fs::write(f.with_extension("dxil"),shader.dxil).unwrap();
    }
}
