                if let Some((tag, values)) = events.remove(&b) {
                    let multiplier = self.i32(16777619);
                    let salt = self.i32(tag);
                    for v in std::iter::once(salt).chain(values) {
                        let m = self.bin(b, Bin::Mul, z, multiplier);
                        z = self.bin(b, Bin::Xor, m, v);
                    }
                }
