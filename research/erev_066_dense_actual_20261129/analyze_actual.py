"""Audit supplied five native CSV exports; no interpolation across export times."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from evaluate import read, assess, lookup_loss


def audit(root):
    inputs = root / 'inputs'
    # Validate physical component identity BEFORE removing parenthetical labels.
    expected={'BMS':'BMS Monitor','Vehicle':'Vehicle Monitor','RangeExtender':'Range Extender Monitor',
              'Wheel_FL':'Wheel FL','Wheel_FR':'Wheel FR'}
    for key,label in expected.items():
        with (inputs/f'{key}.csv').open(encoding='utf-8-sig',newline='') as stream:
            headers=next(csv.reader(stream))
        assert all(name.endswith(' ('+label+')') for name in headers[1:]), (key,headers)
    frames = {key: read(inputs / f'{key}.csv', ()) for key in
              ['BMS', 'Vehicle', 'RangeExtender', 'Wheel_FL', 'Wheel_FR']}
    b, v, r, fl, fr = [frames[k][0] for k in frames]
    t = b.Time.to_numpy()
    assert all(np.array_equal(t, x[0].Time) for x in frames.values())
    assert all(np.isfinite(x[0].to_numpy()).all() for x in frames.values())
    assert np.all(np.diff(t) > 0)
    for key in ['Wheel_FL', 'Wheel_FR']:
        units = frames[key][1]
        assert all(units['Mechanical/' + n].strip() == u for n, u in
                   [('Dynamic power', 'W'), ('Static power', 'W'),
                    ('Dynamic torque', 'N.m'), ('Speed', '1/min'),
                    ('Kinetic power', 'W')])
    checks, metrics, base = assess(b, v, r, lookup_loss(root / 'EDU_Q1_LOSS_NODES.csv'))
    stopped = ['Actual Engine Speed', 'Desired Engine Speed', 'Cumulated Fuel Consumption',
               'Fuel Massflow', 'Current', 'Load Signal Generator', 'Operating Mode',
               'Power Generator', 'Power ICE']
    checks['generator_off_all_nine_channels'] = bool((r[stopped] == 0).all().all())
    motor_shaft = b['Motor Torque Actual'] * b['Motor Speed'] / 1000
    dc_total = b['Motor DC Actual'] + b['Consumer Power Total']
    supplied = -b.Power
    wheels_in = (fl['Mechanical/Dynamic power'] + fr['Mechanical/Dynamic power']) / 1000
    wheels_to_vehicle = -(fl['Mechanical/Static power'] + fr['Mechanical/Static power']) / 1000
    wheel_ke = (fl['Mechanical/Kinetic power'] + fr['Mechanical/Kinetic power']) / 1000
    req_torque = b['Drive Load In'] / 100 * b['Motor Torque Max']
    charge = b['Charge Available']
    consumer_aux_error = float(abs(b['Consumer Power Total'] - .4).max())
    checks['consumer_signal_is_auxiliary_only_this_run'] = consumer_aux_error < 1e-8
    wheel_metrics = {}
    for key, frame in [('FL', fl), ('FR', fr)]:
        torque_power = frame['Mechanical/Dynamic torque'] * frame['Mechanical/Speed'] * np.pi / 30
        port_power = frame['Mechanical/Dynamic power']
        kinetic = frame['Mechanical/Kinetic power']
        closure = port_power + frame['Mechanical/Static power'] - kinetic
        wheel_metrics[key] = {'max_abs_Tomega_residual_W': float(abs(torque_power-port_power).max()),
                              'max_abs_dynamic_plus_static_minus_kinetic_W': float(abs(closure).max())}
        checks[f'wheel_{key}_Tomega_under_1e-5_W'] = bool(abs(torque_power-port_power).max() < 1e-5)
        checks[f'wheel_{key}_energy_boundary_under_1e-5_W'] = bool(abs(closure).max() < 1e-5)
    checks['left_right_equal_export_values'] = bool(np.array_equal(fl.to_numpy(), fr.to_numpy()))
    residual = dc_total-supplied
    loss_residual = b['Motor DC Actual']-motor_shaft-b['Motor Total Loss']
    trace = pd.DataFrame({
        'time_s': t, 'soc_pct': b.SoC, 'actual_speed_kmh': v['Actual Velocity'],
        'target_speed_kmh': v['Desired Velocity'], 'battery_discharge_kW': supplied,
        'motor_DC_kW': b['Motor DC Actual'], 'auxiliary_kW': b['Consumer Power Total'],
        'total_observed_DC_kW': dc_total, 'DC_bus_residual_kW': residual,
        'available_discharge_kW': b['Discharge Available'], 'available_charge_positive_kW': charge,
        'available_minus_observed_demand_kW': b['Discharge Available']-dc_total,
        'motor_shaft_kW': motor_shaft, 'motor_loss_kW': b['Motor Total Loss'],
        'motor_loss_balance_residual_kW': loss_residual,
        'front_wheel_input_sum_kW': wheels_in, 'front_wheel_to_vehicle_sum_kW': wheels_to_vehicle,
        'front_wheel_rotation_storage_kW': wheel_ke,
        'wheel_boundary_residual_kW': wheels_in-wheels_to_vehicle-wheel_ke,
        'motor_to_wheel_port_difference_kW': motor_shaft-wheels_in,
        'requested_torque_Nm': req_torque,
        'requested_torque_minus_actual_Nm': req_torque-b['Motor Torque Actual'],
        'verified_prelimit_DC_candidate_kW': base.requested_DC_candidate_kW,
        'generator_power_kW': r['Power Generator']})
    trace.to_csv(root/'ALIGNED_TRACE.csv', index=False, float_format='%.12g')
    # Statistics describe time samples of one run, never between-trial uncertainty.
    stats=[]
    for col in trace.columns[1:]:
        x=trace[col]; valid=x.notna()
        weighted=float(np.trapezoid(x.to_numpy(), t)/(t[-1]-t[0])) if valid.all() else None
        stats.append({'signal':col,'valid_samples':int(valid.sum()),'minimum':float(x.min()),
                      'maximum':float(x.max()),'time_sample_mean':float(x.mean()),
                      'time_sample_sd_ddof1':float(x.std(ddof=1)), 'time_weighted_mean':weighted})
    pd.DataFrame(stats).to_csv(root/'TIME_SAMPLE_STATISTICS.csv', index=False)
    energy={col:float(np.trapezoid(trace[col],t)/3600) for col in
            ['battery_discharge_kW','motor_DC_kW','auxiliary_kW','motor_shaft_kW',
             'motor_loss_kW','front_wheel_input_sum_kW','front_wheel_to_vehicle_sum_kW',
             'front_wheel_rotation_storage_kW','motor_to_wheel_port_difference_kW']}
    result={'status':'SIGNAL_GATE_PASS' if all(checks.values()) else 'SIGNAL_GATE_REVIEW',
            'sample_count':len(t),'time_interval_s':[float(t[0]),float(t[-1])],
            'dt_min_s':float(np.diff(t).min()),'dt_max_s':float(np.diff(t).max()),
            'strict_original_gate_checks':checks,'original_gate_metrics':metrics,
            'consumer_power_semantics':'Auxiliary branch only: constant +0.4 kW. Add Motor DC Actual once.',
            'observed_total_DC_formula':'Motor DC Actual + Consumer Power Total; compare with -BMS.Power only when generator OFF.',
            'prelimit_request_scope':'Q1 in-map reconstruction only, positive speed/torque, unchanged drive load and original residual checks. Observed DC is not an unconstrained demand after limiting.',
            'charge_available':{'minimum_kW':float(charge.min()),'maximum_kW':float(charge.max()),
                                'sign':'Positive acceptance capacity in this high-SOC run; charge limiting/regeneration not exercised.'},
            'max_abs_DC_bus_residual_kW':float(abs(residual).max()),
            'max_abs_motor_loss_balance_residual_kW':float(abs(loss_residual).max()),
            'min_observed_power_margin_kW':float((b['Discharge Available']-dc_total).min()),
            'peak_observed_total_DC_kW':float(dc_total.max()),
            'wheel_checks':wheel_metrics,'wheel_boundary':'Dynamic power = positive mechanical wheel input; -Static power = positive output to vehicle; their difference is wheel rotational storage. Dynamic out power equals Static power within export numerical precision.',
            'max_abs_front_pair_dynamic_minus_out_minus_storage_kW':float(abs(wheels_in-wheels_to_vehicle-wheel_ke).max()),
            'max_motor_to_wheel_port_difference_kW':float((motor_shaft-wheels_in).max()),
            'motor_to_wheel_difference_scope':'Aggregate intervening drivetrain effects and numerical timing; cannot allocate losses versus storage from these exports alone.',
            'energy_by_trapezoid_kWh':energy,
            'SOC_start_end_pct':[float(b.SoC.iloc[0]),float(b.SoC.iloc[-1])],
            'statistics_scope':'3001 time samples from ONE run, ddof=1 temporal SD. Not repeated experimental runs, not parameter uncertainty or confidence intervals.',
            'identity_scope':'Original component headers and CSV native time axes match. No new Job Log or executed saved PROJ/EFM/hash accompanied this receipt; exact run identity remains unverified. The earlier 20:11 pasted log is historical context only.',
            'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inputs.glob('*.csv'))}}
    (root/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','sample_count','dt_max_s','peak_observed_total_DC_kW','min_observed_power_margin_kW','max_abs_DC_bus_residual_kW','SOC_start_end_pct','energy_by_trapezoid_kWh']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path)
    audit(parser.parse_args().root)
