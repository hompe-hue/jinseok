"""Check the published ledger against actual evidence. No network, no simulator."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "research/erev_progress"
CURRENT = ROOT / "checkpoints/EREV_CURRENT.json"
REPORT = CURRENT.with_suffix(".md")
ROLES = set("BMS Vehicle RangeExtender Wheel_FL Wheel_FR FMU_Plus Generator".split())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_raw(path, expected, size):
    checksum, lines, length = hashlib.sha256(), 0, 0
    with gzip.open(path, "rb") as f:
        for piece in iter(lambda: f.read(512 * 1024), b""):
            checksum.update(piece)
            length += len(piece)
            lines += piece.count(b"\n")
            last = piece[-1:]
    require(length == size and checksum.hexdigest() == expected, f"raw SHA or bytes: {path}")
    require(length > 0, "empty backup")
    return lines + int(last != b"\n") - 2


def check_case(a, previous, seen):
    cid = a["id"]
    require(re.fullmatch(r"[A-Za-z0-9_.-]+_S[0-4]", cid) and cid not in previous, "duplicate or unknown case " + cid)
    folder = ROOT / a["directory"]
    require((ROOT / a["checkpoint"]).is_file(), "checkpoint missing " + cid)
    require({"RESULT.json", "RUN_COUNTS.json", "RECEIVED_MANIFEST.json",
             "WINDOW_STATISTICS.csv", "SOURCE_RESPONSE_REVIEW.json", "RESULT_KO.md"} <= set(a["evidence_sha256"]), "missing analysis " + cid)
    for name, h in a["evidence_sha256"].items():
        require(digest(folder / name) == h, "changed analysis " + cid + " " + name)
    res, sources, count, review = [read(folder / name) for name in
        ("RESULT.json", "RECEIVED_MANIFEST.json", "RUN_COUNTS.json", "SOURCE_RESPONSE_REVIEW.json")]
    require(res["strategy"] == cid.split("_")[-1] and res["status"] == "VALID_RESEARCH_CASE", "not a valid actual case " + cid)
    checks = res["integrity_checks"]
    require(bool(checks) and set(checks) == set(a["checks"]) and all(v is True for v in checks.values()), "integrity checks " + cid)
    if cid=="120kmh_4pct_600s_S1":
        expect = HERE/"desktop"/"S1_CHECKS.json"
        require(digest(expect)=="02b2deaa08786a13e393831e9137b5c8751deb4a141dc0007db93434a9a71f3f" and sorted(checks)==read(expect), "S1 frozen checks")
        require(a["issued"]["id"]==cid and a["issued"]["protocol_sha256"]==digest(ROOT/"research/erev_s1_ready_20261207/protocol/evaluate_s1_case.py"), "S1 evaluator changed")
        require(not review["log_markers"].get("fatal") and a["capture_sha256"]==review["capture_sha256"], "S1 job or archive")
    require(count["completed"] == previous + [cid] and count["core_valid_cases"] == len(previous)+1 and
            count["core_remaining"] == 15-len(previous)-1 and count.get("core_planned_cases", count.get("core_total")) == 15, "count history " + cid)
    require(set(sources) == set(res["input_sha256"]) == set(a["raw_gzip"]) == ROLES, "not seven exports " + cid)
    fingerprint = tuple(sorted(res["input_sha256"].values()))
    require(fingerprint not in seen and len(set(fingerprint)) == 7, "duplicate export set " + cid)
    seen.add(fingerprint)
    for role, item in sources.items():
        raw = HERE / "raw" / cid / (role + ".csv.gz")
        require(digest(raw) == a["raw_gzip"][role], f"damaged archive {cid}/{role}")
        require(item["sha256"] == res["input_sha256"][role], f"manifest != evaluator {cid}/{role}")
        require(verify_raw(raw, item["sha256"], item["bytes"]) == a.get("rows", 72001), "row count " + cid)
    require(review["current_Job_Log"] == a["job_log"] and review["executed_saved_project_hash"] == a["saved_project"], "provenance mismatch " + cid)
    require(a["job_log"] not in ["FAILED", "FATAL", "WRONG_JOB"], "failed or mixed job " + cid)
    with (folder / "WINDOW_STATISTICS.csv").open(encoding="utf-8-sig", newline="") as f:
        stats = list(csv.DictReader(f))
    require(stats and all(math.isfinite(float(s["sample_mean"])) and math.isfinite(float(s["sample_SD_ddof1"]))
                          and float(s["sample_SD_ddof1"])>=0 for s in stats), "statistics " + cid)
    require({"approach", "sustained"} <= {s["window"] for s in stats}, "missing windows " + cid)
    e = res["phase_energy"]["whole"]
    for key in ("battery_terminal_kWh", "generator_terminal_kWh", "load_terminal_kWh"):
        require(math.isclose(e[key], sum(res["phase_energy"][w][key] for w in ("approach","sustained")),
                             abs_tol=1e-7, rel_tol=1e-8), "phase aggregation " + cid)
    require(abs(res["closure_kWh"]) <= 0.02 and res["maximum_DC_residual_kW"] <= 0.1, "energy check " + cid)
    return res


def verify_desktop():
    kit=HERE/"desktop"
    old=ROOT/"research/erev_s1_desktop_20261223"
    fixed={"S0_RESULT.json":ROOT/"research/erev_s0_actual_20261207/RESULT.json",
           "S2_RESULT.json":ROOT/"research/erev_s2_actual_20261207/RESULT.json",
           "S1_SOURCE.json":old/"S1_SOURCE.json", "collect_s1.py":old/"collect_s1.py",
           "AGENTS.md":ROOT/"AGENTS.md"}
    expected={row.split("  ",1)[1]:row.split("  ",1)[0] for row in
              (kit/"SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()}
    for name,sha in read(old/"S1_SOURCE.json")["frozen_sha256"].items():
        require(expected[name]==sha,"issued kit mismatch "+name)
    for name,path in list(fixed.items())+[(q.name,q) for q in kit.iterdir() if q.is_file() and q.name!="SHA256SUMS.txt"]:
        require(digest(path)==expected[name],"desktop package mismatch "+name)
        if name.endswith(".py"):
            compile(path.read_bytes(),str(path),"exec")
    require((ROOT/"checkpoints/EREV_CONTINUOUS_20261223.md").is_file(),"missing handoff")


def validate(state):
    accepted = state["accepted"]
    require(state["total"] == 15 and 2 <= len(accepted) <= 15, "unexpected core plan or loss of accepted history")
    require([a["id"] for a in accepted[:2]] == ["120kmh_4pct_600s_S0","120kmh_4pct_600s_S2"], "baseline lost")
    require("checkpoints/EREV_CURRENT.md" in (ROOT/"README.md").read_text(encoding="utf-8").split("<details>")[0], "missing resume pointer")
    previous, seen, verified = [], set(), []
    for a in accepted:
        verified.append(check_case(a, previous, seen))
        previous.append(a["id"])
    known = {a["directory"] for a in accepted + state["not_counted"]}
    for path in (ROOT/"research").glob("erev_s[0-4]_actual_*/RESULT.json"):
        require(path.parent.relative_to(ROOT).as_posix() in known, "actual data absent from ledger " + str(path))
    for a in state["not_counted"]:
        require(a.get("reason") and (ROOT/a["directory"]).exists(), "missing reason or record for uncounted job")
    nxt = state["next"]
    if nxt:
        require(len(accepted)<15 and nxt["id"] not in previous, "repeat submission")
        pending = ROOT / nxt["issue"]
        num = read(pending/"RUN_COUNTS.json")
        require(num["core_valid_cases"] == len(previous) and num["core_remaining"] == 15-len(previous)
                and num["next_actual"] == nxt["project"] and num["next_end_s"] == nxt["end_s"], "stale issuance")
        require((ROOT/nxt["checkpoint"]).is_file() and digest(ROOT/nxt["source"]) == nxt["source_sha256"], "wrong issuance file")
        src = read(ROOT/nxt["source"])
        require(src["case"] == nxt["case"].split(" / ")[-1] and src["end_s"] == nxt["end_s"]
                and src["output_step_s"] == nxt["step_s"] and len(src["generator_channels"]) == nxt["generator_channels"]
                and src["expected_rows"] == nxt["rows"] == 1+round(nxt["end_s"]/nxt["step_s"]), "job settings")
        sums = {s.split("  ",1)[1]: s.split("  ",1)[0] for s in (pending/"SHA256SUMS.txt").read_text().splitlines() if "  " in s}
        for n, sha in src["frozen_sha256"].items():
            require(sums[n] == sha, "source definition " + n)
            if (pending/n).is_file():
                require(digest(pending/n) == sha, "source changed "+n)
        evaluation = nxt.get("evaluator","protocol/evaluate_s1_case.py")
        require(nxt["project"] in src["frozen_sha256"] and src["frozen_sha256"][evaluation] ==
                digest(pending/evaluation) == nxt["protocol_sha256"], "unverified project or evaluator")
    return verified


def render(state, verified):
    n = len(verified)
    lines = ["# EREV 기본 비교 진행 현황", "",
        f"**기본 비교 {n}/15건 완료 · {15-n}건 남음**　{state['as_of']} 기준", "",
        "실제 CSV와 동결 판정이 일치한 고유 사례만 집계합니다. 예비 SOC 미충족도 유효한 관측입니다. 민감도와 확장 시험은 별도입니다.", "",
        "| 사례 | 검증 통과 | 종료 SOC | 예비 SOC 5% | 발전 단자 | 최대 DC 잔차 | Job Log |",
        "|---|---:|---:|---|---:|---:|---|"]
    for a,r in zip(state["accepted"],verified):
        ok = r["mission_outcome"]["SOC_reserve5_satisfied_entire_main"]
        outcome = "충족" if ok is True else ("미충족" if ok is False else "미확인")
        log = "미확보" if a["job_log"]=="NOT_SUPPLIED" else a["job_log"]
        lines.append(f"| [{a['id']}]({Path(a['checkpoint']).name}) | {len(r['integrity_checks'])} | {r['initial_end_SOC_pct'][1]:.4f}% | {outcome} | {r['phase_energy']['whole']['generator_terminal_kWh']:.4f} kWh | {1000*r['maximum_DC_residual_kW']:.5f} W | {log} |")
    lines += ["","S0와 S2의 Job Log 및 실행 후 저장한 프로젝트 해시는 미확보입니다. 기존 Job에서만 보완합니다. 종료 SOC가 달라 발전량 차이를 연비 우열로 해석하지 않습니다.",
              "","## 다음 작업",""]
    nxt = state["next"]
    if nxt:
        lines += [f"**[{nxt['project']}]({Path(nxt['checkpoint']).name})** · {nxt['case']} · {nxt['end_s']}초 · {nxt['step_s']*1000:g} ms",
                  "",f"해당 Job이 이미 있으면 이어서 처리합니다. 결과는 같은 Job의 CSV 7개, 파일당 {nxt['rows']:,}행, Generator Monitor는 시간 포함 {nxt['generator_channels']+1}열입니다. Job Log도 보존합니다."]
    elif n < 15:
        lines += ["직전 결과의 커밋을 확인하고 다음 전략의 실행 파일과 판정기를 기존 기준으로 준비합니다. 아직 발급되지 않은 프로젝트로 실행하지 않습니다."]
    else:
        lines += ["기본 비교 종료 후 종합 해석과 재현성 검토를 진행합니다."]
    lines += ["","[데스크톱 실행 묶음과 재개 방법](EREV_CONTINUOUS_20261223.md) · [연속 실행 운영 절차](../research/erev_progress/desktop/DESKTOP_TASK_KO.md) · [원본 백업](../research/erev_progress/raw) · [검사 절차](../research/erev_progress/README.md) · [진행 기록](EREV_CURRENT.json)",""]
    return "\n".join(lines)


def run(write=False):
    state = read(CURRENT)
    verify_desktop()
    results = validate(state)
    expected = render(state,results)
    if write:
        REPORT.write_text(expected,encoding="utf-8")
    require(REPORT.read_text(encoding="utf-8") == expected, "stale progress page")
    print("OK | %s/15 valid | %s remaining | %s backup CSVs verified | next %s" %
          (len(results),15-len(results),len(results)*7,(state["next"] or {}).get("project","not issued")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render",action="store_true",help="regenerate report only after checks pass")
    try:
        run(cli.parse_args().render)
    except (ValueError,KeyError,TypeError,OSError,EOFError,IndexError,ZeroDivisionError) as e:
        sys.exit("REVIEW: "+str(e))
