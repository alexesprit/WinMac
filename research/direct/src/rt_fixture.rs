// Tiny synthetic compute graph for the RT selector. Use WinMac's own Module,
// binding helpers, two output encodings and exactly the RT stage layout.
use super::bitcode::{Attr::*,Bin::*,Cast::*,Term};
use super::root::{Param,ParamKind,RootLayout,RootSampler,Visibility,with_root_signature};
use super::shader::Shader;
use super::StaticSampler;
use std::{fs,env,path::PathBuf};

#[test]
fn emit_rt_case(){
    let mut s=Shader::new(false);
    s.user_data=8;
    s.samplers=1;
    let line=env::var_os("RT_LINE").is_some();
    let explicit=env::var_os("RT_EXPLICIT").is_some();
    s.threads=Some(if line {[32,1,1]}else{[8,4,1]});
    let (b,i,f,r)=(s.entry,s.t.i32,s.t.f32,s.t.res_ret);
    let z=s.m.i32(0);
    let one=s.m.i32(1);
    let two=s.m.i32(2);
    let four=s.m.i32(4);
    let undef=s.m.undef(i);
    let na=s.m.undef(f);
    let mask=s.m.i8(1);
    let all=s.m.i8(15);
    let zero=s.m.f32(0);
    let unit=s.m.f32(1f32.to_bits());
    let half=s.m.f32(0.5f32.to_bits());
    let epsilon=s.m.f32(0.0625f32.to_bits());
    let cb=s.user_data_handle();
    let header=s.op(b,"cbufferLoadLegacy.i32",ReadOnly,s.t.cbuf_ret,59,&[cb,z]);
    let more=s.op(b,"cbufferLoadLegacy.i32",ReadOnly,s.t.cbuf_ret,59,&[cb,one]);
    let tag=s.m.extract(b,header,0);
    let nearest_index=s.m.extract(b,header,1);
    let linear_index=s.m.extract(b,header,2);
    let magic=s.m.extract(b,more,3);
    let formats=s.root_srv_handle(255);
    let dim=s.m.named_struct("dx.types.Dimensions",vec![i;4]);
    let gid=s.op(b,"groupId.i32",ReadNone,i,94,&[z]);
    let tid=s.op(b,"flattenedThreadIdInGroup.i32",ReadNone,i,96,&[]);
    let x=s.op(b,"threadIdInGroup.i32",ReadNone,i,95,&[z]);
    let y=s.op(b,"threadIdInGroup.i32",ReadNone,i,95,&[one]);
    // Keep backing memory identical for the line-group control.
    let (x,y)=if line {
        let shift=s.m.i32(3);
        let mask=s.m.i32(7);
        (s.m.bin(b,And,x,mask),s.m.bin(b,LShr,x,shift))
    }else{(x,y)};
    let lane=s.op(b,"waveGetLaneIndex",NoUnwind,i,111,&[]);
    let five=s.m.i32(5);
    let block=s.m.bin(b,Shl,gid,five);
    let id=s.m.bin(b,Or,block,tid);
    let parity=s.m.bin(b,And,tid,one);
    let index=s.m.bin(b,Add,parity,one);
    let var=s.heap_handle(b,index,false,true,(2,1033));
    let fix=s.sampler_handle(b,0);
    let point=s.heap_handle(b,nearest_index,true,false,(14,0));
    let linear=s.heap_handle(b,linear_index,true,false,(14,0));
    let mut heap=|slot,kind,props|{
        let key=s.m.i32(slot);
        s.heap_handle(b,key,false,false,(kind,props))
    };
    let dest=heap(0,4107,0);
    let t2=heap(1,2,1033);
    let t3=heap(3,4,1033);
    let cube=heap(4,5,1033);
    let table=heap(5,12,20);
    let atomic=heap(6,4108,4);
    let t1=heap(7,1,1033);
    let write3=heap(8,4100,1033);
    let writeint=heap(9,4106,1028);
    let raw=heap(10,11,0);
    let first=s.op(b,"rawBufferLoad.f32",ReadOnly,r,139,&[formats,z,undef,mask,four]);
    let word=s.m.extract(b,first,0);
    let word=s.m.cast(b,Bitcast,word,i);
    let mut out=vec![tag,word,id];
    let three=s.m.i32(3);
    let level=s.m.bin(b,And,gid,three);
    let stride=s.m.bin(b,Shl,one,level);
    let step=s.m.cast(b,UiToFp,stride,f);
    let delta=s.m.bin(b,Mul,step,epsilon);
    let vertical=env::var_os("RT_VERTICAL").is_some();
    let other=if vertical { y } else { s.m.bin(b,LShr,tid,one) };
    let other=s.m.bin(b,And,other,one);
    let mut coord=|v|{
        let g=s.m.cast(b,UiToFp,v,f);
        let scale=s.m.bin(b,Mul,g,delta);
        s.m.bin(b,Add,scale,epsilon)
    };
    let u=if vertical { epsilon } else { coord(parity) };
    let v=coord(other);
    let lev=if explicit || line {s.m.cast(b,UiToFp,level,f)}else{zero};
    let mut push=|name,code,args:&[_],n|{
        let q=s.op(b,name,ReadOnly,r,code,args);
        for channel in 0..n{
            let val=s.m.extract(b,q,channel);
            out.push(s.m.cast(b,Bitcast,val,i));
        }
    };
    push("textureLoad.f32",66,&[var,z,x,y,undef,undef,undef,undef],1);
    push("sampleLevel.f32",62,&[t2,fix,u,v,na,na,z,z,undef,zero],1);
    if explicit {push("sampleLevel.f32",62,&[t2,point,u,v,na,na,z,z,undef,lev],1);}else{push("sample.f32",60,&[t2,point,u,v,na,na,z,z,undef,na],1);}
    push("sampleLevel.f32",62,&[t3,point,u,v,half,na,z,z,z,zero],1);
    if explicit {push("sampleLevel.f32",62,&[t3,point,u,v,half,na,z,z,z,lev],1);}else{push("sample.f32",60,&[t3,point,u,v,half,na,z,z,z,na],1);}
    push("sampleLevel.f32",62,&[t1,point,u,na,na,na,z,undef,undef,zero],1);
    push("sampleLevel.f32",62,&[cube,point,unit,zero,zero,na,undef,undef,undef,zero],1);
    push("textureGather.f32",73,&[t2,point,u,v,na,na,z,z,z],4);
    for (handle,mip,channels) in [(t2,z,&[0,1,3][..]),(t3,z,&[0,1,2,3]),(t1,z,&[0,3]),(table,undef,&[0])] {
        let q=s.op(b,"getDimensions",ReadOnly,dim,72,&[handle,mip]);
        for &ch in channels{out.push(s.m.extract(b,q,ch));}
    }
    let field=s.m.bin(b,Mul,parity,four);
    let read=s.op(b,"rawBufferLoad.f32",ReadOnly,r,139,&[table,id,field,mask,four]);
    let q=s.m.extract(b,read,0);
    out.push(s.m.cast(b,Bitcast,q,i));
    let min=s.m.i32(6);
    out.push(s.op(b,"atomicBinOp.i32",NoUnwind,i,78,&[atomic,min,id,z,undef,tid]));
    let bits=s.m.bin(b,Shl,one,lane);
    let or=s.m.i8(1);
    out.push(s.op(b,"waveActiveBit.i32",NoUnwind,i,120,&[bits,or]));
    let use_bit=s.m.cmp(b,super::bitcode::pred::EQ,level,z);
    let test=s.m.select(b,use_bit,z,bits);
    out.push(s.op(b,"unaryBits.i32",ReadNone,i,33,&[test]));
    let q=s.op(b,"getDimensions",ReadOnly,dim,72,&[raw,undef]);
    out.push(s.m.extract(b,q,0));
    let q=s.op(b,"sampleLevel.f32",ReadOnly,r,62,&[t2,linear,u,v,na,na,z,z,undef,zero]);
    let q=s.m.extract(b,q,0);
    out.push(s.m.cast(b,Bitcast,q,i));
    out.extend([magic,lane]);
    assert_eq!(out.len(),32);
    s.op(b,"textureStore.f32",NoUnwind,s.t.void,67,&[write3,x,y,gid,u,v,half,unit,all]);
    s.op(b,"bufferStore.i32",NoUnwind,s.t.void,69,&[writeint,id,undef,id,x,y,tag,all]);
    let scale=s.m.i32(128);
    let address=s.m.bin(b,Mul,id,scale);
    for (n,q) in out.chunks_exact(4).enumerate(){
        let extra=s.m.i32(n as u32*16);
        let byte=s.m.bin(b,Add,address,extra);
        s.op(b,"rawBufferStore.i32",NoUnwind,s.t.void,140,&[dest,byte,undef,q[0],q[1],q[2],q[3],all,four]);
    }
    s.m.terminate(b,Term::Ret);
    let root=RootLayout{flags:RootLayout::flags_for(true),params:vec![
        Param{kind:ParamKind::Constants{dwords:8},register:0,space:0,visibility:Visibility::All},
        Param{kind:ParamKind::Srv,register:255,space:1,visibility:Visibility::All}],
        samplers:vec![RootSampler{sampler:StaticSampler{filter:0,address:[3;3],mip_lod_bias:0.,
            max_anisotropy:1,comparison:1,border:0,min_lod:0.,max_lod:16.},
            filter:0,register:0,space:0,visibility:Visibility::All}]};
    let dir=PathBuf::from(env::var_os("RT_FIXTURE").unwrap());
    let name=if line {"rtline"}else if explicit {"rtlevel"}else if vertical {"rtquad"}else{"rtcase"};
    let blob=s.finish();
    if env::var_os("STUDY_SSA").is_some(){
        assert!(blob.starts_with(b"compute "));
        fs::write(dir.join(format!("{name}.ssa")),blob).unwrap();
        fs::write(dir.join(format!("{name}.layout")),format!("{:?}\n1\n",root.params)).unwrap();
    }else{
        let dx=with_root_signature(&blob,&root.serialize()).unwrap();
        fs::write(dir.join(format!("{name}.dxil")),dx).unwrap();
    }
}
