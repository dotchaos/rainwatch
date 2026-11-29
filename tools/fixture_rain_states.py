"""Write explicit hourly rain states (rainSignals) into the maintained illustrative card fixtures, so the Next rain
section can be drawn for them (PR #41 review, Nov 29). Fixture data only, never used for live cards.

The states restate each fixture's own facts; nothing new is invented:
  unknown     the fixture's unknownHours (no forecast)
  measurable  an hour with a gear rung (timeline severity >= 1): in the engine an hour reaches the first rung exactly
              when its primary source says measurable rain is likely (card.rain_level / card.signal_state)
  dry         every other hour
Fixtures carry no probabilities, so no hour is 'possible' and no per-signal figures are given (signals {}).
Usage: python tools/fixture_rain_states.py card/scenarios/<name>.json ..."""
import json, sys

for path in sys.argv[1:]:
    c = json.load(open(path))
    if c['provenance']['type'] != 'illustrative' or c['hazard'] == 'heat':
        print('skip', path); continue
    iv = (c.get('timeline') or {}).get('intervals', [])
    unk = c.get('unknownHours') or []
    def state(h):
        if any(u['startHour'] <= h < u['endHour'] for u in unk): return 'unknown'
        if any(p['startHour'] <= h < p['endHour'] and p['severity'] >= 1 for p in iv): return 'measurable'
        return 'dry'
    hours = [{'hour': h, 'state': state(h), 'reasons': ['fixture'] if state(h) == 'measurable' else [], 'primary': None,
              'signals': {}, 'unavailable': ['fixture: no probabilities']} for h in range(72)]
    first = next((x['hour'] for x in hours if x['state'] in ('measurable', 'possible')), None)
    c['rainSignals'] = {'measurableIn': 0.01, 'dryP': 0.2, 'wetP': 0.5,
                        'radar': {'rainingNow': None, 'dbz': None, 'frameTime': None, 'minDbz': None, 'horizonHours': 0},
                        'hours': hours, 'dryUntilHour': first}
    json.dump(c, open(path, 'w'), indent=2)
    print(path, ''.join({'measurable': 'M', 'dry': '.', 'unknown': '?'}[x['state']] for x in hours[:48]))
