// Experimental ViceHook SDK plugin. Run only with a disposable benchmark save.
#include "natives.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace {
struct Route {
    unsigned long long model;
    float heading, speed;
    std::vector<Vector3> points;
    std::vector<bool> passive;
    size_t scoreGate = 0; // Zero retains scoring from departure for older routes.
};

bool loadRoute(FILE *f, Route &r) {
    if (fscanf(f, "%llx %f %f", &r.model, &r.heading, &r.speed) != 3 || !r.model ||
        !std::isfinite(r.heading) || !(r.speed >= 2 && r.speed <= 25))
        return false;
    Vector3 p{};
    char first;
    while (fscanf(f, " %c", &first) == 1) {
        ungetc(first, f);
        const bool passive = first == 'v' || first == 's';
        if (passive) {
            char tag[6]{};
            if (r.points.empty() || fscanf(f, "%5s", tag) != 1 ||
                std::strcmp(tag, first == 'v' ? "via" : "score") != 0)
                return false;
            if (first == 's') {
                if (r.scoreGate) return false;
                r.scoreGate = r.points.size();
            }
        }
        if (fscanf(f, "%f %f %f", &p.x, &p.y, &p.z) != 3)
            return false;
        if (!std::isfinite(p.x) || !std::isfinite(p.y) || !std::isfinite(p.z) ||
            r.points.size() >= 64)
            return false;
        if (!r.points.empty() && std::hypot(p.x - r.points.back().x, p.y - r.points.back().y) < 25)
            return false;
        r.points.push_back(p);
        r.passive.push_back(passive);
    }
    return !ferror(f) && r.points.size() >= 2 && !r.passive.back();
}

bool exists(Entity e) { return e.valid() && ENTITY::DOES_ENTITY_EXIST(e); }
bool modelMatches(Entity car, const Route &route) {
    // Kerosene uses the whole 64-bit model key. The generated Hash return truncates it.
    return exists(car) && vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, car) == route.model;
}
bool atNoon() {
    return CLOCK::GET_CLOCK_HOURS() == 12 && CLOCK::GET_CLOCK_MINUTES() == 0;
}

// Build 1.0.2.1 returns a managed array: five header cells, then Entity pairs.
// Copy the game-owned data before making another native call.
const char *checkTraffic(Ped driver, Vehicle car) {
    alignas(16) uint64_t buffer[8]{};
    PED::GET_PED_NEARBY_VEHICLES(driver, reinterpret_cast<Any>(buffer));
    uint64_t header[5]{};
    HANDLE process = GetCurrentProcess();
    if (!ReadProcessMemory(process, reinterpret_cast<void *>(buffer[0]), header, sizeof(header), nullptr)
        || header[2] > 512)
        return "traffic_observation_failed";
    std::vector<Entity> vehicles(header[2]);
    if (!vehicles.empty() && !ReadProcessMemory(process, reinterpret_cast<void *>(buffer[0] + sizeof(header)),
                                                vehicles.data(), vehicles.size() * sizeof(Entity), nullptr))
        return "traffic_observation_failed";
    for (const auto vehicle : vehicles)
        if (vehicle != car && exists(vehicle))
            return "traffic_present";
    return nullptr;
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
        0x05DEF27D30079634ULL, // GET_PED_NEARBY_VEHICLES
        0x04D21127C5AD3A60ULL, // SET_CLOCK_TIME
        0x6D40C881B2E5A6F3ULL, // PAUSE_CLOCK
        0x3D4E6E6637D30DF7ULL, // GET_CLOCK_HOURS
        0x47DC2440B1E9DDCEULL, // GET_CLOCK_MINUTES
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
        if (!spawnVehicle(route.model, start, route.heading, &car) || !modelMatches(car, route))
            return "vehicle_unavailable";
        source = "spawned";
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
    CLOCK::SET_CLOCK_TIME(12, 0, 0, FALSE);
    CLOCK::PAUSE_CLOCK(TRUE, FALSE);
    struct ClockHold {
        ~ClockHold() { CLOCK::PAUSE_CLOCK(FALSE, FALSE); }
    } clockHold;
    WAIT(2000);
    if (!atNoon())
        return "clock_mismatch";
    if (auto reason = checkTraffic(ped, car))
        return reason;
    auto p = ENTITY::GET_ENTITY_COORDS(car, FALSE);
    const float angle = std::remainder(ENTITY::GET_ENTITY_HEADING(car) - route.heading, 6.2831853f);
    if (!(std::hypot(p.x - start.x, p.y - start.y) < 4 && std::abs(p.z - start.z) < 4 &&
          std::abs(angle) < 0.2f && ENTITY::GET_ENTITY_SPEED(car) < 1 &&
          VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) == ped))
        return "start_mismatch";

    mark(out, "departure", "noon_clear");
    if (!route.scoreGate)
        mark(out, "start", "departure");
    const char *result = "complete";
    for (size_t i = 1; i < route.points.size(); ++i) {
        const auto a = route.points[i - 1], b = route.points[i];
        const float dx = b.x - a.x, dy = b.y - a.y;
        const float len = std::hypot(dx, dy);
        float best = 0;
        auto lastProgress = GetTickCount64();
        // Road samples shape the observed corridor. Only destinations issue AI tasks.
        if (!route.passive[i - 1]) {
            size_t target = i;
            while (route.passive[target])
                ++target;
            driveTo(ped, car, route.points[target], route.speed);
        }
        while (true) {
            WAIT(250);
            const auto now = GetTickCount64();
            if (ped != PLAYER::PLAYER_PED_ID() || !exists(car) || ENTITY::IS_ENTITY_DEAD(ped) ||
                VEHICLE::GET_PED_IN_VEHICLE_SEAT(car, -1) != ped) {
                result = "lost_driver";
                break;
            }
            if (!atNoon()) {
                result = "clock_mismatch";
                break;
            }
            if (auto reason = checkTraffic(ped, car)) {
                result = reason;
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
            // A passive gate is a line across the road. A sample can land beyond it.
            const float t = route.passive[i] ? std::max(0.f, along / len)
                                             : std::clamp(along / len, 0.f, 1.f);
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
            if (route.passive[i] && along >= len) {
                if (i == route.scoreGate)
                    mark(out, "start", "road_gate");
                break;
            }
            if (!route.passive[i] && std::hypot(p.x - b.x, p.y - b.y) <= 9 && std::abs(p.z - b.z) <= 4) {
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
    const char *gate = std::getenv("WINMAC_AI_GATE");
    if (!events || !path || !gate)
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
    // Let the host verify the restored save and renderer before touching the world.
    const auto deadline = GetTickCount64() + 420000;
    while (valid && GetFileAttributesA(gate) == INVALID_FILE_ATTRIBUTES &&
           GetTickCount64() < deadline)
        WAIT(250);
    const char *result = !valid ? "invalid_route" :
        GetFileAttributesA(gate) == INVALID_FILE_ATTRIBUTES ? "host_gate_timeout" : run(out, r);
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
