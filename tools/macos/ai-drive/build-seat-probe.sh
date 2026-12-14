#!/bin/bash
# Build in a new staging directory. The two source checkouts are read-only.
set -eu
src=$(cd "${1:?ViceHook source checkout}" && pwd)
dep=$(cd "${2:?MinHook v1.3.3 checkout}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir "${3:?new staging directory}"
cd "$3"
mkdir build mods
cd build
cp -R "$src/src" "$src/sdk" .
patch -p1 < "$here/vicehook-crossover-fibers.patch"
wininclude="$(x86_64-w64-mingw32-g++ -print-sysroot)/x86_64-w64-mingw32/include"
cpp="$wininclude/c++/$(x86_64-w64-mingw32-g++ -dumpversion)"
clang="$(brew --prefix llvm)/bin/clang++"
for unit in core overlay console trace input spawn; do
    "$clang" --target=x86_64-w64-mingw32 -fms-extensions -O2 -std=c++17 \
        -isystem "$cpp" -isystem "$cpp/x86_64-w64-mingw32" -isystem "$wininclude" \
        -I"$dep/include" -Isrc -DNOMINMAX -DWIN32_LEAN_AND_MEAN -include share.h \
        -c "src/$unit.cpp" -o "$unit.o"
done
for file in "$dep"/src/{buffer,hook,trampoline}.c "$dep/src/hde/hde64.c"; do
    x86_64-w64-mingw32-gcc -O2 -c "$file" -o "$(basename "$file" .c).o"
done
x86_64-w64-mingw32-g++ -shared -static ./*.o -o ../mods/ViceHook.dll \
    -lpsapi -ld2d1 -ldwmapi -ldwrite -lwindowscodecs -lole32 -luuid -lgdi32 -luser32
x86_64-w64-mingw32-g++ -std=c++17 -shared -static -O2 -Isdk/inc "$here/seat-probe.cpp" \
    ../mods/ViceHook.dll -o ../mods/Seat.asi
