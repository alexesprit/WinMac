#[test]
fn nested_images() {
    use crate::resource::tests::WATERFALL_INDEXED_WAVE32 as base;
    let dst=std::path::PathBuf::from(std::env::var_os("INNER_OUT").unwrap());
    let kind=std::env::var("VARIANT").unwrap();
    for (name,images,samplers) in [("same",1,1),("i2",2,1),("i8",8,1),("i32",32,1),("s2i4",4,2),("s4i8",8,4)] {
        let mut w=base[..4].to_vec();
        // Use the same 32-entry view table as the HLSL fixtures. Output
        // UAV at offset 0x400 (view 32). Compute disjoint lane addresses.
        w.extend([base[6],0xfa00_0400,base[8],base[9],base[10],
                  0x7e24_0202, 0x3424_2487, 0x3820_2112]); // v18=s2, v18<<7, v16|v18
        w.extend([0x360e_0080+(images-1),base[12]]);
        // A sampler per run of 'images' lanes. Hardware table entries are 16B.
        w.extend([0x2c22_0080+(images as u32).trailing_zeros(), // v_lshrrev_b32 v17,k,v0
                  0x3622_2280+(samplers-1),0x3422_2284]);
        w.extend([0xbe97_037e,0xbe99_037e]); // s23 and s25 save EXEC
        let outer=w.len();
        w.extend([0x7e38_0511,0x7da4_221c,0xbe9a_037e,0xbe95_037e]); // s28 from v17, cmpx, save s26,s21
        let inner=w.len();
        w.extend([base[16],base[17],base[4],0x3800_0000,base[18],base[19],base[21],base[22],base[24]]);
        let back=|pos:usize,len:usize| 0xbf89_0000 | ((pos as i32-len as i32-1) as u16 as u32);
        w.push(back(inner,w.len()));
        w.extend([0xbefe_031a,0xbe99_4719]); // restore s26 then retry s25
        w.push(back(outer,w.len()));
        w.extend_from_slice(&base[26..]);
        let f=dst.join(format!("tex_{name}_{kind}"));
        std::fs::write(f.with_extension("gfx"),w.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>()).unwrap();
        let shader=build(&w,false,0);
        std::fs::write(f.with_extension("dxil"),shader.dxil).unwrap();
    }
}
