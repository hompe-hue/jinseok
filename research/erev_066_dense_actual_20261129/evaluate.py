"""Evaluate the short drive signal gate from one completed CRUISE M job."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator

END = 30.
AUX_KW = .4
REQUIRED = {
    'BMS': ('Time', 'Power', 'SoC', 'Drive Load In', 'Drive Load Out',
            'Discharge Available', 'Charge Available', 'Consumer Power Total',
            'Motor Total Loss', 'Motor Torque Max', 'Motor Torque Actual',
            'Motor Speed', 'Motor DC Actual'),
    'Vehicle': ('Time', 'Desired Velocity', 'Actual Velocity', 'E-Motor Power Mech.'),
    'RangeExtender': ('Time', 'Power Generator', 'Actual Engine Speed', 'Cumulated Fuel Consumption'),
}


def read(path, required):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        original = next(reader)
        units = next(reader)
    names = [name.removeprefix('In/').split(' (')[0] for name in original]
    if len(names) != len(set(names)) or len(units) != len(names):
        raise ValueError(f'{path.name}: invalid or ambiguous CSV header')
    frame = pd.read_csv(path, skiprows=[1], names=names, header=0)
    if not set(required) <= set(frame) or not np.isfinite(frame[list(required)].to_numpy()).all():
        raise ValueError(f'{path.name}: missing or nonfinite input channels')
    return frame, dict(zip(names, units))


def lookup_loss(path):
    grid = pd.read_csv(path).pivot(index='rpm', columns='torque', values='loss_kW')
    return RegularGridInterpolator((grid.index, grid.columns), grid.to_numpy(),
                                   bounds_error=False, fill_value=np.nan)


def assess(b, v, r, loss):
    t = b.Time.to_numpy()
    if len(t) < 2 or not np.array_equal(t, v.Time) or not np.array_equal(t, r.Time):
        raise ValueError('Exports must have identical native timestamps')
    dt = np.diff(t)
    off = r[['Power Generator', 'Actual Engine Speed', 'Cumulated Fuel Consumption']].abs().max().max()
    speed = b['Motor Speed']
    rpm = speed * 60 / (2 * np.pi)
    torque = b['Motor Torque Actual']
    request_torque = b['Drive Load In'] / 100 * b['Motor Torque Max']
    branch = torque * speed / 1000
    calc_actual = branch + loss(np.c_[rpm, torque])
    demand = request_torque * speed / 1000 + loss(np.c_[rpm, request_torque]) + AUX_KW
    same_load = (b['Drive Load In'] - b['Drive Load Out']).abs() <= 1e-8
    active = (b['Drive Load In'] > 1) & (speed > 20) & (torque > 0)
    eligible = active & same_load & np.isfinite(calc_actual) & np.isfinite(demand)
    if not eligible.any():
        raise ValueError('No in-map positive traction without current limiting')
    model_error = abs(calc_actual - b['Motor DC Actual'])
    bus_error = abs(-b.Power - b['Motor DC Actual'] - AUX_KW)
    validated = eligible & (model_error <= .1) & (bus_error <= .1)
    checks = {
        'full_window': bool(abs(t[0]) <= 1e-9 and abs(t[-1] - END) <= .00200001),
        'native_at_most_2ms': bool(dt.min() > 0 and dt.max() <= .00200001),
        'generator_off': bool(off <= 1e-6),
        'dc_balance_all_under_0p1_kW': bool(bus_error.max() <= .1),
        'map_residual_eligible_under_0p1_kW': bool(model_error[eligible].max() <= .1),
        'motor_shaft_observed_under_0p1_kW': bool(abs(branch - v['E-Motor Power Mech.'])[eligible].max() <= .1),
    }
    metrics = dict(samples=len(t), end_s=float(t[-1]), max_step_s=float(dt.max()),
                   eligible=int(eligible.sum()), verified=int(validated.sum()),
                   max_dc_balance_residual_kW=float(bus_error.max()),
                   max_map_reconstruction_residual_kW=float(model_error[eligible].max()),
                   observed_charge_signal_min=float(b['Charge Available'].min()),
                   observed_charge_signal_max=float(b['Charge Available'].max()))
    trace = pd.DataFrame(dict(time_s=t, verified_no_limiting=validated,
                              requested_DC_candidate_kW=np.where(validated, demand, np.nan),
                              motor_shaft_kW=branch, DC_balance_residual_kW=bus_error,
                              battery_available_discharge_kW=b['Discharge Available']))
    return checks, metrics, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exports', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    files = {k: args.exports / f'{k}.csv' for k in REQUIRED}
    logs = {k: read(path, REQUIRED[k]) for k, path in files.items()}
    for key, channel, unit in (
        ('BMS', 'Discharge Available', 'kW'), ('BMS', 'Charge Available', 'kW'),
        ('BMS', 'Motor Speed', 'rad/s'), ('BMS', 'Motor DC Actual', 'kW'),
        ('BMS', 'Power', 'kW'), ('Vehicle', 'E-Motor Power Mech.', 'kW'),
        ('RangeExtender', 'Power Generator', 'kW'),
    ):
        if logs[key][1][channel].strip() != unit:
            raise ValueError(f'{key}.{channel}: expected {unit}, inspect stored output units')
    checks, metrics, trace = assess(*(logs[k][0] for k in REQUIRED),
                                    lookup_loss(Path(__file__).with_name('EDU_Q1_LOSS_NODES.csv')))
    args.out.mkdir(parents=True, exist_ok=True)
    result = {'status':'SIGNALS_CHECKED' if all(checks.values()) else 'SIGNAL_GATE_REVIEW',
              'checks':checks, 'metrics':metrics, 'wheel_power':'pending native export and sign/boundary check',
              'source_sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()}}
    (args.out / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
    trace.to_csv(args.out / 'DC_SIGNAL_TRACE.csv', index=False)
    print(result['status'])


if __name__ == '__main__':
    main()
