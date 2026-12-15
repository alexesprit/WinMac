use super::*;

struct Fixture {
    module: Module,
    reduction: V,
    bit_broadcast: V,
    record_broadcast: Option<V>,
    words_limit: Option<V>,
    owner_test: V,
    owner: V,
}

fn declare(m: &mut Module, name: &str, ret: Ty, operands: &[V], attr: Attr) -> V {
    let ty = m.func_ty(ret, operands.iter().map(|&v| m.type_of(v)).collect());
    m.function(name, ty, Some(attr), false)
}

/// A closed Resolve-like control graph. The source words are deliberately
/// synthetic. The nested shape uses one entry-fixed raw read of a record.
fn fixture(nested: bool, combined: bool) -> Fixture {
    let mut m = Module::default();
    let root = m.new_block();
    let seed = if nested { m.new_block() } else { root };
    let word_head = if nested { m.new_block() } else { root };
    let entry = if nested { m.new_block() } else { root };
    let empty = m.new_block();
    let front = m.new_block();
    let head = m.new_block();
    let start = m.new_block();
    let skip = m.new_block();
    let join = m.new_block();
    let back = if combined { join } else { m.new_block() };
    let leave = m.new_block();
    let exit = m.new_block();
    let done = m.new_block();
    let i32t = m.int(32);
    let f32t = m.float();
    let i1t = m.int(1);
    let zero = m.i32(0);
    let one = m.i32(1);
    let max_bits = m.i32(31);
    let watchdog = m.i32(16384);
    let true_ = m.bool(true);
    let false_ = m.bool(false);
    let first_code = m.i32(118);
    let first = declare(
        &mut m,
        "dx.op.waveReadLaneFirst.i32",
        i32t,
        &[first_code, zero],
        Attr::NoUnwind,
    );
    let ctz_code = m.i32(32);
    let ctz = declare(
        &mut m,
        "dx.op.unaryBits.i32",
        i32t,
        &[ctz_code, zero],
        Attr::ReadNone,
    );
    let vote_code = m.i32(120);
    let vote_kind = m.i8(1);
    let vote = declare(
        &mut m,
        "dx.op.waveActiveBit.i32",
        i32t,
        &[vote_code, zero, vote_kind],
        Attr::NoUnwind,
    );
    let seed_value = if nested {
        m.bin(seed, Bin::Add, zero, one)
    } else {
        one
    };
    let owner = m.bin(entry, Bin::Add, max_bits, seed_value);
    let masked = m.select(entry, true_, owner, zero);
    m.call(entry, vote, vec![vote_code, masked, vote_kind]);
    let masked = m.select(entry, true_, owner, zero);
    let reduction = m.call(entry, vote, vec![vote_code, masked, vote_kind]);
    let no_bits = m.cmp(entry, pred::EQ, reduction, zero);
    m.terminate(entry, Term::CondBr(no_bits, empty, front));
    m.terminate(empty, Term::Br(exit));
    m.terminate(front, Term::Br(head));
    let counter = m.phi(head, i32t);
    let payload = m.phi(head, i32t);
    let remaining = m.phi(head, i32t);
    let bit_broadcast = m.call(head, first, vec![first_code, remaining]);
    let low = m.call(head, ctz, vec![ctz_code, bit_broadcast]);
    let lo1 = m.bin(head, Bin::And, low, max_bits);
    let lo2 = m.bin(head, Bin::And, lo1, max_bits);
    let flag = m.bin(head, Bin::Shl, one, lo2);
    let belongs = m.bin(head, Bin::And, flag, owner);
    let owner_test = m.cmp(head, pred::NE, zero, belongs);
    m.terminate(head, Term::CondBr(owner_test, start, skip));
    m.terminate(skip, Term::Br(join));

    let (added, record_broadcast, words_limit) = if nested {
        let word = m.phi(word_head, i32t);
        let watchdog_counter = m.phi(word_head, i32t);
        m.terminate(root, Term::Br(seed));
        m.terminate(seed, Term::Br(word_head));
        m.terminate(word_head, Term::Br(entry));
        let handle_type = m.named_struct("dx.types.Handle", vec![i32t]);
        let make_code = m.i32(218);
        let make = declare(
            &mut m,
            "dx.op.createHandleFromHeap",
            handle_type,
            &[make_code, one, false_, false_],
            Attr::ReadNone,
        );
        let handle = m.call(root, make, vec![make_code, one, false_, false_]);
        let prop_type = m.named_struct("dx.types.ResourceProperties", vec![i32t, i32t]);
        let raw_kind = m.i32(11);
        let props = m.aggregate(prop_type, &[raw_kind, zero]);
        let annot_code = m.i32(216);
        let annotate = declare(
            &mut m,
            "dx.op.annotateHandle",
            handle_type,
            &[annot_code, handle, props],
            Attr::ReadNone,
        );
        let handle = m.call(root, annotate, vec![annot_code, handle, props]);
        let offset = m.bin(start, Bin::Add, word, low);
        let field = m.undef(i32t);
        let read_code = m.i32(139);
        let alignment = m.i32(4);
        let read_type = m.named_struct("dx.types.ResRet.f32", vec![f32t, f32t, f32t, f32t, i32t]);
        let args = [read_code, handle, offset, field, vote_kind, alignment];
        let read = declare(
            &mut m,
            "dx.op.rawBufferLoad.f32",
            read_type,
            &args,
            Attr::ReadOnly,
        );
        let load = m.call(start, read, args.to_vec());
        let word_data = m.extract(start, load, 0);
        let bits = m.cast(start, Cast::Bitcast, word_data, i32t);
        let first_record = m.call(start, first, vec![first_code, bits]);
        let word_step = m.bin(exit, Bin::Add, word, one);
        let watchdog_step = m.bin(exit, Bin::Add, watchdog_counter, one);
        let eight = m.i32(8);
        let words_limit = m.cmp(exit, pred::EQ, word_step, eight);
        let cap = m.cmp(exit, pred::IUGE, watchdog_step, watchdog);
        let leave_words = m.bin(exit, Bin::Or, words_limit, cap);
        m.terminate(exit, Term::CondBr(leave_words, done, word_head));
        m.set_phi(word, vec![(zero, seed), (word_step, exit)]);
        m.set_phi(watchdog_counter, vec![(zero, seed), (watchdog_step, exit)]);
        (first_record, Some(first_record), Some(words_limit))
    } else {
        m.terminate(exit, Term::Br(done));
        (low, None, None)
    };
    let update = m.bin(start, Bin::Add, payload, added);
    m.terminate(start, Term::Br(join));
    let carried = m.phi(join, i32t);
    m.set_phi(carried, vec![(payload, skip), (update, start)]);
    let cleared = m.bin(join, Bin::Xor, bit_broadcast, flag);
    let last = m.cmp(join, pred::EQ, bit_broadcast, flag);
    let step = m.bin(back, Bin::Add, counter, one);
    if combined {
        let cap = m.cmp(back, pred::IUGE, step, watchdog);
        let stop = m.bin(back, Bin::Or, last, cap);
        m.terminate(join, Term::CondBr(stop, leave, head));
    } else {
        let cap = m.cmp(back, pred::IULT, step, watchdog);
        let escape = m.new_block();
        m.terminate(join, Term::CondBr(last, leave, back));
        m.terminate(back, Term::CondBr(cap, head, escape));
        m.terminate(escape, Term::Ret);
    }
    m.terminate(leave, Term::Br(exit));
    m.set_phi(counter, vec![(zero, front), (step, back)]);
    m.set_phi(payload, vec![(zero, front), (carried, back)]);
    m.set_phi(remaining, vec![(reduction, front), (cleared, back)]);
    let result = m.phi(exit, i32t);
    m.set_phi(result, vec![(zero, empty), (carried, leave)]);
    let destination = m.global("out", i32t, 3);
    m.store(done, destination, result);
    m.terminate(done, Term::Ret);
    assert_eq!(m.type_of(owner_test), i1t);
    Fixture {
        module: m,
        reduction,
        bit_broadcast,
        record_broadcast,
        words_limit,
        owner_test,
        owner,
    }
}

fn operation(m: &mut Module, v: V) -> &mut Op {
    let V::Inst(id) = v else { unreachable!() };
    &mut m.insts[id as usize].op
}

#[test]
fn lane_local_mask_requires_ownership_and_accepts_both_latches() {
    for combined in [false, true] {
        let mut f = fixture(false, combined);
        f.module.apply_mask_traversal(true, false);
        assert!(matches!(
            operation(&mut f.module, f.reduction),
            Op::Bin(Bin::Or, ..)
        ));
        assert!(matches!(
            operation(&mut f.module, f.bit_broadcast),
            Op::Bin(Bin::Or, ..)
        ));
        let mut bad = fixture(false, combined);
        if let Op::Cmp(pred, ..) = operation(&mut bad.module, bad.owner_test) {
            *pred = super::pred::EQ;
        }
        bad.module.apply_mask_traversal(true, false);
        assert!(matches!(
            operation(&mut bad.module, bad.reduction),
            Op::Call(..)
        ));
    }
}

#[test]
fn nested_broadcasts_and_traversal_change_together_or_fall_back() {
    for mutate in [None, Some("lane dependency"), Some("word bound")] {
        let mut f = fixture(true, true);
        let record = f.record_broadcast.unwrap();
        match mutate {
            Some("lane dependency") => {
                if let Op::Call(_, args) = operation(&mut f.module, record) {
                    args[1] = f.owner;
                }
            }
            Some("word bound") => {
                let one = f.module.i32(1);
                if let Op::Cmp(_, _, stop) = operation(&mut f.module, f.words_limit.unwrap()) {
                    *stop = one;
                }
            }
            _ => {}
        }
        f.module.apply_mask_traversal(true, false);
        assert!(matches!(
            operation(&mut f.module, f.reduction),
            Op::Call(..)
        ));
        f.module.apply_mask_traversal(false, true);
        for v in [f.reduction, f.bit_broadcast, record] {
            assert_eq!(
                matches!(operation(&mut f.module, v), Op::Bin(Bin::Or, ..)),
                mutate.is_none()
            );
        }
    }
}
