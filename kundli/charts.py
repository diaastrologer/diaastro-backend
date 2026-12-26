"""Divisional charts, Bhava Chalit, Ashtakavarga and Jaimini charts from sidereal longitudes.
Parashari rules; conventions are noted where schools differ. For the astrologer to confirm."""
from . import vedic

VARGAS = (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60)
SEVEN = ('Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn')
# D30: (upper degree, sign) for odd and even signs
_D30_ODD = ((5, 0), (10, 10), (18, 8), (25, 2), (30, 6))
_D30_EVEN = ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7))

def varga_sign(lon, n):
    """Sign (0-11) occupied in the D-n chart."""
    s, d = vedic.sign_of(lon), lon % 30
    part = int(d * n // 30)
    odd = s % 2 == 0          # Aries (index 0) is an odd sign
    quality = s % 3           # 0 movable, 1 fixed, 2 dual
    if n in (1, 7, 9, 10, 12):
        return vedic.varga_sign(lon, n)
    if n == 2:                # Parashara Hora: only Leo (Sun) and Cancer (Moon)
        return 4 if odd == (part == 0) else 3
    if n == 3:
        return (s + 4 * part) % 12
    if n == 4:
        return (s + 3 * part) % 12
    if n == 16:
        return ((0, 4, 8)[quality] + part) % 12
    if n == 20:
        return ((0, 8, 4)[quality] + part) % 12
    if n == 24:
        return ((4 if odd else 3) + part) % 12
    if n == 27:               # fire from Aries, earth Cancer, air Libra, water Capricorn
        return ((s % 4) * 3 + part) % 12
    if n == 30:
        return next(sign for upto, sign in (_D30_ODD if odd else _D30_EVEN) if d < upto)
    if n == 40:
        return ((0 if odd else 6) + part) % 12
    if n == 45:
        return ((0, 4, 8)[quality] + part) % 12
    if n == 60:
        return (s + part) % 12
    raise ValueError(f'D{n} is not supported')

def _mid(a, b):
    return (a + ((b - a) % 360) / 2) % 360

def chalit(lons, mc):
    """Sripati Bhava Chalit: Lagna and MC are house middles, each quadrant is trisected."""
    asc = lons['Asc']
    angles = [asc, (mc + 180) % 360, (asc + 180) % 360, mc]  # middles of houses 1, 4, 7, 10
    mids = []
    for q in range(4):
        arc = (angles[(q + 1) % 4] - angles[q]) % 360
        mids += [(angles[q] + arc * i / 3) % 360 for i in range(3)]
    starts = [_mid(mids[i - 1], mids[i]) for i in range(12)]

    def house_of(lon):
        for i in range(12):
            if (lon - starts[i]) % 360 < (starts[(i + 1) % 12] - starts[i]) % 360:
                return i + 1
        return 12

    def point(lon):
        return {'sign': vedic.SIGNS[vedic.sign_of(lon)], **vedic.dms(lon)}

    planets = {name: house_of(lon) for name, lon in lons.items() if name != 'Asc'}
    asc_sign = vedic.sign_of(asc)
    return {
        'houses': [{'house': i + 1, 'start': point(starts[i]), 'middle': point(mids[i]), 'end': point(starts[(i + 1) % 12]),
                    'planets': [n for n, h in planets.items() if h == i + 1]} for i in range(12)],
        # drawn like a chart: each planet is put in the box of its Chalit house
        'chart': {'ascendant': asc_sign, 'planets': {n: (asc_sign + h - 1) % 12 for n, h in planets.items()}},
    }

# Benefic houses counted from each contributor (Brihat Parashara Hora Shastra).
# Contributor order: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Lagna.
_BAV = {
    'Sun': '1,2,4,7,8,9,10,11/3,6,10,11/1,2,4,7,8,9,10,11/3,5,6,9,10,11,12/5,6,9,11/6,7,12/1,2,4,7,8,9,10,11/3,4,6,10,11,12',
    'Moon': '3,6,7,8,10,11/1,3,6,7,10,11/2,3,5,6,9,10,11/1,3,4,5,7,8,10,11/1,4,7,8,10,11,12/3,4,5,7,9,10,11/3,5,6,11/3,6,10,11',
    'Mars': '3,5,6,10,11/3,6,11/1,2,4,7,8,10,11/3,5,6,11/6,10,11,12/6,8,11,12/1,4,7,8,9,10,11/1,3,6,10,11',
    'Mercury': '5,6,9,11,12/2,4,6,8,10,11/1,2,4,7,8,9,10,11/1,3,5,6,9,10,11,12/6,8,11,12/1,2,3,4,5,8,9,11/1,2,4,7,8,9,10,11/1,2,4,6,8,10,11',
    'Jupiter': '1,2,3,4,7,8,9,10,11/2,5,7,9,11/1,2,4,7,8,10,11/1,2,4,5,6,9,10,11/1,2,3,4,7,8,10,11/2,5,6,9,10,11/3,5,6,12/1,2,4,5,6,7,9,10,11',
    'Venus': '8,11,12/1,2,3,4,5,8,9,11,12/3,5,6,9,11,12/3,5,6,9,11/5,8,9,10,11/1,2,3,4,5,8,9,10,11/3,4,5,8,9,10,11/1,2,3,4,5,8,9,11',
    'Saturn': '1,2,4,7,8,10,11/3,6,11/3,5,6,10,11,12/6,8,9,10,11,12/5,6,11,12/6,11,12/3,5,6,11/1,3,4,6,10,11',
}

def ashtakavarga(signs):
    """signs: {'Sun': 0-11, ..., 'Asc': 0-11}. Points are listed Aries..Pisces."""
    contributors = SEVEN + ('Asc',)
    bhinna = {}
    for planet, table in _BAV.items():
        points = [0] * 12
        for who, houses in zip(contributors, table.split('/')):
            for h in houses.split(','):
                points[(signs[who] + int(h) - 1) % 12] += 1
        bhinna[planet] = points
    return {'bhinna': bhinna, 'sarva': [sum(col) for col in zip(*bhinna.values())]}

def jaimini(lons, vargas):
    """Atmakaraka (7-karaka scheme), Karakamsha (Rasi) and Swamsa (Navamsa) charts."""
    atma = max(SEVEN, key=lambda n: lons[n] % 30)
    sign = vedic.varga_sign(lons[atma], 9)
    return {'atmakaraka': atma, 'sign': sign,
            'karakamsha': {'ascendant': sign, 'planets': vargas['d1']['planets']},
            'swamsa': {'ascendant': sign, 'planets': vargas['d9']['planets']}}
