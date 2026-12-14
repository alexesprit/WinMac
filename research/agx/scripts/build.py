from pathlib import Path
import subprocess as sp
base=Path(__file__).resolve().parents[1]
a=base/'artifacts'
s=(a/'study/probe.m').read_text()
s=s[:s.index('static void validate')]+s[s.index('int main('):]
s=s[:s.index('        const char *expected')]+'''        fwrite(output.contents,1,output.length,stdout);
    }
}
'''
s=s.replace('options.preprocessorMacros', 'options.mathMode=MTLMathModeSafe;\n        options.preprocessorMacros')
(a/'probe.m').write_text(s)
sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',a/'probe.m','-o',a/'probe'],check=True)
