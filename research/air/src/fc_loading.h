#pragma once
// Only the one-key ABI created by fc_edit.py. A missing value is represented
// by an empty values object, never by passing the unspecialized function.
static void verifyLayout(id<MTLLibrary> lib) {
    check(lib!=nil && lib.functionNames.count==1,@"library");
    id<MTLFunction> f=[lib newFunctionWithName:lib.functionNames.firstObject];
    MTLFunctionConstant *k=f.functionConstantsDictionary[@"layoutBits"];
    fprintf(stderr,"layout %lu %lu %lu %u\n",(unsigned long)f.functionConstantsDictionary.count,
            (unsigned long)k.index,(unsigned long)k.type,k.required);
    check(f && f.functionConstantsDictionary.count==1 && k && k.index==42 &&
          k.type==MTLDataTypeUInt && !k.required,@"layoutBits is missing or has the wrong signature");
}
static id<MTLFunction> withLayout(id<MTLLibrary> lib,int64_t index) {
    check(index>=-1 && index<=UINT32_MAX,@"layout index");
    MTLFunctionConstantValues *options=[MTLFunctionConstantValues new];
    if(index>=0){
        uint32_t key=(uint32_t)index;
        [options setConstantValue:&key type:MTLDataTypeUInt atIndex:42];
    }
    NSError *problem=nil;
    id<MTLFunction> f=[lib newFunctionWithName:lib.functionNames.firstObject constantValues:options error:&problem];
    check(f!=nil,problem.description);
    return f;
}
