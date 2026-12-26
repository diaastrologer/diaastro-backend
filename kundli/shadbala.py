"""Shad Bala (six-fold strength) of Sun..Saturn, in virupas (60 virupas = 1 rupa).

Follows Parashara / B.V. Raman. Software differs in several places; the choices made here:
Sripati MC for Dig Bala; Saptavargaja over D1, D2, D3, D7, D9, D12, D30 with Moolatrikona
counted in D1 only; year and month lords from the Sun's sidereal ingress; Moon's Paksha Bala
doubled; Sun's and Moon's Cheshta Bala already counted as Ayana and Paksha Bala;
planetary war is reported but not adjusted."""
from datetime import timedelta

from skyfield import almanac
from skyfield.api import wgs84

from . import charts, vedic

P = charts.SEVEN
_DEEP_EXALT = {'Sun': 10, 'Moon': 33, 'Mars': 298, 'Mercury': 165, 'Jupiter': 95, 'Venus': 357, 'Saturn': 200}
_MOOLA = {'Sun': (4, 0, 20), 'Moon': (1, 4, 30), 'Mars': (0, 0, 12), 'Mercury': (5, 16, 20),
          'Jupiter': (8, 0, 10), 'Venus': (6, 0, 15), 'Saturn': (10, 0, 20)}
_NAISARGIKA = {'Sun': 60.0, 'Moon': 51.43, 'Mars': 17.14, 'Mercury': 25.71, 'Jupiter': 34.29, 'Venus': 42.86, 'Saturn': 8.57}
REQUIRED = {'Sun': 390, 'Moon': 360, 'Mars': 300, 'Mercury': 420, 'Jupiter': 390, 'Venus': 330, 'Saturn': 300}
_WEEKDAY = ('Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Sun')  # Monday first
_HORA = ('Sun', 'Venus', 'Mercury', 'Moon', 'Saturn', 'Jupiter', 'Mars')
# mean longitude at J2000 and degrees per Julian century (equinox of date)
_MEAN = {'Sun': (280.46646, 36000.76983), 'Mercury': (252.250906, 149474.0722491), 'Venus': (181.979801, 58519.2130302),
         'Mars': (355.433275, 19141.6964746), 'Jupiter': (34.351484, 3036.3027748), 'Saturn': (50.077471, 1223.5110141)}

def _arc(a, b):
    """Shortest distance, 0-180."""
    return abs((a - b + 180) % 360 - 180)

def _compound(planet, other, signs):
    friends, enemies = vedic.FRIENDS[planet]
    natural = 1 if other in friends.split() else -1 if other in enemies.split() else 0
    temporal = 1 if (signs[other] - signs[planet]) % 12 + 1 in (2, 3, 4, 10, 11, 12) else -1
    return natural + temporal

def sthana(lons):
    signs = {n: vedic.sign_of(v) for n, v in lons.items()}
    asc = signs['Asc']
    parts = {'Uchcha': {}, 'Saptavargaja': {}, 'Ojayugma': {}, 'Kendradi': {}, 'Drekkana': {}}
    for p in P:
        lon = lons[p]
        parts['Uchcha'][p] = _arc(lon, _DEEP_EXALT[p] + 180) / 3
        total = 0
        for n in (1, 2, 3, 7, 9, 12, 30):
            sign = charts.varga_sign(lon, n)
            lord = vedic.SIGN_LORDS[sign]
            m_sign, low, high = _MOOLA[p]
            if n == 1 and sign == m_sign and low <= lon % 30 < high:
                total += 45
            elif lord == p:
                total += 30
            else:
                total += {2: 22.5, 1: 15, 0: 7.5, -1: 3.75, -2: 1.875}[_compound(p, lord, signs)]
        parts['Saptavargaja'][p] = total
        even_wanted = p in ('Moon', 'Venus')
        parts['Ojayugma'][p] = sum(15 for s in (signs[p], vedic.varga_sign(lon, 9)) if (s % 2 == 1) == even_wanted)
        parts['Kendradi'][p] = (60, 30, 15)[((signs[p] - asc) % 12) % 3]
        decanate = 0 if p in ('Sun', 'Mars', 'Jupiter') else 1 if p in ('Mercury', 'Saturn') else 2
        parts['Drekkana'][p] = 15 if int(lon % 30 // 10) == decanate else 0
    return parts

def dig(lons, mc):
    asc = lons['Asc']
    ic, desc = (mc + 180) % 360, (asc + 180) % 360
    weakest = {'Jupiter': desc, 'Mercury': desc, 'Sun': ic, 'Mars': ic, 'Saturn': asc, 'Moon': mc, 'Venus': mc}
    return {p: _arc(lons[p], weakest[p]) / 3 for p in P}

def aspect(angle):
    """Drishti value (0-60) for the angle from the aspecting to the aspected planet."""
    d = angle % 360
    if d < 30 or d > 300:
        return 0.0
    if d < 60:
        return (d - 30) / 2
    if d < 90:
        return d - 45
    if d < 120:
        return (120 - d) / 2 + 30
    if d < 150:
        return 150 - d
    if d < 180:
        return (d - 150) * 2
    return (300 - d) / 2

def drik(lons):
    waxing = (lons['Moon'] - lons['Sun']) % 360 < 180
    benefic = {'Jupiter', 'Venus', 'Mercury'} | ({'Moon'} if waxing else set())
    out = {}
    for target in P:
        total = 0.0
        for source in P:
            if source == target:
                continue
            d = (lons[target] - lons[source]) % 360
            value = aspect(d)
            if source == 'Mars' and (90 <= d < 120 or 210 <= d < 240):
                value += 15
            elif source == 'Jupiter' and (120 <= d < 150 or 240 <= d < 270):
                value += 30
            elif source == 'Saturn' and (60 <= d < 90 or 270 <= d < 300):
                value += 45
            total += value if source in benefic else -value
        out[target] = total / 4
    return out

def cheshta(lons, centuries, ayanamsa):
    mean = {n: (l0 + rate * centuries - ayanamsa) % 360 for n, (l0, rate) in _MEAN.items()}
    out = {'Sun': 0.0, 'Moon': 0.0}
    for p in P[2:]:
        inner = p in ('Mercury', 'Venus')
        average_of, apogee = (mean['Sun'], mean[p]) if inner else (mean[p], mean['Sun'])
        average = average_of + ((lons[p] - average_of + 180) % 360 - 180) / 2
        out[p] = _arc(apogee, average) / 3
    return out

def _sun_events(eph, ts_of, utc, lat, lon):
    """Last sunrise at or before birth, the sunset after it and the following sunrise."""
    times, is_up = almanac.find_discrete(ts_of(utc - timedelta(hours=48)), ts_of(utc + timedelta(hours=48)),
                                         almanac.sunrise_sunset(eph, wgs84.latlon(lat, lon)))
    events = [(t.utc_datetime(), bool(up)) for t, up in zip(times, is_up)]
    rise = max(t for t, up in events if up and t <= utc)
    fall = min(t for t, up in events if not up and t > rise)
    following = min(t for t, up in events if up and t > fall)
    return rise, fall, following

def kala(lons, utc, lat, lon, offset_minutes, eph, ts_of, sidereal_longitude, declinations, hour_angle):
    rise, fall, following = _sun_events(eph, ts_of, utc, lat, lon)
    parts = {name: {p: 0.0 for p in P} for name in
             ('Nathonnatha', 'Paksha', 'Tribhaga', 'Abda', 'Masa', 'Vara', 'Hora', 'Ayana')}
    day_strength = (180 - _arc(hour_angle, 0)) / 3  # 60 at solar noon, 0 at solar midnight
    for p in P:
        parts['Nathonnatha'][p] = 60.0 if p == 'Mercury' else day_strength if p in ('Sun', 'Jupiter', 'Venus') else 60 - day_strength

    bright = _arc(lons['Moon'], lons['Sun']) / 3
    for p in P:
        parts['Paksha'][p] = bright if p in ('Jupiter', 'Venus', 'Mercury', 'Moon') else 60 - bright
    parts['Paksha']['Moon'] *= 2

    parts['Tribhaga']['Jupiter'] = 60.0
    if utc < fall:
        third, lords = int((utc - rise) / ((fall - rise) / 3)), ('Mercury', 'Sun', 'Saturn')
    else:
        third, lords = int((utc - fall) / ((following - fall) / 3)), ('Moon', 'Venus', 'Mars')
    parts['Tribhaga'][lords[min(third, 2)]] = 60.0

    local = timedelta(minutes=offset_minutes)
    vara = _WEEKDAY[(rise + local).weekday()]
    parts['Vara'][vara] = 45.0
    hora = _HORA[(_HORA.index(vara) + int((utc - rise).total_seconds() // 3600)) % 7]
    parts['Hora'][hora] = 60.0

    # weekday on which the Sun entered Aries (year lord) and its present sign (month lord)
    for name, span, points in (('Abda', 360, 15.0), ('Masa', 30, 30.0)):
        start = (lons['Sun'] // span) * span
        moment = utc - timedelta(days=(lons['Sun'] - start) / 0.9856)
        try:
            for _ in range(4):
                gap = (sidereal_longitude(moment) - start + 180) % 360 - 180
                moment -= timedelta(days=gap / 0.9856)
        except ValueError:  # before the ephemeris begins (births early in 1900)
            pass
        parts[name][_WEEKDAY[(moment + local).weekday()]] = points

    for p in P:
        dec = declinations[p]
        signed = abs(dec) if p == 'Mercury' else -dec if p in ('Moon', 'Saturn') else dec
        value = (23.45 + signed) * 60 / 46.9
        parts['Ayana'][p] = min(max(value, 0), 60) * (2 if p == 'Sun' else 1)
    return parts

def shadbala(lons, mc, **context):
    centuries, ayanamsa = context.pop('centuries'), context.pop('ayanamsa')
    sthana_parts = sthana(lons)
    kala_parts = kala(lons, **context)
    total_of = lambda parts: {p: sum(column[p] for column in parts.values()) for p in P}
    six = {'Sthana Bala': total_of(sthana_parts), 'Dig Bala': dig(lons, mc), 'Kala Bala': total_of(kala_parts),
           'Cheshta Bala': cheshta(lons, centuries, ayanamsa), 'Naisargika Bala': _NAISARGIKA, 'Drik Bala': drik(lons)}
    total = {p: sum(six[name][p] for name in six) for p in P}
    ratio = {p: total[p] / REQUIRED[p] for p in P}
    order = sorted(P, key=lambda p: -ratio[p])
    row = lambda name, values, digits=1: {'name': name, 'values': [round(values[p], digits) for p in P]}
    war = [f'{a} and {b}' for i, a in enumerate(P[2:]) for b in P[2:][i + 1:] if _arc(lons[a], lons[b]) < 1]
    return {
        'planets': list(P),
        'rows': [row(n, v) for n, v in six.items()],
        'sthana': [row(n, v) for n, v in sthana_parts.items()],
        'kala': [row(n, v) for n, v in kala_parts.items()],
        'total': row('Total (virupas)', total),
        'rupas': row('Total (rupas)', {p: total[p] / 60 for p in P}, 2),
        'required': row('Required (rupas)', {p: REQUIRED[p] / 60 for p in P}, 2),
        'ratio': row('Strength ratio', ratio, 2),
        'rank': row('Rank', {p: order.index(p) + 1 for p in P}, 0),
        'notes': [f'Planetary war between {w}: the war adjustment is not applied.' for w in war],
    }
