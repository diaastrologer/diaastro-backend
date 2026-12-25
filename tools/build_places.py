"""Rebuild kundli/data/places.db (GeoNames data, CC BY 4.0).
Needs, at build time only: pip install geonamescache reverse_geocoder"""
import csv, os, shutil, sqlite3, tempfile, unicodedata
from importlib.util import find_spec
import geonamescache

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).lower().strip()

gc = geonamescache.GeonamesCache(min_city_population=1000)
countries = gc.get_countries()
rg = os.path.join(os.path.dirname(find_spec('reverse_geocoder').origin), 'rg_cities1000.csv')
states = {}
with open(rg, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        states[(r['cc'], round(float(r['lat']), 2), round(float(r['lon']), 2))] = r['admin1']

cities = list(gc.get_cities().values())
by_code = {}
for c in cities:
    s = states.get((c['countrycode'], round(c['latitude'], 2), round(c['longitude'], 2)))
    if s:
        by_code.setdefault((c['countrycode'], c['admin1code']), s)

out = os.path.join(os.path.dirname(__file__), '..', 'kundli', 'data', 'places.db')
# build in a temporary folder, then copy the finished file into place
tmp = os.path.join(tempfile.mkdtemp(), 'places.db')
db = sqlite3.connect(tmp)
db.execute('CREATE TABLE places(id INTEGER PRIMARY KEY, name TEXT, search TEXT, state TEXT, country TEXT, lat REAL, lon REAL, tz TEXT, pop INTEGER)')
for c in cities:
    db.execute('INSERT INTO places VALUES(?,?,?,?,?,?,?,?,?)', (
        c['geonameid'], c['name'], norm(c['name']),
        by_code.get((c['countrycode'], c['admin1code']), ''),
        countries.get(c['countrycode'], {}).get('name', c['countrycode']),
        c['latitude'], c['longitude'], c['timezone'], c['population']))
db.execute('CREATE INDEX i_search ON places(search)')
db.commit()
db.close()
shutil.copyfile(tmp, out)
print(len(cities), 'places')
