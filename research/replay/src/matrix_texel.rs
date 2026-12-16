// The driver prepends the path of WinMac's actual texel.rs.
fn main() {
    println!("dxgi,metal,element,view_offset,logical_offset,misalign,bytes,meta,id,allow_fold,width");
    for dxgi in [10,12,54,57] {
        let f=texel::format(dxgi).unwrap();
        for pos in [0,64,128] {
            for gap in 0..16/f.bytes {
                let start=pos+gap*f.bytes;
                let size=524288-start;
                let folded=texel::fold(start as u64,f.bytes,size/f.bytes,16,1<<28,524288).unwrap();
                assert_eq!(folded.misalign,gap);
                assert_eq!(folded.offset,pos as u64);
                assert_eq!(texel::gap(start as u64,f.bytes,16),Some(gap));
                for allow in [false,true] {
                    let [address,object,word]=texel::entry(0x100000+start as u64,21,gap,size as u64,allow);
                    assert_eq!(address,0x100000+start as u64);
                    assert_eq!(object!=0,allow||gap==0);
                    println!("{dxgi},{},{},{pos},{start},{gap},{size},{word},{object},{},{}",
                             f.metal,f.bytes,u8::from(allow),folded.width);
                }
            }
        }
    }
}
