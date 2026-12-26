"""Astronomy: Skyfield + JPL DE421. Sidereal (Lahiri), geocentric apparent, mean node."""
import math, os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from skyfield import almanac
from skyfield.api import load, load_file, wgs84
from skyfield.framelib import ecliptic_frame
from skyfield.nutationlib import iau2000a_radians

from . import charts, shadbala, vedic

_DATA = os.path.join(os.path.dirname(__file__), 'data')
_eph = load_file(os.path.join(_DATA, 'de421.bsp'))
_ts = load.timescale(builtin=True)
BODIES = [('Sun', 'sun'), ('Moon', 'moon'), ('Mars', 'mars barycenter'), ('Mercury', 'mercury'),
          ('Jupiter', 'jupiter barycenter'), ('Venus', 'venus'), ('Saturn', 'saturn barycenter')]
ENGINE = 'Skyfield with JPL DE421; Lahiri ayanamsa; mean node; whole-sign houses'

class TimeError(ValueError):
    pass

def to_utc(local, tz_name=None, offset_minutes=None, fold=None):
    """Civil time at the birthplace -> UTC. Returns (utc, offset_minutes)."""
    if offset_minutes is not None:
        utc = local - timedelta(minutes=offset_minutes)
        return utc.replace(tzinfo=timezone.utc), offset_minutes
    zone = ZoneInfo(tz_name)
    options = []
    for f in (0, 1):
        utc = local.replace(tzinfo=zone, fold=f).astimezone(timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == local:
            options.append(utc)
    if not options:
        raise TimeError('This clock time did not exist there (clocks moved forward). Please check the time.')
    if len(set(options)) > 1:
        if fold not in (0, 1):
            raise TimeError('This clock time happened twice there (clocks moved back). Choose the first or second.')
        utc = options[fold]
    else:
        utc = options[0]
    return utc, (local - utc.replace(tzinfo=None)).total_seconds() / 60

def _time(utc):
    # civil time is treated as UT1 (within a second since 1972)
    return _ts.ut1(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second)

def ayanamsa(t):
    """Mean Lahiri ayanamsa in degrees (excludes nutation)."""
    T = (t.tt - 2451545.0) / 36525
    return 23.857092 + (5028.796195 * T + 1.1054348 * T * T) / 3600

def _sidereal_offset(t):
    return ayanamsa(t) + math.degrees(iau2000a_radians(t)[0])

def _longitude(t, key):
    _, lon, _ = _eph['earth'].at(t).observe(_eph[key]).apparent().frame_latlon(ecliptic_frame)
    return (lon.degrees - _sidereal_offset(t)) % 360

def _rahu(t):
    T = (t.tt - 2451545.0) / 36525
    node = 125.0445479 - 1934.1362891 * T + 0.0020754 * T * T + T ** 3 / 467441
    return (node + math.degrees(iau2000a_radians(t)[0]) - _sidereal_offset(t)) % 360

def _ascendant(t, lat, lon):
    deps = iau2000a_radians(t)[1]
    T = (t.tt - 2451545.0) / 36525
    eps = math.radians(23.439291111 - 0.013004167 * T) + deps
    ramc = math.radians((t.gast * 15 + lon) % 360)
    asc = math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(eps)
                                  + math.tan(math.radians(lat)) * math.sin(eps))))
    return (asc - _sidereal_offset(t)) % 360

def midheaven(utc, lon):
    """Sidereal longitude of the MC."""
    t = _time(utc)
    deps = iau2000a_radians(t)[1]
    T = (t.tt - 2451545.0) / 36525
    eps = math.radians(23.439291111 - 0.013004167 * T) + deps
    ramc = math.radians((t.gast * 15 + lon) % 360)
    return (math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))) - _sidereal_offset(t)) % 360

def _strength(utc, lat, lon, offset, lons, mc, ayan):
    t = _time(utc)
    declinations, sun_ra = {}, 0
    for name, key in BODIES:
        ra, dec, _ = _eph['earth'].at(t).observe(_eph[key]).apparent().radec(epoch='date')
        declinations[name] = dec.degrees
        if name == 'Sun':
            sun_ra = ra.hours
    hour_angle = ((t.gast - sun_ra) * 15 + lon) % 360  # 0 at local solar noon
    return shadbala.shadbala(
        lons, mc, centuries=(t.tt - 2451545.0) / 36525, ayanamsa=ayan,
        utc=utc, lat=lat, lon=lon, offset_minutes=offset, eph=_eph, ts_of=_time,
        sidereal_longitude=lambda when: _longitude(_time(when), 'sun'),
        declinations=declinations, hour_angle=hour_angle)

def transit(when, lat, lon, asc_sign, moon_sign):
    """Planets at `when` (UTC), counted from the natal Lagna and Moon."""
    lons, retro, _ = positions(when, lat, lon)
    rows = []
    for name in ('Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'):
        sign = vedic.sign_of(lons[name])
        rows.append({'name': name, 'sign': vedic.SIGNS[sign], 'signIndex': sign, **vedic.dms(lons[name]),
                     'nakshatra': vedic.nakshatra(lons[name]), 'retrograde': retro.get(name, False),
                     'fromLagna': (sign - asc_sign) % 12 + 1, 'fromMoon': (sign - moon_sign) % 12 + 1})
    return {'utc': when.strftime('%Y-%m-%d %H:%M:%S'), 'planets': rows,
            'chart': {'ascendant': asc_sign, 'planets': {r['name']: r['signIndex'] for r in rows}}}

def hindu_weekday(utc, lat, lon, offset_minutes):
    """Vara runs sunrise to sunrise."""
    local = utc + timedelta(minutes=offset_minutes)
    midnight = local.replace(hour=0, minute=0, second=0) - timedelta(minutes=offset_minutes)
    times, is_up = almanac.find_discrete(
        _time(midnight), _time(midnight + timedelta(hours=24)),
        almanac.sunrise_sunset(_eph, wgs84.latlon(lat, lon)))
    rises = [t for t, up in zip(times, is_up) if up]
    before_sunrise = bool(rises) and _time(utc).tt < rises[0].tt
    day = local - timedelta(days=1) if before_sunrise else local
    names = ['Somavara (Monday)', 'Mangalavara (Tuesday)', 'Budhavara (Wednesday)', 'Guruvara (Thursday)',
             'Shukravara (Friday)', 'Shanivara (Saturday)', 'Ravivara (Sunday)']
    return names[day.weekday()]

def positions(utc, lat, lon):
    """Sidereal longitudes: {'Asc':.., 'Sun':.., ...} plus retrograde flags."""
    t = _time(utc)
    lons = {name: _longitude(t, key) for name, key in BODIES}
    lons['Rahu'] = _rahu(t)
    lons['Ketu'] = (lons['Rahu'] + 180) % 360
    lons['Asc'] = _ascendant(t, lat, lon)
    before, after = _time(utc - timedelta(hours=12)), _time(utc + timedelta(hours=12))
    retro = {name: bool(((_longitude(after, key) - _longitude(before, key) + 180) % 360 - 180) < 0)
             for name, key in BODIES[2:]}
    return lons, retro, ayanamsa(t)

def chart(local, lat, lon, tz_name=None, offset_minutes=None, fold=None):
    utc, offset = to_utc(local, tz_name, offset_minutes, fold)
    lons, retro, ayan = positions(utc, lat, lon)
    asc_sign = vedic.sign_of(lons['Asc'])

    def describe(name):
        value = lons[name]
        sign = vedic.sign_of(value)
        return {'name': name, 'longitude': round(value, 6), 'sign': vedic.SIGNS[sign], 'signIndex': sign,
                **vedic.dms(value), 'nakshatra': vedic.nakshatra(value),
                'house': (sign - asc_sign) % 12 + 1,
                'retrograde': retro.get(name, False),
                'combust': vedic.combust(name, value, lons['Sun'], retro.get(name, False)),
                'dignity': vedic.dignity(name, sign)}

    planets = [describe(n) for n in ('Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu')]
    houses = []
    for i in range(12):
        sign = (asc_sign + i) % 12
        houses.append({'house': i + 1, 'sign': vedic.SIGNS[sign], 'signIndex': sign, 'lord': vedic.SIGN_LORDS[sign],
                       'planets': [p['name'] for p in planets if p['house'] == i + 1]})
    vargas = {f'd{n}': {'ascendant': charts.varga_sign(lons['Asc'], n),
                        'planets': {p['name']: charts.varga_sign(lons[p['name']], n) for p in planets}}
              for n in charts.VARGAS}
    mc = midheaven(utc, lon)
    signs = {name: vedic.sign_of(value) for name, value in lons.items()}

    warnings = []
    for name in ('Asc', 'Moon'):
        span = min(lons[name] % (vedic.NAK_SPAN / 4), vedic.NAK_SPAN / 4 - lons[name] % (vedic.NAK_SPAN / 4))
        if span < (0.5 if name == 'Asc' else 0.1):
            label = 'Lagna' if name == 'Asc' else 'Moon'
            warnings.append(f'{label} is very close to a boundary: a small error in birth time can change the result.')
    if local.year < 1970:
        warnings.append('Time zone records before 1970 can be unreliable. Please confirm the UTC offset.')

    moon, sun = planets[1], planets[0]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    return {
        'chalit': charts.chalit(lons, mc), 'ashtakavarga': charts.ashtakavarga(signs),
        'jaimini': charts.jaimini(lons, vargas), 'shadbala': _strength(utc, lat, lon, offset, lons, mc, ayan),
        'transit': transit(now, lat, lon, asc_sign, moon['signIndex']),
        'ascendant': describe('Asc'), 'planets': planets, 'houses': houses, 'vargas': vargas,
        'moonSign': moon['sign'], 'sunSign': sun['sign'], 'nakshatra': moon['nakshatra'],
        'panchang': {**vedic.panchang(lons['Sun'], lons['Moon']),
                     'vara': local.strftime('%A'), 'hinduVara': hindu_weekday(utc, lat, lon, offset)},
        'meta': {'utc': utc.strftime('%Y-%m-%d %H:%M:%S'), 'offsetMinutes': round(offset, 2),
                 'ayanamsa': 'Lahiri', 'ayanamsaDegrees': round(ayan, 6), 'engine': ENGINE, 'warnings': warnings},
    }
