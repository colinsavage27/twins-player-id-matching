"""Check every link in 3849571.csv against an independent source.
Fangraphs: does Fangraphs say this FG profile belongs to this MLBAM ID? (leaderboards first, then profile pages)
BBRef: does the Chadwick register agree? If not, read the live BBRef page and compare birthdates.
Writes verification.csv. Run after match.py."""
import json, re, subprocess, time
import pandas as pd

def get(url, browser=False):
    return subprocess.run(['curl', '-s', '-m', '60'] + (['-A', 'Mozilla/5.0'] if browser else []) + [url],
                          capture_output=True, text=True).stdout

def fg_json(url):
    for wait in (0, 2, 5, 10):  # Fangraphs rate-limits bursts
        time.sleep(wait)
        try:
            return json.loads(get(url))
        except ValueError:
            pass
    return {}

out = pd.read_csv('3849571.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
mlbam = pd.read_csv('MlbamPlayer.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False).set_index('PlayerId')

# Fangraphs: every leaderboard row carries the FG ID and the MLBAM ID
fg = {}
board = 'https://www.fangraphs.com/api/leaders/{}?pos=all&stats={}&lg=all&qual=0&season={}&season1={}&seasonEnd={}&level=0&ind=0&pageitems=5000&type=0'
for lvl, years in (('major-league/data', range(1985, 2027)), ('minor-league/data', range(2006, 2027))):
    for y in years:
        for s in ('bat', 'pit'):
            d = fg_json(board.format(lvl, s, y, y, y))
            for r in d.get('data', []) if isinstance(d, dict) else d:
                for k in ('playerid', 'minormasterid'):
                    if r.get(k) and r.get('xMLBAMID'):
                        fg[str(r[k])] = str(r['xMLBAMID'])
for i in set(out.PlayerIdFangraphs) - set(fg) - {''}:
    fg[i] = str(fg_json(f'https://www.fangraphs.com/api/players/stats?playerid={i}&position=P')
                .get('playerInfo', {}).get('MLBAMId'))

# BBRef: Chadwick register first, live page for anything it does not confirm
chad = pd.concat(pd.read_csv(f'https://raw.githubusercontent.com/chadwickbureau/register/master/data/people-{c}.csv',
                             dtype=str, usecols=['key_mlbam', 'key_bbref_minors']).dropna()
                 for c in '0123456789abcdef').drop_duplicates('key_mlbam').set_index('key_mlbam').key_bbref_minors

def bb_check(row):
    if chad.get(row.PlayerIdMlbam) == row.PlayerIdBBref:
        return 'agree (Chadwick)'
    time.sleep(3.6)  # BBRef allows about 20 requests a minute
    page = re.search(r'data-birth="([^"]+)"', get(
        f'https://www.baseball-reference.com/register/player.fcgi?id={row.PlayerIdBBref}', browser=True))
    mo, d, y = mlbam.loc[row.PlayerIdMlbam, 'Birthdate'].split('/')
    if not page:
        return 'no birthdate on page'
    return 'agree (live page)' if page.group(1) == f'{y}-{int(mo):02d}-{int(d):02d}' else 'DISAGREE'

out['FG_check'] = [('blank' if not f else 'no MLBAM ID on FG profile' if fg.get(f) in (None, 'None')
                    else 'agree' if fg[f] == m else 'DISAGREE') for m, f in zip(out.PlayerIdMlbam, out.PlayerIdFangraphs)]
out['BB_check'] = [bb_check(r) if r.PlayerIdBBref else 'blank' for r in out.itertuples()]
out.to_csv('verification.csv', index=False)
print(out.FG_check.value_counts(), out.BB_check.value_counts(), sep='\n\n')
