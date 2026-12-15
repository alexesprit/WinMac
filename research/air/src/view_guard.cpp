// Use the exact same fixture constructor and command-dependent configuration as the replay.
#include "typed_inputs.hpp"
#include <cstdlib>
int main(int argc, char **argv) {
    assert(argc>=3);
    for(int n=2;n<argc;n++) {
        assert(!setenv("DEEP_CFG",argv[n],1));
        Fixture::Inputs in(argv[1],7);
        assert(in.root[4]==32*16 && in.root[5]==32*272);
        assert(in.views.at(302)==in.buf.at(302));
        for(auto &[slot,data]:in.views) {
            auto tag=in.buf.at(999).at(slot);
            assert((tag>>31)==1 && !data.empty());
            printf("%d,%u,%u,%zu,%u,%u\n",n-2,slot,tag,data.size(),in.root[4]/32,in.root[5]/32);
        }
    }
}
