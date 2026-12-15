"""Environment shared by the isolated offline follow-up probes."""
import os


def offline_environment(converter):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("WINMAC_", "MTL_", "STUDY_"))}
    env.update(WINMAC_MSC_LIB=str(converter), WINMAC_METAL_NO_CACHE="1")
    return env
