#pragma once
// Optional key 42 with the value omitted when key == -1.
// Model the exact shape of the separately archived v3 descriptor.
static MTL4ComputePipelineDescriptor *fourDescriptor(id<MTLLibrary> lib,int key,MTLSize shape) {
    MTL4LibraryFunctionDescriptor *f=[MTL4LibraryFunctionDescriptor new];
    f.library=lib;f.name=lib.functionNames.firstObject;
    MTLFunctionConstantValues *values=[MTLFunctionConstantValues new];
    if(key>=0){
        uint32_t x=(uint32_t)key;
        [values setConstantValue:&x type:MTLDataTypeUInt atIndex:42];
    }
    MTL4SpecializedFunctionDescriptor *spec=[MTL4SpecializedFunctionDescriptor new];
    spec.functionDescriptor=f;spec.constantValues=values;
    MTL4ComputePipelineDescriptor *d=[MTL4ComputePipelineDescriptor new];
    d.computeFunctionDescriptor=spec;
    if(shape.width){
        d.requiredThreadsPerThreadgroup=shape;
        d.maxTotalThreadsPerThreadgroup=shape.width*shape.height*shape.depth;
    }
    return d;
}
