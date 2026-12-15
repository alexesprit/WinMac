                if self.x.native.stage == HwStage::Cs && !self.x.native.wave64
                    && self.x.host_wave32 && self.console_lanes && !self.halves
                    && std::env::var_os("STUDY_FIRST").is_some()
                    && matches!(v.src.first(), Some(&Operand::Vector { .. }))
                    && let Some((mask, _)) = self.exec_ballot(inst)
                {
                    let zero = self.s.m.i32(0);
                    let nz = self.s.m.cmp(c, pred::NE, mask, zero);
                    let index = self.unary_bits(c, 32, mask);
                    let lane = self.s.m.select(c, nz, index, zero);
                    self.s.flags |= flags::WAVE_OPS;
                    let first = self.read_lane(a, lane);
                    eprintln!("selected explicit first");
                    return int(self, first);
                }
