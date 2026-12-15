// Composition of WinMac's indexed Wave32 test with the width extraction
// test in emit/lower/tests.rs. No captured program words.
fn synth_width(count:u32)->(Vec<u32>,usize,usize) {
    use crate::resource::tests::WATERFALL_INDEXED_WAVE32 as a;
    assert!(count.is_power_of_two() && count<=32);
    let mut w=a[..4].to_vec();
    // UAV 32. Indexed byte offset of this lane in a 128-byte group row.
    w.extend([a[6],0xfa00_0400,a[10],0x7e24_0202,0x3424_2487,0x3820_2112,
              0x360e_0080+count-1,a[12],a[14],a[15]]);
    let repeat=|pos:usize,len:usize|0xbf89_0000|((pos as i32-len as i32-1) as u16 as u32);
    let first=w.len();
    w.extend([a[16],a[17],a[18],a[19],0xd54e_0008,0x0278_1a0e,a[24]]);
    w.push(repeat(first,w.len()));
    w.extend([a[26],a[15]]);
    let second=w.len();
    // A resource access to the same view, 1D unnormalized load at x=lane.
    w.extend([a[16],a[17],a[18],a[19],0xf000_0100,0x0003_0c00,a[24]]);
    w.push(repeat(second,w.len()));
    // Pack a per-texture tag and the low width-minus-one bits.
    w.extend([a[26],0x3818_1908,a[27],a[28],a[29]]);
    (w,first,second)
}

fn decide_width(w:&[u32],label:&str,accept:bool){
    let table=|slot|RootParam{root:RootType::Table,table_offset_dwords:0,sgprs:1,
        base_register:0,user_data:slot,slot};
    let bytes=w.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>();
    let p=ir::build(&bytes,false,32).unwrap();
    let st=structure::structure(&p).unwrap();
    let r=resource::track(&p,&[table(0),table(1)],HwStage::Cs,Some(&st)).unwrap();
    let ids:Vec<_>=r.waterfall.loads.iter().filter(|(b,_)|
        p.blocks[*b].insts.iter().any(|x|x.name()=="v_alignbit_b32")).collect();
    println!("decision {label} {} total {}",ids.len(),r.waterfall.loads.len());
    assert_eq!(ids.len(),accept as usize,"{label}");
}

#[test]
fn dimension_mutations(){
    let (w,i,j)=synth_width(8);
    decide_width(&w,"positive",true);
    for (name,at,val) in [
        ("key",i+1,0x7da4_0014),
        ("todo",i-1,0xbe95_0380),
        ("retry",i+6,0xbe95_4717),
        ("feedback",i+4,0xd54e_0007),
        ("shift",i+5,0x0274_1a0e),
        ("words",i+5,0x0278_1c0d),
        ("kind",j+4,0xf000_0108),
        ("different_table",i+3,0x2800_0020),
    ]{
        let mut x=w.clone();x[at]=val;decide_width(&x,name,false);
    }
    for (name,word) in [("index_escape",0x7e12_0214),("desc_escape",0x7e12_020c)] {
        let mut x=w.clone();
        x.insert(i+8,word);decide_width(&x,name,false);
    }
    let mut more=w.clone();
    more.insert(i+6,0x7e12_0280);more[i+8]-=1;
    decide_width(&more,"extra_op",false);
}

#[test]
fn dimension_kernels(){
    let dir=std::path::PathBuf::from(std::env::var_os("DIM_FOLDER").unwrap());
    let mode=std::env::var("STUDY_DIM_MODE").unwrap();
    for count in [1,2,4,8,16,32] {
        let (w,_,_)=synth_width(count);
        let stem=dir.join(format!("d{count}-{mode}"));
        std::fs::write(stem.with_extension("gfx"),w.iter().flat_map(|x|x.to_le_bytes()).collect::<Vec<_>>()).unwrap();
        let shader=build(&w,false,if mode=="width"{2}else{1});
        let ssa=std::env::var_os("STUDY_SSA").is_some();
        let path=stem.with_extension(if ssa {"ssa"} else {"dxil"});
        if path.exists(){assert_eq!(std::fs::read(&path).unwrap(),shader.dxil);}
        else{std::fs::write(path,shader.dxil).unwrap();}
    }
}
