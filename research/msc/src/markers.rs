// Use only inside a private WinMac copy. Each bit labels one result, in
// increasing decoded-PC order, low then high. Never modify input storage.
pub(super) fn mark(mut code: Vec<u8>, wave64: bool) -> Vec<u8> {
    use crate::gfx10::{decode,Encoding,Fields};
    let Some(mask) = std::env::var("STUDY_FMA_MARKER").ok().map(|v| v.parse::<u64>().unwrap()) else {return code};
    let original=decode(&code).unwrap();
    let mut site=0;
    for inst in &original {
        if inst.name()!=Some("v_pk_fma_f16") {continue;}
        assert_eq!(inst.encoding,Encoding::Vop3p);
        let Fields::Valu(v)=inst.fields(wave64) else {unreachable!()};
        assert_eq!((inst.words.len(),v.neg,v.neg_hi,v.opsel,v.opsel_hi),(2,0,0,0,7));
        // fields.rs decodes NEG_LO from word 1 bits 29..31 and NEG_HI
        // from word 0 bits 8..10. Only operand 2 (the addend) is tagged.
        if (mask>>site)&1!=0 {code[inst.offset+7] ^= 0x80;}
        if (mask>>(site+1))&1!=0 {code[inst.offset+1] ^= 4;}
        site+=2;
    }
    assert_eq!(site,64);
    let after=decode(&code).unwrap();
    assert_eq!(original.len(),after.len());
    let mut k=0;
    for (a,b) in original.iter().zip(after.iter()){
        if a.name()!=Some("v_pk_fma_f16") {assert_eq!(a,b); continue;}
        assert_eq!((a.offset,a.encoding,a.opcode),(b.offset,b.encoding,b.opcode));
        let mut expect=a.fields(wave64);
        let Fields::Valu(ref mut v)=expect else {unreachable!()};
        v.neg=(((mask>>k)&1) as u8)<<2;
        v.neg_hi=(((mask>>(k+1))&1) as u8)<<2;
        assert_eq!(b.fields(wave64),expect);
        k+=2;
    }
    code
}
