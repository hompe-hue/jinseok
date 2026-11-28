"""Steady-demand battery energy screen using saved OCV/R and Coulomb counting."""
import csv
import hashlib
import json
from pathlib import Path
import argparse

import numpy as np
from scipy.integrate import quad, solve_ivp

START_SOC = 16.0
FLOOR_SOC = 5.0
TRIGGERS = {'S0': 6.0, 'S2': 15.0}
GENERATOR_KW = 26.0
DELAY_S = 0.5
RAMP_KW_S = 20.0


def replay(pack, demand_kw, trigger, max_step, zero_resistance=False, instant=False):
    capacity = pack['pack_capacity_Ah']
    voltage_table = pack['curves']['IdleVoltage']
    resistance_table = pack['curves']['OhmicResistanceDischarge']

    def electric(soc, power_kw):
        voltage = np.interp(soc, voltage_table['soc_percent'], voltage_table['value'])
        resistance = 0.0 if zero_resistance else np.interp(
            soc, resistance_table['soc_percent'], resistance_table['value'])
        discriminant = voltage**2 - 4000 * resistance * power_kw
        if discriminant <= 0:
            raise ValueError('Demand exceeds the quadratic battery power envelope.')
        current = 2000 * power_kw / (voltage + np.sqrt(discriminant))
        terminal = voltage - resistance * current
        assert abs(terminal * current / 1000 - power_kw) < 1e-9
        return current, current**2 * resistance / 1000

    def event_at(soc):
        def event(t, y):
            return y[0] - soc
        event.terminal = True
        event.direction = -1
        return event

    def integrate(state, duration, generator, target):
        def rhs(t, y):
            gen = generator(t)
            battery = demand_kw - gen
            current, loss = electric(y[0], battery)
            return [-current / (36 * capacity), battery / 3600, loss / 3600, gen / 3600]
        result = solve_ivp(rhs, (0, duration), state, events=event_at(target),
                           max_step=max_step, rtol=1e-9, atol=1e-11)
        assert result.success
        return result, result.y[:, -1]

    initial = np.array([START_SOC, 0., 0., 0.])
    off, state = integrate(initial, 12000., lambda t: 0., trigger)
    assert off.t_events[0].size == 1
    trigger_time = off.t[-1]
    if instant:
        on, state = integrate(state, 12000., lambda t: GENERATOR_KW, FLOOR_SOC)
        assert on.t_events[0].size == 1
        hold = trigger_time + on.t[-1]
    else:
        elapsed = 0.
        for end in (DELAY_S, DELAY_S + GENERATOR_KW / RAMP_KW_S, 12000.):
            start = elapsed
            def generation(t):
                return min(GENERATOR_KW, RAMP_KW_S * max(0., start + t - DELAY_S))
            part, state = integrate(state, end - start, generation, FLOOR_SOC)
            elapsed += part.t[-1]
            if part.t_events[0].size:
                break
        assert abs(state[0] - FLOOR_SOC) < 1e-8
        hold = trigger_time + elapsed
    stored = quad(lambda soc: np.interp(soc, voltage_table['soc_percent'],
                                       voltage_table['value']) * capacity / 100000,
                  FLOOR_SOC, START_SOC, points=range(6,16), epsabs=1e-10)[0]
    assert abs(stored - state[1] - state[2]) < 2e-6
    assert abs(demand_kw * hold / 3600 - state[1] - state[3]) < 1e-8
    return {'hold_min':hold/60, 'trigger_time_min':trigger_time/60,
            'battery_terminal_kWh':state[1], 'battery_I2R_kWh':state[2],
            'generator_DC_kWh':state[3], 'OCV_energy_draw_kWh':stored}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', type=Path, default=Path(__file__).parent/'inputs')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pack = json.loads((args.inputs/'PACK_INPUTS.json').read_text())
    prior = json.loads((args.inputs/'STEADY_ASSUMPTIONS.json').read_text())
    assert pack['pack_capacity_Ah'] == 180.
    assert pack['temperature_degC'] == 25.
    assert prior['assumptions']['total_mass_kg'] == 1877.6704
    chosen = {(100,4), (120,4), (120,6)}
    rows, checks = [], []
    for candidate in prior['duration']:
        speed, grade = candidate['speed_kmh'], candidate['grade_pct']
        if (speed,grade) not in chosen:
            continue
        demand = candidate['demand_dc_kw']
        for strategy, trigger in TRIGGERS.items():
            linear = 60*58.5*((START_SOC-trigger)/100/demand
                             +(trigger-FLOOR_SOC)/100/(demand-GENERATOR_KW))
            ideal = replay(pack, demand, trigger, 1., zero_resistance=True, instant=True)
            exact = replay(pack, demand, trigger, 1., instant=True)
            delayed = replay(pack, demand, trigger, 1.)
            fine = replay(pack, demand, trigger, 0.5)
            assert max(abs(delayed[k]-fine[k]) for k in delayed) < 2e-6
            assert delayed['hold_min'] <= exact['hold_min'] <= ideal['hold_min']
            rows.append({'speed_kmh':speed, 'grade_percent':grade, 'strategy':strategy,
                         'demand_DC_kW':demand, 'initial_SOC_percent':START_SOC,
                         'floor_SOC_percent':FLOOR_SOC, 'trigger_SOC_percent':trigger,
                         'previous_58p5kWh_hold_min':linear,
                         'saved_OCV_zero_R_instant_hold_min':ideal['hold_min'],
                         'saved_OCV_R_instant_hold_min':exact['hold_min'],
                         **{f'saved_OCV_R_delayed_{k}':v for k,v in delayed.items()},
                         'evidence':'offline battery screen under assumed steady DC demand'})
            checks.append({'speed_kmh':speed,'grade_percent':grade,'strategy':strategy,
                           'half_step_max_difference':max(abs(delayed[k]-fine[k]) for k in delayed)})
    with (args.output/'HOLD_COMPARISON.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    report={'source_project_sha256':pack['source_project_sha256'],
            'inputs_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(args.inputs.glob('*.json'))},
            'initial_SOC_percent':START_SOC,'floor_SOC_percent':FLOOR_SOC,
            'capacity_source':'exact saved project, not ANL discharge identification',
            'prior_vehicle_assumptions':prior['assumptions'],
            'generator':{'net_DC_kW':GENERATOR_KW,'delay_s':DELAY_S,'ramp_kW_s':RAMP_KW_S},
            'checks':checks,'CRUISE_M_runs':0,
            'pending':['BMS/voltage/current constraints at low SOC','steady DC demand from actual vehicle',
                       'speed performance','grade and approach','thermal conditions',
                       'S1/S3/S4 control and hysteresis in the vehicle as required']}
    (args.output/'QA.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS: 6 battery cases, terminal/loss/source energy balances, half-step agreement.')


if __name__=='__main__':
    main()
