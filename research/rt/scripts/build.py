from pathlib import Path
import subprocess as sp
root=Path(__file__).resolve().parents[1]
d=root.parent/'direct'
def original(file):
    return sp.check_output(['git','show','174dd03:tools/metal/msc-probes/rt-study/hot/'+file],text=True)
src=original('main.rs').replace('mod layout;','#[path="../../../../crates/winmac-gpu/src/pipeline/layout.rs"] mod layout;')
src=src.replace('fs::read_to_string("../../bench-logs/rt-profile-stock-20261214-125816/hot-paths.csv")','fs::read_to_string("../rt/artifacts/hot.csv")').replace('build/{h}-{mode}','../rt/artifacts/{h}')
src=src[:src.index('        let same =')]+'''        println!("{h},{mode},{}",wrapped.len());
    }
}
'''+original('options.rs')
(d/'src/bin/hot.rs').write_text(src)
profile=Path.home()/'Development/other/WinMac/bench-logs/rt-profile-stock-20261214-125816'
(root/'artifacts/hot.csv').write_bytes((profile/'hot-paths.csv').read_bytes())
sp.run(['cargo','run','--offline','--target-dir','artifacts/cargo','--bin','hot','--','776d835d','87df9971','9a6eb0b3','8bbcbda6'],cwd=d,check=True)
