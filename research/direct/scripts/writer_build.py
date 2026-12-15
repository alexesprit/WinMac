"""Create a private LLVM AIR writer study llc. Leave build/ and source untouched."""
from pathlib import Path
import hashlib, subprocess, shlex, sys
base = Path(__file__).resolve().parents[1] / 'artifacts'
build = base / 'build'
root = base / 'llvm-project-d817b702abff09aebf2f4754dbdcc6984bde3780' / 'llvm/lib/Target/AIR'
out = base / 'llvmstudy'
raw = base.parent / 'raw/llvmstudy'
src = base.parent / 'src/llvmstudy'
for p in (out, raw): p.mkdir(parents=True, exist_ok=True)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def edit(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

def link(changes, label):
    ninja = base / 'buildtools/bin/ninja'
    commands = subprocess.check_output([ninja, '-t','commands','llc'], cwd=build, text=True).splitlines()
    old = sha(build/'bin/llc')
    sdk = subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
    work = out / label
    work.mkdir(exist_ok=True)
    with (raw / (label+'.build')).open('w') as log:
        def run(args):
            if '-isysroot' in args:
                args[args.index('-isysroot')+1] = sdk
            print(shlex.join(args), file=log, flush=True)
            subprocess.run(args, cwd=build, stdout=log, stderr=subprocess.STDOUT, check=True)
        extra = []
        for rel, content in changes.items():
            orig = root / rel
            copy = work / orig.name
            obj = work / (orig.name+'.o')
            print(orig.name, sha(orig), file=log)
            cmd, = [shlex.split(line) for line in commands if line.endswith(' -c '+str(orig))]
            if '-include-pch' in cmd:
                # The original build's serialized clang AST can predate an SDK update.
                i = cmd.index('-include-pch') - 1
                assert cmd[i+5] == '-include'
                del cmd[i:i+8]
            cmd[cmd.index('-c')+1] = str(copy)
            for flag, name in [('-MT', obj), ('-MF', str(obj)+'.d'), ('-o', obj)]:
                cmd[cmd.index(flag)+1] = str(name)
            cmd += ['-iquote', str(orig.parent)]
            if not (obj.exists() and copy.exists() and copy.read_text()==content and obj.stat().st_mtime>=copy.stat().st_mtime):
                copy.write_text(content)
                run(cmd)
            print(copy, sha(copy), sha(obj), file=log)
            extra.append(str(obj))
        # Give the linker the modified objects before the static AIR libraries.
        cmd = shlex.split(commands[-1].split(' && ')[1])
        assert cmd[cmd.index('-o')+1]=='bin/llc'
        target = work/'llc'
        cmd[cmd.index('-o')+1] = str(target)
        i = next(i for i,x in enumerate(cmd) if x.startswith('lib/libLLVM'))
        run(cmd[:i] + extra + cmd[i:])
        run([str(target),'--version'])
        assert old == sha(build/'bin/llc')
        print('stock', old, 'variant', sha(target), file=log)
        print(label, sha(target))

def sources(label):
    if label == 'unified':
        change=sources('sync')
        enum='AIRWriter/ValueEnumerator.cpp'
        text=change[enum]
        pos=text.index('  for (auto &F : M)\n    for (auto &Arg : F.args())')
        end=text.index('  auto applyPTMOverride',pos)
        change[enum]=text[:pos]+(src/'unified.inc').read_text()+'\n'+text[end:]
        key='AIRWriter/BitcodeEmitter.cpp'
        orig=edit(change[key],'"slot", L);','"slot", L->getIterator());')
        change[key]=edit(orig,'"view", &I);','"view", I.getIterator());')
        return change
    if label == 'sync':
        change = sources('abi')
        key='AIRTGBarrierInsert.cpp'
        anchor='    // Collect blocks with TG stores and loads.'
        change[key]=edit((root/key).read_text(),anchor,(src/'sync.inc').read_text()+'\n'+anchor)
        return change
    if label == 'explicit':
        change = sources('abi')
        key='AIRTargetMachine.cpp'
        change[key]=edit((root/key).read_text(),
                         '    addPass(createAIRTGBarrierInsertLegacyPass());',
                         '    // Controlled experiment on complete kernels with existing synchronization.')
        return change
    assert label in ('nested','nominal','slots','preserve','handles','targets','formal','abi')
    enum = 'AIRWriter/ValueEnumerator.cpp'
    code = (root / enum).read_text()
    anchor = '          inferredPointee[Arg.getType()] = Ty;'
    code = edit(code,anchor,(src/'nested.inc').read_text().rstrip())
    change = {enum: code}
    if label != 'nested':
        emitter = 'AIRWriter/BitcodeEmitter.cpp'
        text = (root/emitter).read_text()
        before = '    ValueEnumerator E(M, PTM);'
        text = edit(text,before,(src/'texture.inc').read_text()+'\n'+before)
        if label != 'nominal':
            header = '#include "llvm/IR/TypedPointerType.h"\n'
            text = header + edit(text,before,(src/'slots.inc').read_text()+'\n'+before)
            code = header + code
            for name in ['typeIdx','addType']:
                spot = 'unsigned ValueEnumerator::'+name+'(Type *T) {'
                code = edit(code,spot,spot+'''
  if (auto *K = dyn_cast<TypedPointerType>(T))
    return ptrTypeIdx(PointerType::get(T->getContext(), K->getAddressSpace()),
                      K->getElementType());''')
            change[enum] = code
        change[emitter] = text
    if label in ('preserve','handles','targets','formal','abi'):
        key='AIRSystemValues.cpp'
        source=(root/key).read_text()
        change[key]=edit(source,'  if (!M.getNamedMetadata("air.compile_options")) {',
                         '  if (false && !M.getNamedMetadata("air.compile_options")) {')
        change[emitter]=edit(change[emitter],'''              if (!T || T->isPointerTy())
                report_fatal_error("unresolved study handle type");''','''              if (!T || T->isPointerTy()) {
                errs() << "Unresolved " << *L << "\\n";
                for (auto *U : L->users())
                  errs() << "  use: " << *U << "\\n";
                report_fatal_error("unresolved study handle type");
              }''')
        if label != 'preserve':
            spot='              if (!T || T->isPointerTy()) {'
            change[emitter]=edit(change[emitter],spot,'''              // An intermediate handle used only through a typed cast or
              // another pointer load has no required direct element type.
              if (!T || T->isPointerTy()) {
                bool Opaque = !L->use_empty();
                for (auto *U : L->users())
                  Opaque &= isa<BitCastInst>(U) ||
                            (isa<LoadInst>(U) && U->getType()->isPointerTy());
                if (Opaque)
                  T = Type::getInt8Ty(M.getContext());
              }
''' + spot)
        if label in ('targets','formal','abi'):
            change[emitter]=edit(change[emitter],before,(src/'targets.inc').read_text()+'\n'+before)
        if label in ('formal','abi'):
            change[emitter]=edit(change[emitter],'    unsigned CastCounts[3] = {};','    unsigned CastCounts[4] = {};')
            spot='            view(1, S->getValueOperand()->getType(), 2);'
            change[emitter]=edit(change[emitter],spot,spot+'''
          else if (auto *C = dyn_cast<CallInst>(&I)) {
            auto *F = C->getCalledFunction();
            if (F && F->getName().starts_with("air.atomic.") &&
                F->getName().ends_with(".i32"))
              view(0, Type::getInt32Ty(M.getContext()), 3);
          }''')
            change[emitter]=edit(change[emitter],'<< CastCounts[2] <<','<< CastCounts[2] << " atomic " << CastCounts[3] <<')
    if label == 'abi':
        from writer_proto import distinct
        distinct(change,root,src,edit)
    return change

if __name__=='__main__':
    mode = sys.argv[1] if len(sys.argv)>1 else 'nested'
    link(sources(mode),mode)
