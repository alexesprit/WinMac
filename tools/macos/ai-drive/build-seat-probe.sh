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
cat > seat-probe.cpp <<'SEAT_PROBE'
// Disposable-save ViceHook SDK probe. Set WINMAC_SEAT_GATE to a file created after world load.
#include "natives.h"
#include <cmath>
#include <cstdlib>
#include <cstdio>

namespace {
HMODULE module;
bool exists(Entity e) { return e.valid() && ENTITY::DOES_ENTITY_EXIST(e); }

void afterReturn() {
    char line[96];
    snprintf(line, sizeof(line), "seat-probe callback returned; next frame=%d", MISC::GET_FRAME_COUNT());
    logLine(line);
}

void testSeat() {
    const char* gate = std::getenv("WINMAC_SEAT_GATE");
    if (!gate) return;
    for (int i = 0; GetFileAttributesA(gate) == INVALID_FILE_ATTRIBUTES; ++i) {
        if (i == 600) { logLine("seat-probe world gate timed out"); return; }
        WAIT(250);
    }
    const Ped ped = PLAYER::PLAYER_PED_ID();
    if (!exists(ped) || !PLAYER::IS_PLAYER_PLAYING(PLAYER::GET_PLAYER_INDEX()) ||
        PED::IS_PED_IN_ANY_VEHICLE(ped, FALSE, FALSE, FALSE)) {
        logLine("seat-probe requires an active, on-foot player"); return;
    }
    // Spawn a known model beside the player. This tests seating independently of road selection.
    Vector3 pos = ENTITY::GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS(ped, {4.f, 0.f, 0.f, 0.f});
    if (!std::isfinite(pos.x) || !std::isfinite(pos.y) || !std::isfinite(pos.z)) {
        logLine("seat-probe invalid spawn position"); return;
    }
    Vehicle car{};
    logLine("seat-probe requesting Stanier");
    if (!spawnVehicle(0x72373068d9e0599eULL, pos, 0.f, &car) || !exists(car)) {
        logLine("seat-probe spawn failed"); return;
    }
    logLine("seat-probe spawned Stanier");
    if (VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1).valid()) {
        logLine("seat-probe driver seat occupied"); return;
    }
    auto model = vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, car);
    int previousFrame = MISC::GET_FRAME_COUNT();
    PED::SET_PED_INTO_VEHICLE(ped, car, -1);
    int confirmed = 0;
    for (int i = 0; i < 10 && confirmed < 2; ++i) {
        WAIT(500);
        if (!exists(car) || !exists(ped) || !(PLAYER::PLAYER_PED_ID() == ped)) break;
        int frame = MISC::GET_FRAME_COUNT();
        bool usingCar = PED::GET_VEHICLE_PED_IS_USING(ped, FALSE) == car;
        bool driver = VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) == ped;
        auto p = ENTITY::GET_ENTITY_COORDS(ped, TRUE), v = ENTITY::GET_ENTITY_COORDS(car, TRUE);
        char line[320];
        snprintf(line, sizeof(line), "seat-probe frame=%d model=%016llx using_target=%d driver=%d ped=(%.3f,%.3f,%.3f) car=(%.3f,%.3f,%.3f)",
                 frame, static_cast<unsigned long long>(model), int(usingCar), int(driver), p.x,p.y,p.z,v.x,v.y,v.z);
        logLine(line);
        confirmed = usingCar && driver && frame > previousFrame ? confirmed + 1 : 0;
        previousFrame = frame;
    }
    logLine(confirmed == 2 ? "seat-probe PASS" : "seat-probe driver verification failed");
    scriptRegister(module, afterReturn);
}
}
BOOL WINAPI DllMain(HMODULE m, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) { module = m; scriptRegister(m, testSeat); }
    return TRUE;
}
SEAT_PROBE
x86_64-w64-mingw32-g++ -std=c++17 -shared -static -O2 -Isdk/inc seat-probe.cpp \
    ../mods/ViceHook.dll -o ../mods/Seat.asi
