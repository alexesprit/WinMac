          if (Ty == Arg.getType() && Arg.getArgNo() == 0 &&
              F.getMetadata("air.argbuf.member_as") &&
              Ty->getPointerAddressSpace() == 2) {
            // The outer argument gets its struct via PTM. A type-only request
            // for an AS2 field must name the inner element, never AS2 itself.
            Type *Leaf = nullptr;
            for (auto &BB : F)
              for (auto &I : BB)
                if (auto *L = dyn_cast<LoadInst>(&I))
                  if (L->getType() == Ty && L->getPointerAddressSpace() == 2) {
                    auto *T = PTM.get(L);
                    if (!T || !(T->isIntegerTy() || T->isFloatingPointTy()) ||
                        (Leaf && Leaf != T))
                      report_fatal_error("study requires uniform scalar AS2 leaves");
                    Leaf = T;
                  }
            if (!Leaf)
              report_fatal_error("study could not resolve AS2 leaf");
            inferredPointee[Arg.getType()] = Leaf;
          } else {
            inferredPointee[Arg.getType()] = Ty;
          }
