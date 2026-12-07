"""Check every link in 3849571.csv against an independent source. Run after match.py; writes verification.csv.
FanGraphs: does FanGraphs say this FG profile belongs to this MLBAM ID? (leaderboards first, then profile pages)
BBRef: does the Chadwick register agree? Any link it does not confirm is read on the live BBRef page.
The live check compares birthdate only, so it cannot catch a duplicate page for the same person.
That is what the Chadwick conflict category is for."""
import hashlib, json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

CHADWICK = '836c6e8ad3904d175a6efa858eccc54a59bb8b53'
os.makedirs('.cache', exist_ok=True)

def cpath(url):
    return '.cache/' + hashlib.md5(url.encode()).hexdigest()

def get(url, browser=False):  # responses are cached so an interrupted run resumes
    path = cpath(url)
    if os.path.exists(path):
        return open(path).read()
    text = subprocess.run(['curl', '-s', '-m', '60'] + (['-A', 'Mozilla/5.0'] if browser else []) + [url],
                          capture_output=True, text=True).stdout
    if len(text) > 100:
        open(path, 'w').write(text)
    return text

def fg_json(url):
    for wait in (0, 2, 5, 10):  # FanGraphs rate-limits bursts
        time.sleep(wait)
        try:
            return json.loads(get(url))
        except ValueError:
            if os.path.exists(cpath(url)):
                os.remove(cpath(url))
    return {}

out = pd.read_csv('3849571.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
mlbam = pd.read_csv('MlbamPlayer.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False).set_index('PlayerId')
bbref_ids = set(pd.read_csv('BBRefPlayer.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False).PlayerId)

# FanGraphs: every leaderboard row carries the FG ID and the MLBAM ID
fg = {}
board = ('https://www.fangraphs.com/api/leaders/{}?pos=all&stats={}&lg=all&qual=0&season={}&season1={}'
         '&seasonEnd={}&level=0&ind=0&pageitems=5000&type=0')
for lvl, years in (('major-league/data', range(1985, 2027)), ('minor-league/data', range(2006, 2027))):
    for y in years:
        for s in ('bat', 'pit'):
            d = fg_json(board.format(lvl, s, y, y, y))
            for r in d.get('data', []) if isinstance(d, dict) else d:
                for k in ('playerid', 'minormasterid'):
                    if r.get(k) and r.get('xMLBAMID'):
                        fg[str(r[k])] = str(r['xMLBAMID'])

def profile(i):
    return i, str(fg_json(f'https://www.fangraphs.com/api/players/stats?playerid={i}&position=P')
                  .get('playerInfo', {}).get('MLBAMId'))
with ThreadPoolExecutor(3) as pool:
    fg.update(pool.map(profile, sorted(set(out.PlayerIdFangraphs) - set(fg) - {''})))

out['FG_check'] = ['blank' if not f else 'no MLBAM ID on FanGraphs profile' if fg.get(f) in (None, 'None')
                   else 'agree' if fg[f] == m else 'DISAGREE' for m, f in zip(out.PlayerIdMlbam, out.PlayerIdFangraphs)]

# BBRef: Chadwick register (pinned commit), then the live page for anything it does not confirm
chad = pd.concat(pd.read_csv(f'https://raw.githubusercontent.com/chadwickbureau/register/{CHADWICK}/data/people-{c}.csv',
                             dtype=str, usecols=['key_mlbam', 'key_bbref_minors']).dropna()
                 for c in '0123456789abcdef').drop_duplicates('key_mlbam').set_index('key_mlbam').key_bbref_minors

def chadwick(row):
    c = chad.get(row.PlayerIdMlbam)
    if c == row.PlayerIdBBref:
        return 'agree (Chadwick)'
    if c:
        return 'Chadwick conflict, preferred page not in provided file' if c not in bbref_ids else 'DISAGREE'
    return 'not in Chadwick'

def live(row):
    mo, d, y = mlbam.loc[row.PlayerIdMlbam, 'Birthdate'].split('/')
    url = f'https://www.baseball-reference.com/register/player.fcgi?id={row.PlayerIdBBref}'
    cached = os.path.exists(cpath(url))
    page = get(url, browser=True)
    if not cached:
        time.sleep(3.6)  # BBRef allows about 20 requests a minute
    birth = re.search(r'data-birth="([^"]+)"', page)
    if not birth:
        return 'college-only page, no birthdate'
    return 'birthdate matches live page' if birth.group(1) == f'{y}-{int(mo):02d}-{int(d):02d}' else 'DISAGREE'

out['BB_chadwick'] = [chadwick(r) if r.PlayerIdBBref else 'blank' for r in out.itertuples()]
out['BB_live'] = [live(r) if r.BB_chadwick not in ('agree (Chadwick)', 'blank') else '' for r in out.itertuples()]
out.to_csv('verification.csv', index=False)
print(out.FG_check.value_counts(), pd.crosstab(out.BB_chadwick, out.BB_live), sep='\n\n')
