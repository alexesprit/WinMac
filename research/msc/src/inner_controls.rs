// These are compile-only perturbations of a synthetic test fixture. They
// must remain unoptimized when the conditions of the proof are violated.
fn perturb(w:&[u32],outer:usize,inner:usize) {
    let table=|slot|RootParam { root:RootType::Table, table_offset_dwords:0,sgprs:1,
        base_register:0,user_data:slot,slot };
    let check=|what:&str,x:&[u32],accept:bool|{
        let code:Vec<u8>=x.iter().flat_map(|v|v.to_le_bytes()).collect();
        let p=ir::build(&code,false,32).unwrap();
        let st=structure::structure(&p).unwrap();
        let r=resource::track(&p,&[table(0),table(1)],HwStage::Cs,Some(&st)).unwrap();
        assert_eq!(r.waterfall.loads.len(),accept as usize,"{what}");
        println!("control {what} {accept}");
    };
    check("canonical",w,true);
    let mut x=w.to_vec();
    x[inner+2..inner+6].rotate_left(2);
    check("reordered",&x,true);
    for (name,pos,word) in [
        ("wrong_key",inner+1,0x7da4_0014), // compare with v0 instead of v7
        ("wrong_init",inner-1,0xbe95_0317), // s21 comes from pre-sampler s23
        ("wrong_retry",inner+8,0xbe95_4719), // retry uses parent todo s25
        ("feedback",inner+7,0x0043_0702), // sample result overwrites v7
        ("coordinate",inner+7,0x0043_0c0c), // sample address aliases destination
    ]{
        let mut x=w.to_vec();x[pos]=word;
        check(name,&x,false);
    }
    for (name,word) in [("image_escape",0x7e12_020c),("index_escape",0x7e12_0214)]{
        let mut x=w.to_vec();x.insert(inner+13,word);
        check(name,&x,false);
    }
    let mut x=w.to_vec();
    x.insert(inner+8,0x7e12_0280); // an unmodeled VGPR write in the loop
    x[inner+10]-=1;
    x[inner+13]-=1;
    check("extra_write",&x,false);
    assert_eq!(outer+4,inner);
}
