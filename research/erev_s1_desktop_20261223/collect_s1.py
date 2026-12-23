"""Local, read-only S1 export audit and packaging. Does not control AVL or upload."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / 'S1_SOURCE.json').read_text(encoding='utf-8'))
LABELS = {
    'BMS': 'BMS Monitor', 'Vehicle': 'Vehicle Monitor',
    'RangeExtender': 'Range Extender Monitor', 'Wheel_FL': 'Wheel FL',
    'Wheel_FR': 'Wheel FR', 'Generator': 'Generator Monitor',
    'FMU_Plus': 'Electrical FMU 1',
}
WHEEL = ['Mechanical/' + n for n in ('Static power', 'Dynamic power',
          'Kinetic power', 'Dynamic torque', 'Speed')]
REQUIRED = {
    'BMS': ['Current', 'SoC', 'Voltage', 'Power', 'Motor DC Actual',
            'Consumer Power Total', 'Discharge Available', 'Motor Speed',
            'Motor Torque Actual', 'Motor Torque Max', 'Drive Load In',
            'Drive Load Out', 'Motor Current Limit', 'Road Gradient Actual',
            'Road Inclination Source', 'Road Altitude Source',
            'Inclination Resistance Force'],
    'Vehicle': ['Actual Velocity', 'Desired Velocity', 'Distance'],
    'RangeExtender': ['Actual Engine Speed', 'Desired Engine Speed',
                      'Cumulated Fuel Consumption', 'Fuel Massflow', 'Current',
                      'Load Signal Generator', 'Operating Mode', 'Power Generator', 'Power ICE'],
    'Generator': SPEC['generator_channels'],
    'Wheel_FL': WHEEL, 'Wheel_FR': WHEEL,
    'FMU_Plus': ['Plus/Power', 'Plus/Current', 'Plus/Potential', 'Plus/Energy'],
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def check_sources():
    for name, expected in SPEC['frozen_sha256'].items():
        if digest(ROOT / name) != expected:
            raise ValueError('Issued file changed: ' + name)


def identify(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        head, units = next(reader, []), next(reader, [])
    if not head or len(head) < 2 or len(head) != len(units) or head[0] != 'Time' or units[0] != 's':
        raise ValueError(p.name + ': expected native Time and units rows')
    for role, label in LABELS.items():
        suffix = ' (' + label + ')'
        if not all(s.endswith(suffix) for s in head[1:]):
            continue
        cols = [s[:-len(suffix)].removeprefix('In/') for s in head[1:]]
        missing = sorted(set(REQUIRED[role]) - set(cols))
        if missing or len(set(cols)) != len(cols) or (role == 'Generator' and len(cols) != 24):
            raise ValueError(f'{p.name}: {role} verify channels. Missing: {missing}, count: {len(cols)}')
        return role, len(head)
    raise ValueError(p.name + ': unrelated or mixed component header')


def inspect_rows(p, width):
    n = 0
    clock = hashlib.sha256()
    with p.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        next(reader)
        next(reader)
        for row in reader:
            if len(row) != width:
                raise ValueError(f'{p.name}: width at line {n + 3}')
            try:
                values = list(map(float, row))
            except ValueError as e:
                raise ValueError(f'{p.name}: nonnumeric line {n + 3}') from e
            if not all(map(math.isfinite, values)) or abs(values[0] - n / 100) > 1e-8:
                raise ValueError(f'{p.name}: invalid data or time at line {n + 3}')
            clock.update((values[0].hex() + '\n').encode())
            n += 1
    if n != SPEC['expected_rows']:
        raise ValueError(f'{p.name}: {n} data rows, expected 72001')
    return clock.hexdigest()


def log_notes(path):
    if path is None:
        return {'status': 'MISSING', 'note': 'Recover the same job log, do not rerun.'}
    data = path.read_bytes()
    text = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig',
                       errors='replace')
    kernel = next((s for s in text.splitlines() if 'kernel input file:' in s.lower()), '')
    flags = {
        'case_seen_in_kernel_path': 'ANL61905060' in kernel,
        's1_seen_in_kernel_path': bool(re.search(r'(?i)(?:^|[^a-z0-9])S1(?:$|[^a-z0-9])', kernel)),
        'simulation_ended': 'Simulation ended.' in text,
        'result_written': 'Result writing successful.' in text,
        'fatal': bool(re.search('fatal error|simulation failed', text, re.I)),
        'stop_time_warning': 'beyond its configured stop time' in text,
    }
    complete = all(flags[k] for k in ('case_seen_in_kernel_path','s1_seen_in_kernel_path',
                                     'simulation_ended','result_written')) and not flags['fatal']
    flags['status'] = 'LOG_MARKERS_PRESENT' if complete else 'REVIEW_LOG'
    flags['sha256'] = digest(path)
    return flags


def collect(job, evaluate=False):
    job = job.resolve(strict=True)
    if not job.is_dir():
        raise ValueError('Use a single job folder')
    files = {}
    for p in job.iterdir():
        if p.is_file() and p.suffix.lower() == '.csv':
            role, width = identify(p)
            if role in files:
                raise ValueError(f'Duplicate component {role}, use one job only')
            files[role] = (p, width)
    missing = sorted(set(LABELS) - set(files))
    if missing:
        raise ValueError(f'Missing exports: {missing}. Re-export this job without running again.')
    logs = [p for p in job.iterdir() if p.is_file() and p.name.lower() in ('joblog.txt', 'joblog.log')]
    if len(logs) > 1:
        raise ValueError('Provide only one JobLog.txt or JobLog.log')
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        exports = temp / 'exports'
        exports.mkdir()
        audit = {'source_checkpoint': SPEC['source_checkpoint'],
                 'status': 'EXPORT_STRUCTURE_ONLY', 'components': {},
                 'scope': 'CSV integrity only. Operator must verify job identity and review the log.',
                 'numerical_status': 'NOT_RUN'}
        clocks = set()
        for role, (p, width) in files.items():
            q = exports / (role + '.csv')
            shutil.copyfile(p, q)
            clocks.add(inspect_rows(q, width))
            sha = digest(q)
            if digest(p) != sha:
                raise ValueError('File changed during capture: ' + p.name)
            audit['components'][role] = {'original': p.name, 'columns_with_time': width,
                                         'rows': 72001, 'sha256': sha}
        if len(clocks) != 1:
            raise ValueError('CSV time grids differ')
        if logs:
            shutil.copyfile(logs[0], temp / 'JobLog.txt')
        audit['log'] = log_notes(temp / 'JobLog.txt' if logs else None)
        summary = job / 'summary.xml'
        if summary.is_file():
            shutil.copyfile(summary, temp / 'summary.xml')
        if evaluate and not audit['log'].get('fatal'):
            task = subprocess.run([sys.executable, '-E', '-B', str(ROOT / 'protocol' / 'evaluate_s1_case.py'),
                                   'S1', str(exports), str(temp / 'evaluation')],
                                  cwd=ROOT, capture_output=True, encoding='utf-8',errors='replace')
            audit['evaluation_exit'] = task.returncode
            (temp / 'evaluation.log').write_text(task.stdout + task.stderr, encoding='utf-8')
            result = temp / 'evaluation' / 'RESULT.json'
            if result.exists():
                evaluated = json.loads(result.read_text(encoding='utf-8'))
                audit['numerical_status'] = evaluated['status']
                audit['mission_goal'] = evaluated['mission_goal_all_satisfied']
            else:
                audit['numerical_status'] = 'REVIEW_EVALUATOR_LOG'
        (temp / 'CAPTURE.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding='utf-8')
        zpath = temp / 'capture.zip'
        with ZipFile(zpath, 'w', ZIP_DEFLATED, compresslevel=3) as z:
            for item in sorted(temp.rglob('*')):
                if item.is_file() and item != zpath:
                    z.write(item, item.relative_to(temp).as_posix())
        with ZipFile(zpath) as z:
            if z.testzip() is not None or len([n for n in z.namelist() if n.startswith('exports/')]) != 7:
                raise ValueError('Archive integrity check failed')
        target = job / ('S1_capture_' + digest(zpath)[:12] + '.zip')
        with target.open('xb') as out, zpath.open('rb') as source:
            shutil.copyfileobj(source, out)
        if digest(zpath) != digest(target):
            raise OSError('Saved archive mismatch')
        print('ARCHIVE:', target)
        print('CSV: 7 x 72001 | Generator: 24 + Time |', audit['log']['status'],
              '| Evaluation:', audit['numerical_status'])
        return audit


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('job', type=Path, nargs='?', help='single folder with the seven CSVs and JobLog.txt')
    args.add_argument('--evaluate', action='store_true', help='also run the frozen S1 evaluator if dependencies exist')
    opt = args.parse_args()
    try:
        check_sources()
        if opt.job is None:
            print('Issued files verified. No simulation started.')
        else:
            collect(opt.job, opt.evaluate)
    except (ValueError, OSError, csv.Error) as e:
        sys.exit('CHECK: ' + str(e))
