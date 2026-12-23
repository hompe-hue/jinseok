"""Build a proposed evidence change set for the desktop operator. No network or solver."""
import argparse
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import ZipFile


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for data in iter(lambda:f.read(524288), b""):
            h.update(data)
    return h.hexdigest()


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p,d):
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def validate_next(ledger,r):
    n=ledger["next"]
    check(n is not None and n["id"].endswith("_"+r["strategy"]),"wrong active case")
    check(re.fullmatch(r"[a-zA-Z0-9_.-]+_S[0-4]",n["id"]),"bad case ID")
    ids=[c["id"] for c in ledger["accepted"]]
    check(n["id"] not in ids and len(ids)==len(set(ids)) and len(ids)<ledger["total"],"already counted")
    check(r["status"]=="VALID_RESEARCH_CASE" and r["integrity_checks"] and all(v is True for v in r["integrity_checks"].values()),"failed integrity")
    return n,ids


def stage(analysis,ledger_path,day):
    ledger=load(ledger_path)
    r=load(analysis/"RESULT.json")
    n,ids=validate_next(ledger,r)
    tag=day.strftime("%Y%m%d")
    case=n["id"]
    strategy=r["strategy"]
    check(strategy=="S1" and case=="120kmh_4pct_600s_S1","use the corresponding approved package")
    check(n["protocol_sha256"]=="8254b548239aa87125db35a8c35c5f118709265b4574511237342aad84fc25b4","unexpected evaluator")
    check(sorted(r["integrity_checks"])==load(Path(__file__).with_name("S1_CHECKS.json")),"missing S1 constraint")
    for line in (analysis/"SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h,name=line.split("  ",1)
        check(Path(name).name==name and sha(analysis/name)==h,"analysis changed: "+name)
    manifest=load(analysis/"RECEIVED_MANIFEST.json")
    provenance=load(analysis/"SOURCE_RESPONSE_REVIEW.json")
    check(provenance["log_markers"].get("fatal") is not True,"failed job")
    check(provenance["executed_saved_project_hash"]!="REVIEW_MULTIPLE","identify the exact saved project in snapshot")
    check(len(manifest)==7 and set(manifest)==set(r["input_sha256"]),"seven source files expected")
    review=analysis/"RESULT_KO.md"
    check(review.is_file() and review.read_text(encoding="utf-8-sig").strip() and sha(review)!=sha(analysis/"DRAFT_KO.md"),"agent review of provenance, warnings and scientific interpretation is pending")
    job=analysis.parent
    cap=job/("S1_capture_"+provenance["capture_sha256"][:12]+".zip")
    check(sha(cap)==provenance["capture_sha256"],"capture changed")
    with ZipFile(cap) as z:
        check(z.testzip() is None and z.read("evaluation/RESULT.json")== (analysis/"RESULT.json").read_bytes(),"capture and result mismatch")
        audit=json.loads(z.read("CAPTURE.json"))
        check(audit["evaluation_exit"]==0 and audit["numerical_status"]==r["status"] and audit["log"]==provenance["log_markers"],"log or evaluation discrepancy")
    dest=job/("staged_"+case+"_"+tag)
    check(not dest.exists(),"check existing staging folder before continuing")
    rel="research/erev_"+strategy.lower()+"_actual_"+tag
    cp="checkpoints/EREV_"+strategy+"_ACTUAL_"+tag+".md"
    with tempfile.TemporaryDirectory(dir=job) as tmp:
        pack=Path(tmp)
        folder=pack/rel
        raw=pack/"research"/"erev_progress"/"raw"/case
        for path in (folder,raw,pack/"checkpoints"):
            path.mkdir(parents=True)
        for item in ("RESULT.json","RECEIVED_MANIFEST.json","WINDOW_STATISTICS.csv","SOURCE_RESPONSE_REVIEW.json","RESULT_KO.md","S0_S1_S2.csv"):
            shutil.copyfile(analysis/item,folder/item)
        compressed={}
        for role,v in manifest.items():
            check(role in ("BMS","Vehicle","RangeExtender","Wheel_FL","Wheel_FR","FMU_Plus","Generator"),"unknown export")
            filename=v["uploaded_name"]
            check(Path(filename).name==filename and "/" not in filename and chr(92) not in filename and ":" not in filename,"unsafe filename")
            source=job/filename
            check(sha(source)==v["sha256"]==r["input_sha256"][role]==audit["components"][role]["sha256"],"input mismatch")
            target=raw/(role+".csv.gz")
            with source.open("rb") as inp,target.open("xb") as stream:
                with gzip.GzipFile(filename="",fileobj=stream,mode="wb",mtime=0,compresslevel=4) as out:
                    shutil.copyfileobj(inp,out)
            h=hashlib.sha256()
            with gzip.open(target,"rb") as stream:
                for part in iter(lambda:stream.read(524288),b""):
                    h.update(part)
            check(h.hexdigest()==v["sha256"],"restore failed "+role)
            compressed[role]=sha(target)
        ids.append(case)
        num={"core_valid_cases":len(ids),"core_planned_cases":ledger["total"],
             "core_remaining":ledger["total"]-len(ids),"completed":ids,"next_stage":"prepare only after verified remote result commit"}
        save(folder/"RUN_COUNTS.json",num)
        (folder/"SHA256SUMS.txt").write_text("".join(sha(q)+"  "+q.name+"\n" for q in sorted(folder.iterdir())),encoding="utf-8")
        record={"id":case,"directory":rel,"checkpoint":cp,"rows":n["rows"],
                "evidence_sha256":{q.name:sha(q) for q in sorted(folder.iterdir())},
                "checks":list(r["integrity_checks"]),"raw_gzip":compressed,
                "job_log":provenance["current_Job_Log"],"saved_project":provenance["executed_saved_project_hash"],
                "issued":n,"capture_sha256":provenance["capture_sha256"]}
        ledger["accepted"].append(record)
        ledger["next"]=None
        ledger["as_of"]=day.isoformat()
        save(pack/"checkpoints"/"EREV_CURRENT.json",ledger)
        text=f"# {case} 실제 결과 검토 · {day.isoformat()}\n\n[해석과 근거](../{rel}/RESULT_KO.md) · [동결 판정](../{rel}/RESULT.json)\n\n기본 {len(ids)}/{ledger['total']}건 완료, {num['core_remaining']}건 남음. 다음 프로젝트는 이 결과의 원격 검증 후 별도 준비합니다.\n"
        (pack/cp).write_text(text,encoding="utf-8")
        shutil.copytree(pack,dest)
        check(all(sha(f)==sha(dest/f.relative_to(pack)) for f in pack.rglob("*") if f.is_file()),"copy failed")
    return dest


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("analysis",type=Path)
    cli.add_argument("current",type=Path,help="latest EREV_CURRENT.json from main")
    cli.add_argument("day",type=date.fromisoformat,help="actual checkpoint date YYYY-MM-DD")
    args=cli.parse_args()
    try:
        out=stage(args.analysis,args.current,args.day)
        print("PROPOSAL ONLY. Check main, apply to a clean checkout, audit --render, audit, commit and verify on GitHub.",out)
    except (OSError,ValueError,KeyError) as e:
        raise SystemExit("REVIEW: "+str(e))
