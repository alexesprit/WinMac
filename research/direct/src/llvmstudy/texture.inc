    // Restore nominal Metal resource pointees at known AIR intrinsic operands.
    // Reject ambiguous erased function signatures and shared resource values.
    DenseMap<Value *, Type *> Handles;
    DenseMap<FunctionType *, std::pair<Type *, Type *>> Signatures;
    for (auto &F : M) {
      StringRef Name = F.getName();
      if (!F.isDeclaration() || !Name.starts_with("air."))
        continue;
      StringRef Stem = Name.drop_front(4).split('.').first;
      auto Pos = Stem.find("_texture_");
      if (Pos == StringRef::npos)
        Pos = Stem.find("_depth_");
      if (Pos == StringRef::npos || F.arg_empty() || !F.getArg(0)->getType()->isPointerTy())
        continue;
      StringRef Key = Stem.drop_front(Pos);
      Key.consume_back("_grad");
      if (Key != "_texture_buffer_1d" && Key != "_texture_2d" &&
          Key != "_texture_2d_array" && Key != "_texture_cube" &&
          Key != "_texture_3d" && Key != "_depth_2d" && Key != "_depth_2d_array")
        report_fatal_error("unknown study resource");
      auto nominal = [&](StringRef S) -> Type * {
        auto *T = StructType::getTypeByName(M.getContext(), S);
        if (T && !T->isOpaque())
          report_fatal_error("nonopaque study resource");
        return T ? T : StructType::create(M.getContext(), S);
      };
      Type *Texture = nominal(("struct." + Key + "_t").str());
      Type *Sampler = (Stem.starts_with("sample_") || Stem.starts_with("gather_"))
          ? nominal("struct._sampler_t") : nullptr;
      auto Sig = std::make_pair(Texture, Sampler);
      auto Ins = Signatures.try_emplace(F.getFunctionType(), Sig);
      if (!Ins.second && Ins.first->second != Sig)
        report_fatal_error("resource function signature collision");
      for (auto *U : F.users()) {
        auto *C = dyn_cast<CallInst>(U);
        if (!C || C->getCalledFunction() != &F || C->arg_size() < 1 + unsigned(!!Sampler))
          report_fatal_error("unknown study call site");
        for (unsigned I = 0; I < 1 + unsigned(!!Sampler); ++I) {
          Type *Element = I ? Sampler : Texture;
          auto *V = C->getArgOperand(I);
          if (!V->getType()->isPointerTy() || V->getType()->getPointerAddressSpace() != I+1)
            report_fatal_error("wrong study address space");
          if (Handles.count(V) && Handles.lookup(V) != Element)
            report_fatal_error("resource value collision");
          Handles[V] = Element;
          PTM.set(V, Element);
        }
      }
    }
