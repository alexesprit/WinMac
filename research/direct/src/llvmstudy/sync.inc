    // The adapter explicitly takes responsibility for synchronization.
    // This checks transport of the source barrier sequence, not convergence.
    if (F.hasFnAttribute("winmac.explicit-sync")) {
      auto Requested = F.getFnAttribute("winmac.explicit-sync").getValueAsString().str();
      F.removeFnAttr("winmac.explicit-sync");
      Changed = true;
      std::string Sequence;
      bool Known = M.getNamedMetadata("air.kernel") != nullptr;
      for (auto &BB : F)
        for (auto &I : BB) {
          auto *C = dyn_cast<CallInst>(&I);
          if (!C)
            continue;
          auto *Callee = C->getCalledFunction();
          if (!Callee || !Callee->isDeclaration()) {
            Known = false;
            continue;
          }
          auto Name = Callee->getName();
          auto is = [&](unsigned K, uint64_t V) {
            if (K >= C->arg_size())
              return false;
            auto *Arg = dyn_cast<ConstantInt>(C->getArgOperand(K));
            return Arg && Arg->getType()->isIntegerTy(32) && Arg->equalsInt(V);
          };
          if (Name == kBarrier) {
            if (C->arg_size() != 2 || !is(1,1) || !(is(0,2) || is(0,0)))
              Known = false;
            else
              Sequence += is(0,2) ? 'T' : 'W';
          } else if (Name == "air.atomic.fence") {
            if (C->arg_size() != 3 || !is(0,7) || !is(1,4) || !is(2,3))
              Known = false;
            else
              Sequence += 'F';
          } else if (Name != "air.fence_texture_buffer_1d" &&
                     (Name.contains("barrier") || Name.contains(".fence")))
            Known = false;
        }
      if (Known && !Sequence.empty() && Requested == Sequence) {
        errs() << "Study explicit synchronization " << Sequence.size() << "\n";
        continue;
      }
      errs() << "Study sync mismatch, retaining inference. Sequence " << Sequence
             << " known " << Known << "\n";
    }
