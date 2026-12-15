"""Build Astra's dedicated-buffer MatMul replay with a guarded pipeline choice."""
import argparse
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path, help="Astra's generated bench-study.m")
parser.add_argument("out", type=Path)
args = parser.parse_args()
source = args.source.read_text()


def replace(anchor, replacement):
    global source
    if source.count(anchor) != 1:
        raise ValueError(f"unexpected replay host: {anchor}")
    source = source.replace(anchor, replacement)


guard = Path(__file__).with_name("shape_guard.h").read_text()
replace("static FILE *outputs;", "static FILE *outputs;\nstatic BOOL bindingsOnly;")
replace("    outputs=fopen(argv[1],\"wbx\");", "    bindingsOnly=getenv(\"WINMAC_STUDY_BINDINGS_ONLY\")!=NULL;\n    outputs=fopen(argv[1],\"wbx\");")
replace("        if (!ps[h][v]) load(h,v);", """        if (bindingsOnly)
          check(v==2 && strncmp(label,"direct",6),@"binding checks require the guarded heap route");
        else if (!ps[h][v]) load(h,v);""")
replace("    [e setComputePipelineState:ps[h][v]];", "    if (!bindingsOnly) [e setComputePipelineState:ps[h][v]];")
replace("static void reference(", guard + "\nstatic void reference(")
replace("      Entry entries[4] = {};", """      Entry entries[4] = {};
      NSMutableArray *views=[NSMutableArray array];
      NSMutableArray *buffers=[NSMutableArray array];""")
replace("        Entry ent = {r.gpuAddress+offset,", """        [views addObject:t];
        [buffers addObject:r];
        Entry ent = {r.gpuAddress+offset,""")
replace("      [e setBuffer:heap offset:0 atIndex:0];", """      if (v==2) {
        BOOL ok=independent(h,top.root[4],top.srv,heap,dummy,cfg,buffers,views,0);
        if (ok) {
          for (int fault=1;fault<=9;fault++)
            check(!independent(h,top.root[4],top.srv,heap,dummy,cfg,buffers,views,fault),@"corrupt test record accepted");
          check(!independent(h,top.root[4],top.srv+4,heap,dummy,cfg,buffers,views,0),@"wrong formats pointer");
          check(!independent(h==1?0:1,top.root[4],top.srv,heap,dummy,cfg,buffers,views,0),@"wrong format");
        }
        fprintf(stderr,"binding,%d,%u,%d,%d,%d\\n",h,slot,mode,split,ok);
        if (bindingsOnly) {
          [e endEncoding];
          free(expected);
          return;
        }
        id<MTLComputePipelineState> choice=ps[h][ok?2:1];
        check(choice!=nil,@"missing guarded/fallback pipeline");
        [e setComputePipelineState:choice];
      }
      [e setBuffer:heap offset:0 atIndex:0];""")
args.out.mkdir()
file = args.out / "bench-guard.m"
file.write_text(source)
subprocess.run(["xcrun", "clang", "-O3", "-ffp-contract=off", "-fobjc-arc", "-framework", "Metal",
                "-framework", "Foundation", file, "-o", args.out / "bench-guard"], check=True)
