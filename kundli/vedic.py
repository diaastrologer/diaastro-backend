"""Vedic rules applied to sidereal longitudes. Tables are for the astrologer to confirm."""
SIGNS = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio',
         'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']
SIGN_LORDS = ['Mars', 'Venus', 'Mercury', 'Moon', 'Sun', 'Mercury', 'Venus', 'Mars',
              'Jupiter', 'Saturn', 'Saturn', 'Jupiter']
NAKSHATRAS = ['Ashwini', 'Bharani', 'Krittika', 'Rohini', 'Mrigashira', 'Ardra', 'Punarvasu', 'Pushya',
              'Ashlesha', 'Magha', 'Purva Phalguni', 'Uttara Phalguni', 'Hasta', 'Chitra', 'Swati',
              'Vishakha', 'Anuradha', 'Jyeshtha', 'Mula', 'Purva Ashadha', 'Uttara Ashadha', 'Shravana',
              'Dhanishta', 'Shatabhisha', 'Purva Bhadrapada', 'Uttara Bhadrapada', 'Revati']
NAK_LORDS = ['Ketu', 'Venus', 'Sun', 'Moon', 'Mars', 'Rahu', 'Jupiter', 'Saturn', 'Mercury']
TITHIS = ['Pratipada', 'Dwitiya', 'Tritiya', 'Chaturthi', 'Panchami', 'Shashthi', 'Saptami', 'Ashtami',
          'Navami', 'Dashami', 'Ekadashi', 'Dwadashi', 'Trayodashi', 'Chaturdashi']
YOGAS = ['Vishkambha', 'Priti', 'Ayushman', 'Saubhagya', 'Shobhana', 'Atiganda', 'Sukarma', 'Dhriti',
         'Shula', 'Ganda', 'Vriddhi', 'Dhruva', 'Vyaghata', 'Harshana', 'Vajra', 'Siddhi', 'Vyatipata',
         'Variyana', 'Parigha', 'Shiva', 'Siddha', 'Sadhya', 'Shubha', 'Shukla', 'Brahma', 'Indra', 'Vaidhriti']
MOVABLE_KARANAS = ['Bava', 'Balava', 'Kaulava', 'Taitila', 'Gara', 'Vanija', 'Vishti']
EXALT = {'Sun': 0, 'Moon': 1, 'Mars': 9, 'Mercury': 5, 'Jupiter': 3, 'Venus': 11, 'Saturn': 6}
FRIENDS = {'Sun': ('Moon Mars Jupiter', 'Venus Saturn'), 'Moon': ('Sun Mercury', ''),
           'Mars': ('Sun Moon Jupiter', 'Mercury'), 'Mercury': ('Sun Venus', 'Moon'),
           'Jupiter': ('Sun Moon Mars', 'Mercury Venus'), 'Venus': ('Mercury Saturn', 'Sun Moon'),
           'Saturn': ('Mercury Venus', 'Sun Moon Mars')}
# degrees from the Sun; (direct, retrograde)
COMBUST = {'Moon': (12, 12), 'Mars': (17, 17), 'Mercury': (14, 12), 'Jupiter': (11, 11),
           'Venus': (10, 8), 'Saturn': (15, 15)}
NAK_SPAN = 360 / 27

def sign_of(lon):
    return int(lon % 360 // 30)

def dms(lon):
    total = int(round((lon % 30) * 3600))
    total = min(total, 30 * 3600 - 1)  # never display 30-00-00
    return {'degrees': total // 3600, 'minutes': total // 60 % 60, 'seconds': total % 60}

def nakshatra(lon):
    lon %= 360
    i = int(lon // NAK_SPAN)
    pada = int((lon - i * NAK_SPAN) // (NAK_SPAN / 4)) + 1
    return {'name': NAKSHATRAS[i], 'pada': pada, 'lord': NAK_LORDS[i % 9]}

def dignity(planet, sign):
    if planet not in EXALT:
        return None
    if sign == EXALT[planet]:
        return 'Exalted'
    if sign == (EXALT[planet] + 6) % 12:
        return 'Debilitated'
    lord = SIGN_LORDS[sign]
    if lord == planet:
        return 'Own sign'
    friends, enemies = FRIENDS[planet]
    if lord in friends.split():
        return "Friend's sign"
    if lord in enemies.split():
        return "Enemy's sign"
    return 'Neutral sign'

def combust(planet, lon, sun_lon, retrograde):
    if planet not in COMBUST:
        return False
    sep = abs((lon - sun_lon + 180) % 360 - 180)
    return bool(sep <= COMBUST[planet][1 if retrograde else 0])

def varga_sign(lon, n):
    """Parashari divisional sign (0-11) for D1, D7, D9, D10, D12."""
    s, d = sign_of(lon), lon % 30
    if n == 1:
        return s
    if n == 9:
        return int((lon % 360) * 9 // 30) % 12
    part = int(d * n // 30)
    odd = s % 2 == 0  # Aries (index 0) is an odd sign
    start = {7: s if odd else s + 6, 10: s if odd else s + 8, 12: s}[n]
    return (start + part) % 12

def panchang(sun, moon):
    diff = (moon - sun) % 360
    t = int(diff // 12)
    paksha = 'Shukla' if t < 15 else 'Krishna'
    tithi = 'Purnima' if t == 14 else 'Amavasya' if t == 29 else TITHIS[t % 15]
    k = int(diff // 6)
    karana = ('Kimstughna' if k == 0 else ['Shakuni', 'Chatushpada', 'Naga'][k - 57] if k >= 57
              else MOVABLE_KARANAS[(k - 1) % 7])
    return {'tithi': tithi, 'paksha': paksha, 'karana': karana,
            'yoga': YOGAS[int(((sun + moon) % 360) // NAK_SPAN)]}
