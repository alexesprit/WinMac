from pathlib import Path
s=Path('generic.ll').read_text()
s=s[:s.index('ptr addrspace(2) %heap')]+'ptr addrspace(1) %in, ptr addrspace(1) %out'+s[s.index(') {'):s.index('  %ip =')]+s[s.index('  %base ='):]
Path('two.ll').write_text(s)
