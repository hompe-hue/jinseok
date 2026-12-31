"""Real-road climb: Arizona State Route 68 eastbound, Bullhead City to Union Pass (the 'Davis Dam grade' used by SAE J2807 towing tests).
ROAD_AZ68.csv: road line from OpenStreetMap through OSRM; elevation from USGS 3DEP/NED 1/3 arc-second through OpenTopoData, one point every 100 m, retrieved 2026-12-31.
Smoothing: 500 m moving average applied twice. Fixed before any run because the resulting 2.5-7.2 % range matches the published 3-7 % description of this grade."""
import csv,numpy as np
from pathlib import Path
SUMMIT=18400.
def profile():
    r=list(csv.DictReader(open(Path(__file__).with_name('ROAD_AZ68.csv'))));return np.array([float(a['distance_m']) for a in r]),np.array([float(a['elevation_smoothed_m']) for a in r])
def altitude(flat=2000.,tail=400000.):
    "distance and altitude nodes for CRUISE M: 2 km flat approach, the road (climb 18.4 km, then 2.1 km down), then flat"
    s,z=profile();x=np.r_[0.,s+flat,tail];h=np.r_[0.,np.round(z-z[0],3),round(float(z[-1]-z[0]),3)];return x,h
def segments(limit=SUMMIT):
    s,z=profile();g=np.diff(z)/np.diff(s)*100;return s[:-1][s[:-1]<limit],g[s[:-1]<limit]
