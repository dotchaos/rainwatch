"""Rebuild the Nov 24 11:08 PM Next rain test fixture (card/scenarios/nextrain/nov24-reconstructed.json) from the saved
forecast (data branch, forecasts/2026-11.jsonl, issued 2026-11-25T07:08:15Z), using the engine's own functions.

Supported from the saved hours: each hour's state (card.signal_state on the saved radar/ensemble p-any and medians and
the saved primary), the gear rung (card.rain_level on the saved p_any, p_heavy and levels, with the driveway level
gated as the current engine does: the saved driveway risk was corroborated only by the Flood Advisory, which no longer
counts, tests/test_radar_safeguard.py), the intensity of wet hours (shading.intensity on the saved primary median) and
the radar hours' amounts. Not saved, so not shown: 3-hour model amounts, temperatures and sky conditions (hourly
temperatures null, icons by the engine's rule for an hour without a sky model). An hour missing from the saved
forecast is unknown, never dry. Usage: python tools/nov24_fixture.py <forecasts.jsonl> <engine-built card.json> <out>"""
import json, sys
from datetime import datetime, timedelta
from types import SimpleNamespace
sys.path.insert(0, '.')
from rainwatch import card, shading
from rainwatch.config import Config

CFG = Config.load("config.toml")
ISSUE = '2026-11-25T07:08'
src, base, out = sys.argv[1:4]
rec = next(json.loads(l) for l in open(src) if json.loads(l)['issued'].startswith(ISSUE))
c = json.load(open(base))
t0 = datetime.fromisoformat('2026-11-25T07:00:00+00:00')
H = 72
hours, intervals, rain_hours, hourly = [], [], [], []
for i in range(H):
    k = (t0 + timedelta(hours=i)).isoformat()
    x = rec['hours'].get(k)
    if not x or 'rainwatch' not in x:
        hours.append({'hour': i, 'state': 'unknown', 'reasons': [], 'primary': None, 'signals': {}, 'unavailable': ['saved forecast']})
        intervals.append(0); rain_hours.append(0); hourly.append({'hour': i, 'temperatureF': None, 'icon': 'unknown'}); continue
    rw = x['rainwatch'], 
    rw = rw[0]
    primary = 'radar' if rw.get('src') == 'radar' else 'ens'
    sig = {}
    if 'radar' in x: sig['radar'] = {'p': x['radar']['pa'], 'mid': x['radar']['v']}
    if 'ens' in x: sig['ensemble'] = {'p': x['ens']['pa'], 'mid': x['ens']['v']}
    row = {'primary': primary, 'p_any': rw['pa'], 'p_heavy': rw['p'], 'sig': sig, 'mid': rw['v'],
           'levels': {'behind': rw['lv']['b'], 'driveway': rw['lv']['d']}}
    # current engine: a driveway level corroborated only by an NWS advisory is gated (no Sandbags from radar alone)
    if set(sum(rw.get('rc', {}).values(), [])) <= {'Flood Advisory'} and rw.get('src') == 'radar':
        row['levels']['driveway'] = 0.0
    state, reasons = card.signal_state(row, False, CFG)
    lvl = card.rain_level(row, CFG)
    signals = {('ensemble' if k == 'ensemble' else k): {'pMeasurable': v['p'], 'medianIn': v['mid']} for k, v in sig.items()}
    hours.append({'hour': i, 'state': state, 'reasons': reasons, 'primary': primary, 'signals': signals, 'unavailable': []})
    intervals.append(lvl)
    rain_hours.append(shading.intensity(rw['v'], CFG.heavy_in) if lvl else 0)
    icon = card.wet_icon(lvl, None)[0] if lvl else 'overcast'
    hourly.append({'hour': i, 'temperatureF': None, 'icon': icon})

def runs(vals):
    out, i = [], 0
    while i < len(vals):
        if not vals[i]: i += 1; continue
        j = i
        while j < len(vals) and vals[j] == vals[i]: j += 1
        out.append((i, j, vals[i])); i = j
    return out

c['rainSignals'] = {**c['rainSignals'], 'hours': hours,
                    'dryUntilHour': next((h['hour'] for h in hours if h['state'] in ('measurable', 'possible')), None)}
c['timeline']['intervals'] = [{'startHour': a, 'endHour': b, 'severity': v, 'confidence': 'unknown', 'pattern': 'steady'} for a, b, v in runs(intervals)]
c['rainHours'] = [{'startHour': a, 'endHour': b, 'intensity': v} for a, b, v in runs(rain_hours)]
c['hourly'] = hourly
c['current'] = {**c['current'], 'temperatureF': None, 'highF': None, 'lowF': None}
c['days'] = [{**d, 'lowF': None, 'highF': None, 'rainIn': None, 'description': 'Not reconstructed'} for d in c['days']]
c['unknownHours'] = [u for u in c.get('unknownHours', []) if u['startHour'] >= H] + \
    [{'startHour': a, 'endHour': b} for a, b, v in runs([1 if h['state'] == 'unknown' else 0 for h in hours])]
c['rainBlocks'] = [{'startHour': i, 'endHour': i + 1, 'in': x['rainwatch']['v'], 'res': 1, 'src': 'radar'}
                   for i in range(H) for x in [rec['hours'].get((t0 + timedelta(hours=i)).isoformat())]
                   if x and x.get('rainwatch', {}).get('src') == 'radar']
# evidence: heavy-hour chance from the saved hours; flood levels as the current engine emits them (gated: 0 here);
# run counts were not saved; the radar/model disagreement from the saved radar and ensemble medians (first 2 hours)
ev = c['evidence']
ev['pHeavy'] = [((rec['hours'].get((t0 + timedelta(hours=i)).isoformat()) or {}).get('rainwatch') or {}).get('p', 0) for i in range(H)]
ev.pop('heavyRuns', None)
if 'nearDisagree' in ev:
    ev['nearDisagree'] = {**ev['nearDisagree'], 'radarIn': round(sum(rec['hours'][(t0 + timedelta(hours=i)).isoformat()]['radar']['v'] for i in range(2)), 2),
                          'modelsIn': round(sum(rec['hours'][(t0 + timedelta(hours=i)).isoformat()]['ens']['v'] for i in range(2)), 2)}
for k in ('rainTotals', '_strip_check', '_diagnostics', 'peakRate'):
    c.pop(k, None)
c['id'], c['title'] = 'nov24-reconstructed', 'Nov 24 11:08 PM (reconstructed)'
c['provenance'] = {'type': 'illustrative', 'generated': rec['issued'],
    'note': 'Reconstructed from the saved 11:08 PM forecast by tools/nov24_fixture.py: hourly states, gear (current flood '
            'validation) and radar amounts from the saved hours; no 3-hour model amounts, temperatures or sky conditions '
            'were saved, so none are shown. Not the published card.'}
json.dump(c, open(out, 'w'), indent=1)
print([(h['hour'], h['state']) for h in hours[:8]], c['timeline']['intervals'][:5], c['rainHours'], c['rainBlocks'], c['unknownHours'])
