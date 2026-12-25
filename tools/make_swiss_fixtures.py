"""Test data only: reference longitudes from Swiss Ephemeris (pip install pyswisseph). Not used by the app."""
import json, os, random, swisseph as swe
random.seed(7)
ids = dict(Sun=swe.SUN, Moon=swe.MOON, Mars=swe.MARS, Mercury=swe.MERCURY, Jupiter=swe.JUPITER,
           Venus=swe.VENUS, Saturn=swe.SATURN, Rahu=swe.MEAN_NODE)
swe.set_sid_mode(swe.SIDM_LAHIRI)
flags = swe.FLG_MOSEPH | swe.FLG_SIDEREAL
out = []
for _ in range(60):
    y, mo, d = random.randint(1901, 2026), random.randint(1, 12), random.randint(1, 28)
    h, mi = random.randint(0, 23), random.randint(0, 59)
    lat, lon = round(random.uniform(-60, 60), 4), round(random.uniform(-180, 180), 4)
    jd = swe.julday(y, mo, d, h + mi / 60)
    pos = {n: round(swe.calc_ut(jd, i, flags)[0][0], 6) for n, i in ids.items()}
    pos['Asc'] = round(swe.houses_ex(jd, lat, lon, b'W', swe.FLG_SIDEREAL)[1][0], 6)
    out.append({'utc': [y, mo, d, h, mi], 'lat': lat, 'lon': lon, 'positions': pos})
path = os.path.join(os.path.dirname(__file__), '..', 'tests', 'swiss_fixtures.json')
json.dump(out, open(path, 'w'))
