"""Fixed interpretation text chosen by calculated data. DRAFT: for the astrologer to review."""
from . import vedic

SIGN_TRAITS = {
    'Aries': 'direct, energetic and quick to begin', 'Taurus': 'steady, patient and fond of comfort',
    'Gemini': 'curious, talkative and adaptable', 'Cancer': 'caring, protective and sensitive',
    'Leo': 'warm, confident and dignified', 'Virgo': 'analytical, practical and attentive to detail',
    'Libra': 'diplomatic, fair-minded and relationship-oriented', 'Scorpio': 'intense, private and determined',
    'Sagittarius': 'optimistic, principled and freedom-loving', 'Capricorn': 'disciplined, ambitious and responsible',
    'Aquarius': 'independent, idealistic and community-minded', 'Pisces': 'compassionate, imaginative and intuitive'}
HOUSE_THEMES = ['self, body and temperament', 'wealth, speech and family', 'courage, effort and siblings',
                'home, mother and peace of mind', 'intelligence, learning and children',
                'health, service, debts and competition', 'marriage and partnerships',
                'longevity, change and hidden matters', 'fortune, dharma and higher learning',
                'career, status and actions', 'gains, income and friends', 'expenses, foreign lands and spiritual release']
PLANET_THEMES = {'Sun': 'authority and vitality', 'Moon': 'mind and emotions', 'Mars': 'drive and courage',
                 'Mercury': 'intellect and communication', 'Jupiter': 'wisdom and growth',
                 'Venus': 'affection and comforts', 'Saturn': 'discipline and patience',
                 'Rahu': 'ambition and the unfamiliar', 'Ketu': 'detachment and insight'}

def _yogas(c):
    p = {x['name']: x for x in c['planets']}
    out = []
    def add(name, text):
        out.append({'name': name, 'text': text})
    if (p['Jupiter']['signIndex'] - p['Moon']['signIndex']) % 12 in (0, 3, 6, 9):
        add('Gajakesari Yoga', 'Jupiter is in a kendra from the Moon, traditionally linked with wisdom and good reputation.')
    if p['Sun']['signIndex'] == p['Mercury']['signIndex']:
        add('Budhaditya Yoga', 'Sun and Mercury share a sign, traditionally linked with sharp intellect.')
    if p['Moon']['signIndex'] == p['Mars']['signIndex']:
        add('Chandra Mangala Yoga', 'Moon and Mars share a sign, traditionally linked with enterprise and earning.')
    great = {'Mars': 'Ruchaka', 'Mercury': 'Bhadra', 'Jupiter': 'Hamsa', 'Venus': 'Malavya', 'Saturn': 'Shasha'}
    for planet, yoga in great.items():
        if p[planet]['house'] in (1, 4, 7, 10) and p[planet]['dignity'] in ('Own sign', 'Exalted'):
            add(f'{yoga} Mahapurusha Yoga', f'{planet} is strong in a kendra, traditionally a mark of distinction.')
    return out

def interpret(c):
    lagna, moon = c['ascendant']['sign'], c['moonSign']
    strengths = [f"{p['name']}: {p['dignity']} in {p['sign']}" for p in c['planets'] if p['dignity'] in ('Exalted', 'Own sign')]
    challenges = [f"{p['name']}: debilitated in {p['sign']}" for p in c['planets'] if p['dignity'] == 'Debilitated']
    challenges += [f"{p['name']}: combust (close to the Sun)" for p in c['planets'] if p['combust']]
    return {
        'lagna': f'With {lagna} rising, the tradition describes a nature that is {SIGN_TRAITS[lagna]}.',
        'moon': f'With the Moon in {moon}, the emotional side is described as {SIGN_TRAITS[moon]}.',
        'strengths': strengths, 'challenges': challenges,
        'placements': [f"{p['name']} in house {p['house']}: {PLANET_THEMES[p['name']]} connect with {HOUSE_THEMES[p['house'] - 1]}."
                       for p in c['planets']],
        'houses': [{**h, 'significance': HOUSE_THEMES[h['house'] - 1].capitalize()} for h in c['houses']],
        'yogas': _yogas(c),
        'notice': 'Vedic astrology is a traditional interpretive practice. It is not a scientifically established way of predicting events.',
    }
