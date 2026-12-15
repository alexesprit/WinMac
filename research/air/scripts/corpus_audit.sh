#!/bin/bash
# Run from research/. Regenerate in an isolated tree after the previous translator and replay studies.
set -euo pipefail
state=${1:-audit}
[[ "$state" == audit || "$state" == run ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
if [[ "$state" == run && ! -e msc/artifacts/vote/target/release/examples/vote_emit ]]; then
    (cd msc/artifacts/vote && cargo build --offline --release --locked -p winmac-shader --example vote_emit)
fi
corpus_check() {
    local name="$1"
    shift
    python3 "air/scripts/corpus_$name.py" "$state" "$@"
}
corpus_check make
corpus_check convert build convert
air/scripts/py air/scripts/corpus_text.py "$state"
corpus_check scan control direct msc
corpus_check roots prepare pilot others
corpus_check native pilot others
corpus_check cap
corpus_check review
corpus_check budget pilot build native
corpus_check device pilot lit.fade.4 lit-uneven late-uneven
corpus_check budget panel build native
corpus_check device panel lit.fade.4 lit-uneven late-uneven
corpus_check transfer
corpus_check crossover
corpus_check crossnative
corpus_check uselist
echo 'Verified 770 inputs, 44 controlled programs, 20 Resolve pairs and both IR input forms.'
