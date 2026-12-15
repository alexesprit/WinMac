    // In the old AIR bitstream a GEP result's type follows from its source
    // type and indices. Give each mixed view an explicit cast at the use.
    for (auto &F : M)
      for (auto &B : F)
        for (auto &I : B)
          if (auto *G = dyn_cast<GetElementPtrInst>(&I))
            PTM.set(G, G->getResultElementType());
    unsigned CastCounts[3] = {};
    for (auto &F : M)
      for (auto &B : F)
        for (auto &I : B) {
          auto view = [&](unsigned Op, Type *Want, unsigned Kind) {
            Value *V = I.getOperand(Op);
            Type *Have = PTM.get(V);
            if (auto *G = dyn_cast<GlobalVariable>(V))
              Have = G->getValueType();
            else if (auto *A = dyn_cast<AllocaInst>(V))
              Have = A->getAllocatedType();
            if (Have == Want)
              return;
            if (!Want || Want->isPointerTy() || !V->getType()->isPointerTy())
              report_fatal_error("unresolved memory view");
            auto *Cast = new BitCastInst(V, V->getType(), "view", &I);
            I.setOperand(Op, Cast);
            PTM.set(Cast, Want);
            ++CastCounts[Kind];
          };
          if (auto *G = dyn_cast<GetElementPtrInst>(&I))
            view(0, G->getSourceElementType(), 0);
          else if (auto *L = dyn_cast<LoadInst>(&I)) {
            if (!L->getType()->isPointerTy())
              view(0, L->getType(), 1);
          } else if (auto *S = dyn_cast<StoreInst>(&I))
            view(1, S->getValueOperand()->getType(), 2);
        }
    errs() << "Study views GEP " << CastCounts[0] << " load " << CastCounts[1]
           << " store " << CastCounts[2] << "\n";
