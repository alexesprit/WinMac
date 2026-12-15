"""Replay and saved-result checks for ballot commoning."""
from light_check import *
direct_steps=[
  "ssaReuseNo light-hair-2 light-hair-2-reuse 96 full multi",
  "ssaReuseSafe light-hair-2 light-hair-2-safe 144 full multi center scattered corner edge",
  "ssaReuseA light-hair-0 light-hair-0-safe 96 full multi",
  "ssaReuseBack light-hair-2-reuse light-hair-2 128 multi full edge corner scattered center",
  "ssaReusePair light-hair-2-safe light-hair-2-reuse 112 full multi"
]
def compare(steps,label,argv):
    if 'run' in argv:run(steps)
    if 'check' in argv or 'extract' in argv:
        audit(steps,label)
        native(steps,label,'extract' in argv)
        with (r/(label+'-stages.csv')).open() as src:
            for row in csv.DictReader(src):
                print(row['label'],row['ballot'],row['group'],row['native_bytes'],row['tg_anchors'])
if __name__=='__main__' and 'emit' not in sys.argv:
    compare(direct_steps,'light-reuse',sys.argv[1:])
emit_steps=[
  "emitReuse2 hair-v2 hair-r2 120 full multi center scattered corner edge",
  "emitReuseBack hair-r2 hair-v2 120 multi full",
  "emitReuse0 A-hair hair-r0 112 full multi",
  "emitPrivate hair-rp hair-r2 112 full multi",
  "emitFast hair-v2 hair-f2 112 full multi",
  "emitFastReuse hair-f2 hair-fr 112 multi full",
  "emitBoth hair-r2 hair-fr 112 full multi",
  "emitDirect hair-r2 light-hair-2-reuse 112 full multi"
]
if __name__=='__main__' and 'emit' in sys.argv:
    compare(emit_steps,'emit-reuse',sys.argv[1:])
