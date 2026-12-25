import logging, time
from collections import defaultdict, deque
from datetime import date, datetime

from flask import Blueprint, jsonify, request

from . import engine, places
from .interpret import interpret

bp = Blueprint('kundli', __name__, url_prefix='/api')
log = logging.getLogger(__name__)
_hits = defaultdict(deque)
LIMITS = {'places': 90, 'generate': 15}  # requests per minute per visitor

class Invalid(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field

def _fail(message, status=400, field=None):
    return jsonify({'success': False, 'error': message, 'field': field}), status

def _limited(kind):
    forwarded = request.headers.get('X-Forwarded-For', '')
    ip = forwarded.split(',')[0].strip() or request.remote_addr
    q, now = _hits[(kind, ip)], time.time()
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= LIMITS[kind]:
        return True
    q.append(now)
    if len(_hits) > 5000:
        _hits.clear()
    return False

def _number(value, field, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise Invalid(field, f'{field} must be between {low} and {high}.')
    return float(value)

def parse(data):
    if not isinstance(data, dict):
        raise Invalid(None, 'Invalid request.')
    name = str(data.get('name') or '').strip()
    if not 1 <= len(name) <= 80:
        raise Invalid('name', 'Please enter a name (up to 80 characters).')
    gender = data.get('gender')
    if gender not in ('male', 'female', 'other'):
        raise Invalid('gender', 'Please select a gender.')
    try:
        day = datetime.strptime(str(data.get('dateOfBirth')), '%Y-%m-%d').date()
    except ValueError:
        raise Invalid('dateOfBirth', 'Please enter a valid date of birth.')
    if not date(1900, 1, 1) <= day <= date.today():
        raise Invalid('dateOfBirth', 'Date of birth must be between 1900 and today.')
    text = str(data.get('timeOfBirth') or '')
    for fmt in ('%H:%M', '%H:%M:%S'):
        try:
            clock = datetime.strptime(text, fmt).time()
            break
        except ValueError:
            clock = None
    if clock is None:
        raise Invalid('timeOfBirth', 'Please enter the time of birth.')

    birth_place = data.get('birthPlace')
    if not isinstance(birth_place, dict):
        raise Invalid('birthPlace', 'Please choose the birthplace.')
    place = None
    if birth_place.get('placeId') is not None:
        if not isinstance(birth_place['placeId'], int):
            raise Invalid('birthPlace', 'Please choose the birthplace from the list.')
        place = places.get(birth_place['placeId'])
        if not place:
            raise Invalid('birthPlace', 'Please choose the birthplace from the list.')
    lat = birth_place.get('latitude', place and place['lat'])
    lon = birth_place.get('longitude', place and place['lon'])
    if lat is None or lon is None:
        raise Invalid('birthPlace', 'Please choose the birthplace from the list, or enter coordinates.')
    lat = _number(lat, 'latitude', -66, 66)
    lon = _number(lon, 'longitude', -180, 180)
    offset = birth_place.get('utcOffsetMinutes')
    if offset is not None:
        offset = _number(offset, 'utcOffsetMinutes', -720, 840)
    elif not place:
        raise Invalid('utcOffsetMinutes', 'Enter the UTC offset for manual coordinates.')

    settings = data.get('settings') or {}
    if not isinstance(settings, dict) or settings.get('ayanamsa', 'lahiri') != 'lahiri':
        raise Invalid('ayanamsa', 'Only Lahiri ayanamsa is available at present.')
    fold = data.get('fold')
    return name, gender, datetime.combine(day, clock), lat, lon, offset, place, fold

@bp.get('/places')
def search_places():
    if _limited('places'):
        return _fail('Too many requests. Please wait a minute.', 429)
    return jsonify({'success': True, 'places': places.search(request.args.get('q', ''))})

@bp.post('/kundli/generate')
def generate():
    if _limited('generate'):
        return _fail('Too many requests. Please wait a minute.', 429)
    if (request.content_length or 0) > 4000:
        return _fail('Request too large.', 413)
    try:
        name, gender, local, lat, lon, offset, place, fold = parse(request.get_json(silent=True))
        chart = engine.chart(local, lat, lon, place and place['timezone'], offset, fold)
    except Invalid as e:
        return _fail(str(e), field=e.field)
    except engine.TimeError as e:
        return _fail(str(e), field='timeOfBirth')
    except Exception as e:  # log the type only: birth details stay out of logs
        log.error('kundli failed: %s', type(e).__name__)
        return _fail('Could not calculate the chart. Please try again.', 500)
    label = ', '.join(x for x in (place['name'], place['state'], place['country']) if x) if place else 'Entered coordinates'
    chart['birth'] = {'name': name, 'gender': gender, 'date': local.strftime('%Y-%m-%d'),
                      'time': local.strftime('%H:%M:%S'), 'place': label, 'latitude': lat, 'longitude': lon,
                      'timezone': place and place['timezone']}
    chart['interpretation'] = interpret(chart)
    response = jsonify({'success': True, **chart})
    response.headers['Cache-Control'] = 'no-store'
    return response
