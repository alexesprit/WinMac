    // Keep the type of a descriptor slot separate from its loaded handle.
    // TypedPointerType is a serialization key only. Never put it in IR.
    for (auto &F : M)
      for (auto &B : F)
        for (auto &I : B)
          if (auto *L = dyn_cast<LoadInst>(&I))
            if (L->getType()->isPointerTy()) {
              auto *P = L->getPointerOperand();
              Type *T = PTM.get(L);
              if (!T)
                T = PointeeTypeMap::inferFromUsage(L);
              if (!T || T->isPointerTy())
                report_fatal_error("unresolved study handle type");
              PTM.set(L, T);
              if (!isa<BitCastInst>(P) || !P->hasOneUse()) {
                P = new BitCastInst(P, P->getType(), "slot", L);
                L->setOperand(0, P);
              }
              PTM.set(P, TypedPointerType::get(T, L->getType()->getPointerAddressSpace()));
            }
