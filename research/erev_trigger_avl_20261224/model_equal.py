"""Compare the kernel input that CRUISE M actually executed (input/model.asix) with the input of the V8 source job.
Ignored: export date, random element ids, display-only MFD Thermal ports, the relative path to the same FMU file, and the wheel request function itself."""
import re
def norm(p):
    s=p.read_text(encoding='utf8',errors='replace')
    s=re.sub(r'\s*<port reference_id="[0-9a-f]+">(?:(?!</port>).)*?MFD Thermal.*?</port>','',s,flags=re.S)
    ids={};s=re.sub(r'[0-9a-f]{32}',lambda m:ids.setdefault(m[0],f'ID{len(ids)}'),s)
    s=re.sub(r'<modification_date[^>]*>','',s);s=re.sub(r'v="[./]*(?:EREV_V8_20261223/)?(EREV_Request26_MS12000\.fmu)"',r'v="\1"',s)
    return re.sub(r'(<main_code t="string" v=")[^"]*s1_wheel[^"]*"',r'\1CODE"',s)
def equal(a,b):return norm(a)==norm(b)
