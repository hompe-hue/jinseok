"""Offline S1 evaluation and comparison. Does not start a solver or write to GitHub."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
LOCK = {"S1_CHECKS.json":"02b2deaa08786a13e393831e9137b5c8751deb4a141dc0007db93434a9a71f3f",
        "S0_RESULT.json":"ae6dfdf31cdea3de65d725396afa6173a64f8d62e99bdd81cbe00ad2afebd3b5",
        "S2_RESULT.json":"a06327115cc58d7e4f046fa230300ef46fde5cd76b7036d801decddfee06897d",
        "S1_SOURCE.json":"1979f385436fbde3749609706aa2d2b5e83f334a2ee49c9b6af89c542fc76953",
        "collect_s1.py":"bb012a3544c64c95e2605d89fe9f84fd6c44cbaaa42d9baba13053901d835109"}
METRICS = {"generation_kW":"kW","battery_discharge_kW":"kW","load_kW":"kW",
           "actual_speed_kmh":"km/h","SOC_pct":"%","wheel_actual_kW":"kW","DC_residual_kW":"kW"}


def check(flag, msg):
    if not flag:
        raise ValueError(msg)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(512*1024),b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf-8")


def preflight():
    for file, expected in LOCK.items():
        check(sha(ROOT/file)==expected,"Expected issued file: "+file)
    spec=importlib.util.spec_from_file_location("collector",ROOT/"collect_s1.py")
    c=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    c.check_sources()
    check(hasattr(np,"trapezoid"),"NumPy 2 or newer required for the frozen evaluator")
    import scipy.interpolate, scipy.integrate
    return c


def stats(d, result):
    t = d.time_s.to_numpy()
    check(len(t)==72001 and np.max(abs(t-np.arange(len(t))/100))<=1e-8,"invalid trace grid")
    rows=[]
    for window,lo,hi in (("approach",0,120),("sustained",120,720),("whole",0,720)):
        m=(t>=lo)&(t<=hi)
        axis=t[m]
        for channel,unit in METRICS.items():
            x=d.loc[m,channel].to_numpy()
            check(np.all(np.isfinite(x)),channel)
            rows.append([window,lo,hi,len(x),channel,unit,x.mean(),x.std(ddof=1),
                         np.trapezoid(x,axis)/(hi-lo),x.min(),x.max()])
        for field,col in (("generator_terminal_kWh","generation_kW"),("load_terminal_kWh","load_kW"),
                          ("battery_terminal_kWh","battery_discharge_kW")):
            calc=np.trapezoid(d.loc[m,col].to_numpy(),axis)/3600
            check(abs(calc-result["phase_energy"][window][field])<1e-7,"energy inconsistency "+field)
    return pd.DataFrame(rows,columns="window start_s end_s n channel unit sample_mean sample_SD_ddof1 time_weighted_mean min max".split())


def windows(d, g):
    t=d.time_s.to_numpy()
    pg=d.generation_kW.to_numpy()
    req=d.request_ON.to_numpy()
    check(np.array_equal(g["Time"],t) and np.array_equal(g["Request ON"],req),"generator time or request mismatch")
    def first(mask):
        match=np.flatnonzero(mask)
        return float(t[match[0]]) if len(match) else None
    edges=np.diff(np.r_[False,req>0.5,False].astype(int))
    spans=[]
    for i,end in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)):
        a=np.arange(len(t))
        m=(a>=i)&(a<end)
        full=first(m&(pg>25.99))
        spans.append(dict(request_on_s=float(t[i]),first_off_sample_s=float(t[end]) if end<len(t) else None,
                          on_at_end=bool(end==len(t)),first_over_10_W_s=first(m&(pg>.01)),first_over_25_99_kW_s=full,
                          max_kW=float(pg[m].max()),observed_rise_to_25_99_s=None if full is None else float(full-t[i]),
                          triggers_at_first_sample={k:float(g[k].iloc[i]) for k in ("SOC Request","Power Request","Prelimit Wheel Request W") if k in g}))
    return dict(request_intervals=spans,observed_start_count=float(g["Start Count"].max()),
                protection_initial=float(g["Protection Active"].iloc[0]),
                protection_after_initialization_max=float(g["Protection Active"].iloc[1:].max()),
                scope="Observed 10 ms samples. A request may be shorter than the ramp. No prescribed number of starts.")


def table(results):
    rows=[]
    for r in results:
        m=r["mission_outcome"]
        e=r["phase_energy"]["whole"]
        rows.append({"strategy":r["strategy"],"start_SOC_pct":r["initial_end_SOC_pct"][0],
                 "end_SOC_pct":r["initial_end_SOC_pct"][1],"starts":r["starts"],**e,
                 "OCV_draw_kWh":r["OCV_draw_kWh"],"I2R_kWh":r["I2R_kWh"],
                 "SOC5_first_s":m["SOC5_reference_time_s"],"SOC5_reserve":m["SOC_reserve5_satisfied_entire_main"],
                 "speed_event":m["persistent_speed_failure_atleast2kmh_1s"] is not None,
                 "wheel_event":m["goal_reference_wheel_shortfall_over1kW_0p1s"] is not None,
                 "DC_event":m["qualified_DC_infeasibility_over1kW_0p1s"] is not None,
                 "DC_coverage":m["qualified_DC_main_coverage_fraction"],"max_DC_error_W":r["maximum_DC_residual_kW"]*1000})
    out=pd.DataFrame(rows)
    b=out.loc[out.strategy=="S0"].iloc[0]
    out["extra_storage_vs_S0_kWh"]=b.OCV_draw_kWh-out.OCV_draw_kWh
    out["extra_generation_vs_S0_kWh"]=out.generator_terminal_kWh-b.generator_terminal_kWh
    out["end_SOC_difference_vs_S0_pp"]=out.end_SOC_pct-b.end_SOC_pct
    return out


def review(job, collector):
    before=set(job.glob("S1_capture_*.zip"))
    audit=collector.collect(job,evaluate=True)
    created=set(job.glob("S1_capture_*.zip"))-before
    check(len(created)==1,"check the existing capture ZIPs, do not repeat the simulation")
    archive=created.pop()
    check(audit.get("evaluation_exit")==0 and audit["numerical_status"]=="VALID_RESEARCH_CASE",
          "source data or evaluator needs review. Inspect CAPTURE.json and evaluation.log. No rerun.")
    baseline=[json.loads((ROOT/(s+"_RESULT.json")).read_text(encoding="utf-8")) for s in ("S0","S2")]
    target=job/("analysis_"+sha(archive)[:12])
    with ZipFile(archive) as z, tempfile.TemporaryDirectory(dir=job) as tmp:
        p=Path(tmp)
        res=z.read("evaluation/RESULT.json")
        r=json.loads(res)
        check(r["strategy"]=="S1" and r["status"]=="VALID_RESEARCH_CASE" and
              sorted(r["integrity_checks"])==json.loads((ROOT/"S1_CHECKS.json").read_text()) and all(v is True for v in r["integrity_checks"].values()),"check S1 integrity")
        check(not any(r["input_sha256"]==b["input_sha256"] for b in baseline),"reused case")
        check(set(audit["components"])==set(r["input_sha256"])==set(collector.LABELS),"source count")
        manifest={}
        for role,c in audit["components"].items():
            original=job/c["original"]
            check(sha(original)==r["input_sha256"][role]==c["sha256"],"original changed "+role)
            manifest[role]={"uploaded_name":original.name,"sha256":c["sha256"],"bytes":original.stat().st_size}
        d=pd.read_csv(z.open("evaluation/ALIGNED_TRACE.csv"))
        g=pd.read_csv(z.open("exports/Generator.csv"),skiprows=[1])
        g.columns=[c.removeprefix("In/").removesuffix(" (Generator Monitor)") for c in g.columns]
        report=windows(d,g)
        log=audit["log"]
        snapshots=sorted(x for x in (job/"snapshot").glob("*") if x.is_file() and x.suffix.lower() in (".proj",".efm"))
        project_hashes=[sha(x) for x in snapshots if x.suffix.lower()==".proj"]
        observed=project_hashes[0] if len(project_hashes)==1 else ("NOT_SUPPLIED" if not project_hashes else "REVIEW_MULTIPLE")
        report.update(current_Job_Log=log["status"],executed_saved_project_hash=observed,
                      snapshot_hashes=[{"extension":x.suffix.lower(),"sha256":sha(x)} for x in snapshots],
                      log_markers=log,capture_sha256=sha(archive),
                      same_job_evidence="Check UI job ID and start time against this log. Hash agreement alone is insufficient.")
        (p/"RESULT.json").write_bytes(res)
        write_json(p/"RECEIVED_MANIFEST.json",manifest)
        write_json(p/"SOURCE_RESPONSE_REVIEW.json",report)
        stats(d,r).to_csv(p/"WINDOW_STATISTICS.csv",index=False)
        comparison=table([baseline[0],r,baseline[1]])
        comparison.to_csv(p/"S0_S1_S2.csv",index=False)
        x=comparison.loc[comparison.strategy=="S1"].iloc[0]
        fields=r["mission_outcome"]
        yi=lambda v:"미확인" if v is None else ("충족" if v else "미충족")
        def observed(name):
            val=fields[name]
            return "해당 판정 구간에서 관측되지 않음" if val is None else f"{val['first_time_s']:.2f}초 시작, {val['duration_s']:.2f}초 지속"
        notes=["# S1 결과 검토 초안", "",
               "기존 판정기 통과 후 자동 산출한 값입니다. 동일 Job 확인, 경고 검토, 제어 응답 해석과 원격 보존 확인 전에는 완료로 집계하지 않습니다.","",
               f"- 종료 SOC {x.end_SOC_pct:.4f}% · 예비량 5% {yi(x.SOC5_reserve)} · 종합 목표 {yi(r['mission_goal_all_satisfied'])}",
               f"- 실제 기동 {x.starts:.0f}회 · 발전 {x.generator_terminal_kWh:.5f} kWh · 배터리 방전 {x.battery_terminal_kWh:.5f} kWh · 부하 {x.load_terminal_kWh:.5f} kWh",
               f"- S0 대비 발전량 {x.extra_generation_vs_S0_kWh:+.5f} kWh · OCV 저장량 {x.extra_storage_vs_S0_kWh:+.5f} kWh · 종료 SOC {x.end_SOC_difference_vs_S0_pp:+.4f}%p",
               f"- 최대 DC 수지 잔차 {x.max_DC_error_W:.6g} W · 요구 전력 판정 가능 비율 {100*x.DC_coverage:.2f}%",
               "- 지속 차속 미달 "+observed("persistent_speed_failure_atleast2kmh_1s"),
               "- 휠 출력 부족 "+observed("goal_reference_wheel_shortfall_over1kW_0p1s"),
               "- 적격 구간의 DC 공급 부족 "+observed("qualified_DC_infeasibility_over1kW_0p1s"),
               f"- 지령 구간 {len(report['request_intervals'])}개 · 초기화 이후 보호 최댓값 {report['protection_after_initialization_max']:g} · 로그 {log['status']}","",
               "구간별 평균과 표본 표준편차는 주행 중 시간 변동입니다. 예비 SOC와 실제 속도 미달은 분리합니다. 종료 에너지가 다른 전략의 연료 절감 순위는 산출하지 않습니다. 원시 CSV와 평가 로그는 이 폴더와 짝을 이루는 S1_capture ZIP에 보존했습니다.",""]
        (p/"DRAFT_KO.md").write_text("\n".join(notes),encoding="utf-8")
        (p/"SHA256SUMS.txt").write_text("".join(sha(q)+"  "+q.name+"\n" for q in sorted(p.iterdir())),encoding="utf-8")
        check(not target.exists(),"analysis already exists")
        shutil.copytree(p,target)
        check(all(sha(q)==sha(target/q.name) for q in p.iterdir()),"analysis copy mismatch")
    print("REVIEW ONLY, not counted:",target)
    print("Review log and job provenance:",log["status"],"stop-time warning:",log.get("stop_time_warning"))
    return target


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",nargs="?",type=Path)
    args=p.parse_args()
    try:
        c=preflight()
        if args.job is None:
            print("S1 files and analysis environment verified. No solver started.")
        else:
            review(args.job.resolve(strict=True),c)
    except (ValueError,KeyError,OSError,ImportError,csv.Error) as err:
        sys.exit("REVIEW: "+str(err))
