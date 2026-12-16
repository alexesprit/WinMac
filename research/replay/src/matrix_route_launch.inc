   int u=scaleFor(v,h);
   MTLSize expanded=MTLSizeMake(u,u*y,1);
   MTLSize threads=MTLSizeMake(w,w,1);
   if(use_guard){
       struct admission copy=proof[j];
       if(!strcmp(names[v],"sgf08"))prepare_proof(h,j,&copy);
       int test=probe_code(names[v],j);
       if(test==1)copy.entries[0].view^=1;
       else if(test==2)copy.flags[0]^=256;
       else copy.test=test;
       NSUInteger offset=16*j;
       if(extra)[e memoryBarrierWithScope:MTLBarrierScopeBuffers|MTLBarrierScopeTextures];
       [e setBuffer:routes offset:offset atIndex:3];
       [e setBytes:&copy length:sizeof(copy) atIndex:4];
       [e dispatchThreadgroups:expanded threadsPerThreadgroup:shapeFor(v,h)];
       // ORIGINAL_INDIRECT_AND_FENCE
   }else [e dispatchThreadgroups:expanded threadsPerThreadgroup:shapeFor(v,h)];
