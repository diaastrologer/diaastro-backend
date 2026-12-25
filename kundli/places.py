import os, sqlite3, unicodedata

DB = os.path.join(os.path.dirname(__file__), 'data', 'places.db')

def _norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).lower().strip()

def _query(sql, args):
    db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute(sql, args)]
    finally:
        db.close()

COLS = 'id, name, state, country, lat, lon, tz AS timezone'

def search(q, limit=8):
    q = _norm(q)[:60]
    if len(q) < 2:
        return []
    # range scan uses the index; largest towns first
    return _query(f'SELECT {COLS} FROM places WHERE search >= ? AND search < ? ORDER BY pop DESC LIMIT ?',
                  (q, q + '\uffff', limit))

def get(place_id):
    rows = _query(f'SELECT {COLS} FROM places WHERE id = ?', (place_id,))
    return rows[0] if rows else None
