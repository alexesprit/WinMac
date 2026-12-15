"""Read tested fields at a known sampled-2D site, never walk a stream or infer instruction length."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Selection:
    operation:str
    sampler_rank:int
    texture_rank:int|None
    narrow:bool

def select_site(main,pc,sampler_position,*,direct_texture=False,long_sample=False):
    """Use field 4, binding 48 position from __GPU_METADATA, before doubling.

    Requires external evidence for direct live sampler arguments. Do not interpret
    heap-backed samplers as immediate ranks. The high three texture bits were
    checked only with the long sample form. Short ranks require <=16 live textures.
    """
    assert pc>=0 and not pc%2 and 0<=sampler_position<128
    w=main[pc:pc+(9 if long_sample else 8)]
    if len(w)<(9 if long_sample else 8):return None
    op=w[1]-2*sampler_position
    if w[0]&7!=7 or not 0<=op<=2 or w[2]&15!=2 or w[4]&0x62!=0x40:return None
    if long_sample and (op!=0 or not direct_texture):return None
    texture=None
    if direct_texture:
        texture=(w[6]>>3&1)|(w[5]>>3&14)
        if long_sample:texture|=w[8]<<1&112
    return Selection(('sample','compare','gather')[op],w[5]&15,texture,w[0]&15==7)
