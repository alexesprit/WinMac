  for (auto &F : M)
    for (auto &Arg : F.args()) {
      auto *PT = Arg.getType();
      if (!PT->isPointerTy() || inferredPointee.count(PT))
        continue;
      auto *Inferred = PointeeTypeMap::inferFromUsage(&Arg);
      auto *Outer = dyn_cast_or_null<StructType>(PTM.get(&Arg));
      bool Nested = false;
      if (Arg.getArgNo() == 0 && PT->getPointerAddressSpace() == 2 &&
          F.getMetadata("air.argbuf.member_as") && Outer && !Outer->isOpaque())
        for (auto *Field : Outer->elements())
          Nested |= Field == PT;
      if (!Nested) {
        if (Inferred == PT)
          report_fatal_error("unsupported recursive type default");
        if (Inferred)
          inferredPointee[PT] = Inferred;
        continue;
      }
      // After a descriptor cast, the inferred type can be the enclosing
      // struct. Either that or AS2 alone would recurse during enumeration.
      Type *Leaf = nullptr;
      for (auto &BB : F)
        for (auto &I : BB)
          if (auto *L = dyn_cast<LoadInst>(&I))
            if (L->getType() == PT && L->getPointerAddressSpace() == 2) {
              auto *T = PTM.get(L);
              if (!T || !(T->isIntegerTy() || T->isFloatingPointTy()) ||
                  (Leaf && Leaf != T))
                report_fatal_error("study requires uniform scalar AS2 leaves");
              Leaf = T;
            }
      if (!Leaf)
        report_fatal_error("study could not resolve AS2 leaf");
      inferredPointee[PT] = Leaf;
    }
