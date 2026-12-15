      if (!Ins.second && Ins.first->second != Sig) {
        // LLVM's opaque pointer interning folds 2D and 3D query signatures.
        // This side key is consulted only when emitting function/call records.
        auto *FT = F.getFunctionType();
        SmallVector<Type *, 12> Params(FT->params());
        Params[0] = TypedPointerType::get(Texture, 1);
        if (Sampler)
          Params[1] = TypedPointerType::get(Sampler, 2);
        PTM.set(&F, FunctionType::get(FT->getReturnType(), Params, FT->isVarArg()));
        errs() << "Study distinct prototype " << Name << "\n";
      }
