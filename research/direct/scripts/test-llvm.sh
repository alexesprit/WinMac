#!/bin/bash
set -eu
cd "$(dirname "$0")/../artifacts"
build/bin/llc --version
/opt/homebrew/opt/llvm/bin/llvm-as c.ll -o opaque.bc
/opt/homebrew/opt/llvm/bin/llvm-dis opaque.bc -o opaque.ll
for opt in 0 2; do
  build/bin/llc -march=air -O$opt -filetype=asm opaque.ll -o fork$opt.ll
  build/bin/llc -march=air -O$opt -filetype=obj opaque.ll -o fork$opt.metallib
done
sed '/^!air/,$d;s/define void @convert(i32 %id, ptr addrspace(2) %heap) {/declare i64 @_Z13get_global_idj(i32)\ndefine void @convert(ptr addrspace(2) %heap) {\n  %idx = call i64 @_Z13get_global_idj(i32 0)\n  %id = trunc i64 %idx to i32/' opaque.ll > generic.ll
build/bin/llc -march=air -filetype=asm generic.ll -o generic-post.ll
python3 ../scripts/args.py
build/bin/llc -march=air -filetype=asm two.ll -o two-post.ll
build/bin/llc -march=air -filetype=obj two.ll -o two.metallib
