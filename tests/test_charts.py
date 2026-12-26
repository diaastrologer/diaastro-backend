import random
from datetime import datetime

import pytest

from kundli import charts, engine, shadbala, vedic

DELHI = (28 + 38 / 60, 77 + 13 / 60)

def chart(*when):
    return engine.chart(datetime(*when), *DELHI, tz_name='Asia/Kolkata')

def test_vargas():
    assert [charts.varga_sign(x, 2) for x in (1, 16, 31, 46)] == [4, 3, 3, 4]
    assert charts.varga_sign(11, 3) == 4 and charts.varga_sign(31, 4) == 1 and charts.varga_sign(38, 4) == 4
    assert [charts.varga_sign(x, 30) for x in (4, 6, 17, 24, 29, 31, 36)] == [0, 10, 8, 2, 6, 1, 5]
    assert charts.varga_sign(30, 16) == 4 and charts.varga_sign(30, 20) == 8 and charts.varga_sign(30, 24) == 3
    assert charts.varga_sign(30, 27) == 3 and charts.varga_sign(30, 40) == 6 and charts.varga_sign(60, 45) == 8
    assert charts.varga_sign(31, 60) == 3
    for n in charts.VARGAS:
        assert all(0 <= charts.varga_sign(x / 7, n) < 12 for x in range(2520))

def test_ashtakavarga_totals_never_change():
    random.seed(3)
    for _ in range(100):
        signs = {n: random.randrange(12) for n in charts.SEVEN + ('Asc',)}
        a = charts.ashtakavarga(signs)
        assert [sum(a['bhinna'][p]) for p in charts.SEVEN] == [48, 49, 39, 54, 56, 52, 39]
        assert sum(a['sarva']) == 337

def test_aspect_curve():
    points = {0: 0, 30: 0, 60: 15, 90: 45, 120: 30, 150: 0, 180: 60, 240: 30, 300: 0, 330: 0}
    for angle, value in points.items():
        assert shadbala.aspect(angle) == pytest.approx(value)

def test_chalit():
    c = chart(1995, 8, 15, 10, 30)
    houses = c['chalit']['houses']
    assert houses[0]['middle']['sign'] == c['ascendant']['sign']
    assert sorted(p for h in houses for p in h['planets']) == sorted(p['name'] for p in c['planets'])

def test_jaimini():
    c = chart(1995, 8, 15, 10, 30)
    j = c['jaimini']
    top = max(c['planets'][:7], key=lambda p: p['longitude'] % 30)
    assert j['atmakaraka'] == top['name'] and j['sign'] == c['vargas']['d9']['planets'][top['name']]
    assert j['karakamsha']['planets'] == c['vargas']['d1']['planets']

@pytest.mark.parametrize('when', [(1900, 1, 5, 4, 0), (1955, 3, 1, 23, 50), (1984, 7, 7, 0, 5), (1995, 8, 15, 10, 30), (2024, 12, 31, 18, 0)])
def test_shadbala_is_consistent(when):
    s = chart(*when)['shadbala']
    rows = {r['name']: r['values'] for r in s['rows']}
    for i in range(7):
        assert sum(v[i] for v in rows.values()) == pytest.approx(s['total']['values'][i], abs=0.4)
        assert 0 <= rows['Dig Bala'][i] <= 60 and 0 <= rows['Cheshta Bala'][i] <= 60
    kala = {r['name']: r['values'] for r in s['kala']}
    for name, value in (('Abda', 15), ('Masa', 30), ('Vara', 45), ('Hora', 60)):
        assert sorted(kala[name]) == [0] * 6 + [value]
    assert sorted(s['rank']['values']) == [1, 2, 3, 4, 5, 6, 7]

def test_transit_counts_from_natal_points():
    c = chart(1995, 8, 15, 10, 30)
    t = engine.transit(datetime(2026, 12, 26, 12, 0).replace(tzinfo=__import__('datetime').timezone.utc), *DELHI,
                       c['ascendant']['signIndex'], c['planets'][1]['signIndex'])
    for row in t['planets']:
        assert row['fromLagna'] == (row['signIndex'] - c['ascendant']['signIndex']) % 12 + 1
