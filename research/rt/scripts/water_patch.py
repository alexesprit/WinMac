"""A private extension to resource tracking for descriptor data."""
from water_emit import *
def apply(tree):
    f=tree/resource
    needle='    Ok(out)\n}\n\n/// A dword after copy propagation.'
    edit(f,needle,(rt/'water_select.inc').read_text()+needle)
    mark="impl<'a> Tracer<'a> {"
    edit(f,mark,mark+'\n'+(root/'msc/src/inner_retry.inc').read_text()+(rt/'water_proof.inc').read_text().rstrip())
