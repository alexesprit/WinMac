// Experimental ViceHook SDK plugin. Run only with a disposable benchmark save.
#include "natives.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {
struct Route {
    unsigned long long model;
    float heading, speed;
    std::vector<Vector3> points;
};

bool loadRoute(FILE *f, Route &r) {
    if (fscanf(f, "%llx %f %f", &r.model, &r.heading, &r.speed) != 3 || !r.model ||
        !std::isfinite(r.heading) || !(r.speed >= 2 && r.speed <= 25))
        return false;
    Vector3 p{};
    int fields;
    while ((fields = fscanf(f, "%f %f %f", &p.x, &p.y, &p.z)) == 3) {
        if (!std::isfinite(p.x) || !std::isfinite(p.y) || !std::isfinite(p.z) ||
            r.points.size() >= 64)
            return false;
        if (!r.points.empty() && std::hypot(p.x - r.points.back().x, p.y - r.points.back().y) < 25)
            return false;
        r.points.push_back(p);
    }
    return fields == EOF && !ferror(f) && r.points.size() >= 2;
}

bool exists(Entity e) { return e.valid() && ENTITY::DOES_ENTITY_EXIST(e); }
bool modelMatches(Entity car, const Route &route) {
    // Kerosene uses the whole 64-bit model key. The generated Hash return truncates it.
    return exists(car) && vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, car) == route.model;
}
void driveTo(Ped ped, Vehicle car, Vector3 target, float speed) {
    constexpr int style = 786603; // Kerosene Calm
    TASK::TASK_VEHICLE_DRIVE_TO_COORD(ped, car, target, speed, 1, 0, style, 7.5f, -1.f);
    TASK::SET_DRIVE_TASK_DRIVING_STYLE(ped, style);
    TASK::SET_DRIVE_TASK_CRUISE_SPEED(ped, speed);
}

void mark(FILE *out, const char *event, const char *detail) {
    FILETIME ft;
    GetSystemTimeAsFileTime(&ft);
    ULARGE_INTEGER time;
    time.LowPart = ft.dwLowDateTime;
    time.HighPart = ft.dwHighDateTime;
    fprintf(out, "%s %llu %s\n", event, (time.QuadPart - 116444736000000000ULL) / 10000, detail);
    fflush(out);
}

const char *run(FILE *out, const Route &route) {
    if (getGameVersion() != 1794606036)
        return "wrong_build";
    // Handler IDs from the pinned ViceHook SDK (see the research report).
    constexpr uint64_t required[] = {
        0xE9500D321E10C3EDULL, // CLEAR_PED_TASKS
        0xD1F0E9882BD42914ULL, // DOES_ENTITY_EXIST
        0xC9BAE7E4AD0BA2FCULL, // GET_CLOSEST_VEHICLE
        0x6C660BB25792A0F9ULL, // GET_ENTITY_COORDS
        0x91D0AAF83DCF226AULL, // GET_ENTITY_HEADING
        0x6DEF2C9A2589560CULL, // GET_ENTITY_MODEL
        0x5ACC207E04945AEFULL, // GET_ENTITY_SPEED
        0x8F49AC9944BF22DDULL, // GET_PED_IN_VEHICLE_SEAT
        0x26A8372BB81C7A4FULL, // GET_PLAYER_INDEX
        0xE5D157829F6B52FEULL, // GET_VEHICLE_PED_IS_USING
        0x38B06F0020E78AE1ULL, // HAS_ENTITY_COLLIDED_WITH_ANYTHING
        0x18AFB44582A4E077ULL, // IS_ENTITY_DEAD
        0x93551A734004CA67ULL, // IS_PLAYER_PLAYING
        0x6471F11FF69D8A77ULL, // PLAYER_PED_ID
        0x82CE26F7A3647B42ULL, // SET_DRIVE_TASK_CRUISE_SPEED
        0x827750982531E41CULL, // SET_DRIVE_TASK_DRIVING_STYLE
        0xF9F5FD94F97BC258ULL, // SET_ENTITY_COORDS
        0xBA3B9AE430D463F9ULL, // SET_ENTITY_HEADING
        0x61E3F9C208A4F29DULL, // SET_PED_INTO_VEHICLE
        0x60ED09180606D50BULL, // SET_VEHICLE_FORWARD_SPEED
        0x9A6288581D5D55D0ULL, // TASK_VEHICLE_DRIVE_TO_COORD
    };
    for (auto id : required)
        if (!nativeExists(id))
            return "missing_native";
    const auto start = route.points.front();
    Ped ped{};
    Vehicle car{};
    const auto deadline = GetTickCount64() + 120000;
    while (GetTickCount64() < deadline) {
        ped = PLAYER::PLAYER_PED_ID();
        if (exists(ped) && PLAYER::IS_PLAYER_PLAYING(PLAYER::GET_PLAYER_INDEX()) &&
            !ENTITY::IS_ENTITY_DEAD(ped))
            break;
        WAIT(250);
    }
    if (GetTickCount64() >= deadline)
        return "world_timeout";
    car = PED::GET_VEHICLE_PED_IS_USING(ped, FALSE);
    const char *source = "seated";
    if (!modelMatches(car, route) || VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) != ped) {
        // Query near the restored player, then verify model and vacancy independently.
        car = VEHICLE::GET_CLOSEST_VEHICLE(ENTITY::GET_ENTITY_COORDS(ped, FALSE), 30.f, 0, 70);
        source = "nearby";
        if (!modelMatches(car, route) || VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1).valid()) {
            if (!spawnVehicle(route.model, start, route.heading, &car) || !modelMatches(car, route))
                return "vehicle_unavailable";
            source = "spawned";
        }
    }
    mark(out, "vehicle", source);
    if (VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) != ped)
        PED::SET_PED_INTO_VEHICLE(ped, car, -1);
    WAIT(500);
    if (VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) != ped)
        return "seat_failed";
    ENTITY::SET_ENTITY_COORDS(car, start, FALSE, FALSE, FALSE, FALSE, -1.f);
    ENTITY::SET_ENTITY_HEADING(car, route.heading);
    VEHICLE::SET_VEHICLE_FORWARD_SPEED(car, 0.f, FALSE);
    WAIT(2000);
    auto p = ENTITY::GET_ENTITY_COORDS(car, FALSE);
    const float angle = std::remainder(ENTITY::GET_ENTITY_HEADING(car) - route.heading, 6.2831853f);
    if (!(std::hypot(p.x - start.x, p.y - start.y) < 4 && std::abs(p.z - start.z) < 4 &&
          std::abs(angle) < 0.2f && ENTITY::GET_ENTITY_SPEED(car) < 1 &&
          VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) == ped))
        return "start_mismatch";

    mark(out, "start", "ready");
    const char *result = "complete";
    for (size_t i = 1; i < route.points.size(); ++i) {
        const auto a = route.points[i - 1], b = route.points[i];
        const float dx = b.x - a.x, dy = b.y - a.y;
        const float len = std::hypot(dx, dy);
        float best = 0;
        auto lastProgress = GetTickCount64();
        driveTo(ped, car, b, route.speed);
        while (true) {
            WAIT(250);
            const auto now = GetTickCount64();
            if (ped != PLAYER::PLAYER_PED_ID() || !exists(car) || ENTITY::IS_ENTITY_DEAD(ped) ||
                VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) != ped) {
                result = "lost_driver";
                break;
            }
            p = ENTITY::GET_ENTITY_COORDS(car, FALSE);
            const float speed = ENTITY::GET_ENTITY_SPEED(car);
            if (!(std::isfinite(p.x) && std::isfinite(p.y) && std::isfinite(p.z) &&
                  std::isfinite(speed))) {
                result = "invalid_observation";
                break;
            }
            const float along = ((p.x - a.x) * dx + (p.y - a.y) * dy) / len;
            const float t = std::clamp(along / len, 0.f, 1.f);
            const float cross = std::hypot(p.x - a.x - t * dx, p.y - a.y - t * dy);
            fprintf(out, "sample %zu %.2f %.2f %.2f %.2f %.2f %.2f\n", i, p.x, p.y, p.z, speed,
                    along, cross);
            if (ENTITY::HAS_ENTITY_COLLIDED_WITH_ANYTHING(car)) {
                result = "contact_flag";
                break;
            }
            if (cross > 15 || std::abs(p.z - (a.z + t * (b.z - a.z))) > 8) {
                result = "off_route";
                break;
            }
            if (std::hypot(p.x - b.x, p.y - b.y) <= 9 && std::abs(p.z - b.z) <= 4) {
                mark(out, "gate", "reached");
                break;
            }
            if (along > best + 1) {
                best = along;
                lastProgress = now;
            }
            if (now - lastProgress > 25000) {
                result = "no_progress";
                break;
            }
        }
        if (std::strcmp(result, "complete"))
            break;
    }
    mark(out, "end", result);
    if (exists(ped))
        TASK::CLEAR_PED_TASKS(ped, FALSE, FALSE);
    return result;
}

void scenario() {
    const char *path = std::getenv("WINMAC_AI_ROUTE");
    const char *events = std::getenv("WINMAC_AI_EVENTS");
    if (!events || !path)
        return;
    FILE *out = fopen(events, "wb");
    if (!out)
        return;
    mark(out, "init", "plugin_ready");
    FILE *f = fopen(path, "rb");
    Route r{};
    const bool valid = f && loadRoute(f, r);
    if (f)
        fclose(f);
    const char *result = valid ? run(out, r) : "invalid_route";
    mark(out, "result", result);
    fclose(out);
}
} // namespace

BOOL WINAPI DllMain(HMODULE mod, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH)
        scriptRegister(mod, scenario);
    if (reason == DLL_PROCESS_DETACH)
        scriptUnregister(mod);
    return TRUE;
}
