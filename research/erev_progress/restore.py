"""Restore verified originals into a new directory. Existing data is never replaced."""
import argparse
import gzip
from pathlib import Path
import shutil
import tempfile
import audit


def restore(cid, out):
    state = audit.read(audit.CURRENT)
    item = next((a for a in state["accepted"] if a["id"]==cid),None)
    audit.require(item is not None, "case not in the validated ledger")
    audit.require(not out.exists(),"output already exists")
    folder = audit.ROOT/item["directory"]
    src = folder/"RECEIVED_MANIFEST.json"
    audit.require(audit.digest(src)==item["evidence_sha256"][src.name],"changed manifest")
    data = audit.read(src)
    audit.require(set(data)==audit.ROLES,"missing components")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        for role,rec in data.items():
            name = rec["uploaded_name"]
            audit.require(name==Path(name).name and "/" not in name and chr(92) not in name and ":" not in name and name.lower().endswith(".csv"),"unsafe name")
            compressed = audit.HERE/"raw"/cid/(role+".csv.gz")
            audit.require(audit.digest(compressed)==item["raw_gzip"][role],"wrong compressed bytes")
            f=Path(tmp)/name
            with gzip.open(compressed,"rb") as inp, f.open("xb") as op:
                shutil.copyfileobj(inp,op)
            audit.require(audit.digest(f)==rec["sha256"] and f.stat().st_size==rec["bytes"],"wrong source bytes")
        out.mkdir()
        for f in Path(tmp).iterdir():
            with f.open("rb") as inp,(out/f.name).open("xb") as op:
                shutil.copyfileobj(inp,op)
        for r in data.values():
            audit.require(audit.digest(out/r["uploaded_name"])==r["sha256"],"final restore mismatch")
    print(cid,"7/7 restored",out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case")
    p.add_argument("directory",type=Path)
    a=p.parse_args()
    restore(a.case,a.directory)
