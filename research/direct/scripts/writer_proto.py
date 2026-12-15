"""A private prototype key for overloaded nominal resource arguments."""
def distinct(change,root,src,edit):
    emitter='AIRWriter/BitcodeEmitter.cpp'
    enum='AIRWriter/ValueEnumerator.cpp'
    calls='AIRWriter/FunctionWriter.cpp'
    helper='''
static FunctionType *studyPrototype(const Function *F, const PointeeTypeMap &PTM) {
  if (!F)
    report_fatal_error("study requires direct calls");
  auto *Type = PTM.get(const_cast<Function *>(F));
  if (auto *Override = dyn_cast_or_null<FunctionType>(Type))
    return Override;
  return F->getFunctionType();
}
'''
    for key in (emitter,enum,calls):
        code=change[key] if key in change else (root/key).read_text()
        start='namespace metal {'
        if key==emitter:
            code=edit(code,'''      if (!Ins.second && Ins.first->second != Sig)
        report_fatal_error("resource function signature collision");''',
                      (src/'prototypes.inc').read_text().rstrip())
            code=edit(code,'E.typeIdx(Fn->getFunctionType())','E.typeIdx(studyPrototype(Fn, PTM))')
        elif key==enum:
            assert code.count('addFunctionType(F.getFunctionType(), &F);')==2
            code=code.replace('addFunctionType(F.getFunctionType(), &F);',
                              'addFunctionType(studyPrototype(&F, PTM), &F);')
            code=edit(code,'if (Sib.getFunctionType() != FT)','if (studyPrototype(&Sib, PTM) != FT)')
            code=edit(code,'ptrTypeIdx(F->getType(), F->getFunctionType())',
                      'ptrTypeIdx(F->getType(), studyPrototype(F, PTM))')
        else:
            assert code.count('CI->getFunctionType()')==3
            code=code.replace('CI->getFunctionType()','studyPrototype(CI->getCalledFunction(), E.PTM)')
        change[key]=edit(code,start,start+'\n'+helper)
