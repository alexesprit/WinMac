// Probe the same deterministic inputs as the full-grid host. Report only
// views backed by real resources. A word without a descriptor is insufficient.
#include "model/wide.hpp"
int main(int argc, char **argv) {
    assert(argc == 3);
    Fixture::Inputs in(argv[1], std::strtoul(argv[2], nullptr, 10));
    const auto &view = in.buf.at(999);
    assert(in.classes.size() == 1024 && view.at(273) == 0x80000000u);
    assert(in.root[5] + 32 == 273 * 32);
    std::puts("stable-view-snapshot-v1");
    for (int i : {4, 5}) std::printf("root %d %u\n", i, in.root[i]);
    if (!in.extra.empty()) {
        assert(in.root[4] + 160 == 21 * 32);
        assert(in.extra.size() == 4096 && view.at(21) == 0x80000000u);
        std::printf("word 21 %u\n", view.at(21));
    }
    std::printf("word 273 %u\n", view.at(273));
}
