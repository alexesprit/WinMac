// Insert only in a private compiler copy at the uncompressed program boundary.
// The two low bits select negation changes, the next two absolute-value changes.
pub(super) fn label(mut code: Vec<u8>, wave64: bool) -> Vec<u8> {
    use crate::gfx10::{decode, Encoding, Fields};
    let mask: u8 = std::env::var("STUDY_SIGN_TAG").unwrap().parse().unwrap();
    assert!(mask < 16 && wave64);
    let parsed = decode(&code).unwrap();
    let mut test = Vec::new();
    for (n,i) in parsed.iter().enumerate() {
        if i.name()!=Some("v_exp_f32") || i.encoding!=Encoding::Vop3 {continue;}
        let Fields::Valu(v)=i.fields(wave64) else {unreachable!()};
        assert_eq!((i.words.len(),v.neg,v.abs),(2,1,0));
        let bit=1<<test.len();
        if mask&bit!=0 {code[i.offset+7]^=0x20;}
        if mask&(bit<<2)!=0 {code[i.offset+1]^=1;}
        test.push(n);
    }
    assert_eq!(test.len(),2);
    let after=decode(&code).unwrap();
    assert_eq!(parsed.len(),after.len());
    for (n,(i,j)) in parsed.iter().zip(&after).enumerate() {
        let Some(pos)=test.iter().position(|&p|n==p) else {
            assert_eq!(i,j);
            continue;
        };
        assert_eq!((i.offset,i.encoding,i.opcode),(j.offset,j.encoding,j.opcode));
        let mut expected=i.fields(wave64);
        let Fields::Valu(ref mut v)=expected else {unreachable!()};
        v.neg^=(mask>>pos)&1;
        v.abs^=(mask>>(pos+2))&1;
        eprintln!("v-exp {} {pos} {} {}",i.offset,v.neg,v.abs);
        assert_eq!(expected,j.fields(wave64));
    }
    code
}
