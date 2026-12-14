"""Use PR71's checked DXIL generator verbatim with the verified private VSH2."""
from pathlib import Path
import hashlib,os,shutil,subprocess as sp
here=Path(__file__).resolve().parents[1]
a=here/'artifacts'
src=a/'hair.vsh2'
if not src.exists():
    folder=Path.home()/'Library/Application Support/orca/chat-scratch/55bb934e5b859473d9c857c806c36df3/gameplay/sahib/cache/shaders/32537572255051f7/9b'
    shutil.copyfile(next(folder.glob('cc781e03*')),src)
cache=src.read_bytes()
assert len(cache)==281473 and hashlib.sha256(cache).hexdigest()=='e073d4e55f0ea3d7a8878c3fabcad3ca1f5f5a3ab4b5b92d38c2a242213100ce'
d=a/'pr71'
(d/'src/matmul_dxil').mkdir(parents=True,exist_ok=True)
for f in ['matmul_dxil.rs','matmul_dxil/ballot.rs','matmul_dxil/exchange.rs']:
    b=sp.check_output(['git','show','8d32b8d:crates/winmac-shader/examples/'+f],cwd=here)
    (d/'src'/('main.rs' if f=='matmul_dxil.rs' else f)).write_bytes(b)
(d/'Cargo.toml').write_text('''[package]
name="pr71"
version="0.1.0"
edition="2024"
[workspace]
[dependencies]
winmac-shader={path="../../../../crates/winmac-shader"}
''')
sp.run(['cargo','build','--offline','--quiet'],cwd=d,check=True)
for v in ['original','uniform','ballot','lighting','multi']:
    b=sp.check_output([d/'target/debug/pr71','hair']+([] if v=='original' else [v]),input=cache)
    if v=='original':assert b==(a/'A-hair.dxil').read_bytes()
    else:(a/('pr-'+v+'.dxil')).write_bytes(b)
    print(v,len(b),hashlib.sha256(b).hexdigest(),flush=True)
