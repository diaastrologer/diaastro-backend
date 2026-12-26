import json, os
from datetime import datetime, timezone
import pytest
from flask import Flask
from kundli import engine, places, routes, vedic

FIXTURES = json.load(open(os.path.join(os.path.dirname(__file__), 'swiss_fixtures.json')))
DELHI = (28 + 38 / 60, 77 + 13 / 60)

def gap(a, b):
    return abs((a - b + 180) % 360 - 180) * 3600

@pytest.mark.parametrize('case', FIXTURES)
def test_matches_swiss_ephemeris(case):
    utc = datetime(*case['utc'], tzinfo=timezone.utc)
    lons = engine.positions(utc, case['lat'], case['lon'])[0]
    for name, expected in case['positions'].items():
        assert gap(lons[name], expected) < 5, name

def test_reference_profile():  # values seen on AstroSage
    c = engine.chart(datetime(1995, 8, 15, 10, 30), *DELHI, tz_name='Asia/Kolkata')
    assert c['ascendant']['sign'] == 'Virgo'
    assert [(p['sign'], p['house']) for p in c['planets'][:7]] == [
        ('Cancer', 11), ('Pisces', 7), ('Virgo', 1), ('Leo', 12), ('Scorpio', 3), ('Cancer', 11), ('Aquarius', 6)]
    assert c['nakshatra'] == {'name': 'Revati', 'pada': 3, 'lord': 'Mercury'}
    assert c['planets'][6]['retrograde'] and c['planets'][5]['combust']
    p = c['panchang']
    assert (p['tithi'], p['paksha'], p['yoga'], p['karana'], p['vara']) == ('Panchami', 'Krishna', 'Shula', 'Taitila', 'Tuesday')

def test_same_input_same_output(monkeypatch):
    monkeypatch.setattr(engine, 'transit', lambda *a: None)  # transit follows the clock
    a = engine.chart(datetime(1990, 1, 1, 6, 0), *DELHI, tz_name='Asia/Kolkata')
    assert a == engine.chart(datetime(1990, 1, 1, 6, 0), *DELHI, tz_name='Asia/Kolkata')

def test_hindu_day_starts_at_sunrise():
    c = engine.chart(datetime(1995, 8, 15, 3, 0), *DELHI, tz_name='Asia/Kolkata')
    assert c['panchang']['hinduVara'].startswith('Somavara') and c['panchang']['vara'] == 'Tuesday'

def test_time_zones():
    assert engine.to_utc(datetime(1943, 6, 1, 12), 'Asia/Kolkata')[1] == 390  # India war time
    assert engine.to_utc(datetime(2020, 7, 1, 12), 'Europe/London')[1] == 60
    with pytest.raises(engine.TimeError):
        engine.to_utc(datetime(2021, 3, 28, 1, 30), 'Europe/London')  # skipped hour
    with pytest.raises(engine.TimeError):
        engine.to_utc(datetime(2021, 10, 31, 1, 30), 'Europe/London')  # repeated hour
    assert engine.to_utc(datetime(2021, 10, 31, 1, 30), 'Europe/London', fold=1)[1] == 0

def test_vargas():
    assert vedic.varga_sign(0, 9) == 0 and vedic.varga_sign(30, 9) == 9 and vedic.varga_sign(60, 9) == 6
    assert vedic.varga_sign(30, 10) == 9 and vedic.varga_sign(30, 7) == 7 and vedic.varga_sign(29.9, 12) == 11

def test_places():
    assert places.search('new del')[0]['name'] == 'New Delhi'
    assert places.search('lond')[0]['country'] == 'United Kingdom'
    assert places.search('a') == []

@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(routes.bp)
    routes._hits.clear()
    return app.test_client()

def body(**changes):
    data = {'name': 'Aarav Sharma', 'gender': 'male', 'dateOfBirth': '1995-08-15', 'timeOfBirth': '10:30',
            'birthPlace': {'placeId': places.search('new delhi')[0]['id']}}
    data.update(changes)
    return data

def test_api_ok(client):
    r = client.post('/api/kundli/generate', json=body())
    assert r.status_code == 200 and r.json['ascendant']['sign'] == 'Virgo'
    assert len(r.json['interpretation']['houses']) == 12

@pytest.mark.parametrize('field,change', [
    ('name', {'name': ''}), ('gender', {'gender': 'x'}), ('dateOfBirth', {'dateOfBirth': '1995-02-30'}),
    ('dateOfBirth', {'dateOfBirth': '2999-01-01'}), ('timeOfBirth', {'timeOfBirth': '25:00'}),
    ('birthPlace', {'birthPlace': None}), ('birthPlace', {'birthPlace': {'placeId': 1}}),
    ('latitude', {'birthPlace': {'latitude': 80, 'longitude': 0, 'utcOffsetMinutes': 0}}),
    ('utcOffsetMinutes', {'birthPlace': {'latitude': 1, 'longitude': 1}})])
def test_api_rejects(client, field, change):
    r = client.post('/api/kundli/generate', json=body(**change))
    assert r.status_code == 400 and r.json['field'] == field

def test_rate_limit(client):
    codes = [client.post('/api/kundli/generate', json=body()).status_code for _ in range(16)]
    assert codes[-1] == 429
