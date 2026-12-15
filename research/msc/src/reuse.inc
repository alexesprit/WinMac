    /// Two known, complete SIMD32 groups. Both callers in this experiment
    /// are exact half exchanges. The block identifies the dynamic mask.
    /// Keep reserving scratch for capacity accounting, even on a hit.
    fn allow_reuse(&self, lock: bool) -> bool {
        self.halves && self.s.threads.is_some_and(|t| t.iter().product::<u32>() == 64)
            && match std::env::var("STUDY_REUSE").as_deref() {
                Ok("both") => true,
                Ok("private") => !lock,
                _ => false,
            }
    }

    pub(super) fn study_ballot(&mut self, at: usize, bit: V) -> (V,V) {
        let eligible = self.allow_reuse(false);
        if eligible {
            if let Some(&(pair, lock)) = self.exchange.reused.get(&(at,bit)) {
                // Preserve both synchronization events, including the cyclic one.
                self.exchange_barrier(at);
                if self.exchange_again(at) { self.exchange_barrier(at); }
                eprintln!("repeat {at} {bit:?} {}", if lock { "lock" } else { "private" });
                return pair;
            }
        }
        let four = self.s.m.named_struct("dx.types.fouri32", vec![self.s.t.i32; 4]);
        let r = self.s.op(at,"waveActiveBallot",Attr::NoUnwind,four,116,&[bit]);
        self.s.flags |= flags::WAVE_OPS;
        let low = self.s.m.extract(at,r,0);
        let pair = self.exchanged_ballot(at,low);
        if eligible { self.exchange.reused.insert((at,bit),(pair,false)); }
        pair
    }
