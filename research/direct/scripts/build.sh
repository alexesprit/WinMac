#!/bin/bash
set -eu
cd "$(dirname "$0")/../artifacts"
rev=d817b702abff09aebf2f4754dbdcc6984bde3780
if [ ! -d llvm-project-$rev/llvm ]; then
  curl -fLsS "https://codeload.github.com/imperatormk/llvm-project/tar.gz/$rev" -o llvm.tar.gz
  tar -xzf llvm.tar.gz --include '*/llvm/*' --include '*/cmake/*' --include '*/libc/*' --include '*/third-party/*' --exclude '*/llvm/test/*'
fi
if [ ! -d buildtools ]; then
  /usr/bin/python3 -m pip install --target buildtools --no-deps --only-binary=:all: cmake==3.31.6 ninja==1.11.1.4
fi
export PATH="$PWD/buildtools/cmake/data/bin:$PWD/buildtools/bin:$PATH"
cmake -S llvm-project-$rev/llvm -B build -G Ninja -DLLVM_TARGETS_TO_BUILD="" -DLLVM_EXPERIMENTAL_TARGETS_TO_BUILD=AIR -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DLLVM_INCLUDE_TESTS=OFF -DLLVM_INCLUDE_BENCHMARKS=OFF -DLLVM_INCLUDE_EXAMPLES=OFF -DLLVM_ENABLE_BINDINGS=OFF -DLLVM_ENABLE_ZSTD=OFF -DLLVM_ENABLE_LIBXML2=OFF -DLLVM_ENABLE_ZLIB=OFF -DLLVM_ENABLE_TERMINFO=OFF -DLLVM_ENABLE_PROJECTS="" -DLLVM_ENABLE_ASSERTIONS=OFF
nice -n 15 ninja -C build -j6 llc
