"""Link MLBAM players to Fangraphs and Baseball-Reference IDs. Colin Savage, 12/7/2026.
Auto-match: normalized name + exact birthdate, only when unique in both files. Each source ID is used once.
Hard cases: manual_decisions.csv, each verified on the live MLB, Fangraphs and BBRef pages.
Run: python match.py  (reads MlbamPlayer.csv, FangraphsPlayer.csv, BBRefPlayer.csv; writes 3849571.csv, audit_log.csv)"""
import re, unicodedata
import pandas as pd

def load(f):
    return pd.read_csv(f, encoding='utf-8-sig', dtype=str, keep_default_na=False).replace('NULL', '')

def norm(s):  # García -> garcia, St. John -> stjohn, Wells Jr. -> wells
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', s))

def mdy(s):
    p = s.split('/')
    return f'{p[2]}-{int(p[0]):02d}-{int(p[1]):02d}' if len(p) == 3 else ''

m, f, b = load('MlbamPlayer.csv'), load('FangraphsPlayer.csv'), load('BBRefPlayer.csv')
m['dob'], f['dob'] = m.Birthdate.map(mdy), f.Birthdate.map(mdy)
b['dob'] = [f'{y}-{int(mo):02d}-{int(d):02d}' if y and mo and d else '' for y, mo, d in zip(b.BirthYear, b.BirthMonth, b.Birthday)]
for x in (m, f, b):
    x['fn'], x['ln'] = x.FirstName.map(norm), x.LastName.map(norm)

def match(src):
    links = {}
    def tier(name, key, ok=lambda r, s: True):
        mk = m[~m.PlayerId.isin(links)].assign(k=key(m)).query("dob != ''")
        sk = src[~src.PlayerId.isin({v[0] for v in links.values()})].assign(k=key(src)).query("dob != ''")
        mk = mk[~mk.k.duplicated(keep=False)]               # ambiguous keys are never auto-matched
        sk = sk[~sk.k.duplicated(keep=False)].set_index('k')
        for _, r in mk[mk.k.isin(sk.index)].iterrows():
            s = sk.loc[r.k]
            if ok(r, s):
                links[r.PlayerId] = (s.PlayerId, name)
    tier('name+DOB', lambda x: x.fn + '|' + x.ln + '|' + x.dob)
    tier('last+DOB, first name short form', lambda x: x.ln + '|' + x.dob,   # Ben / Benjamin
         lambda r, s: r.fn[:3] == s.fn[:3] or r.fn.startswith(s.fn) or s.fn.startswith(r.fn))
    tier('last+DOB, goes by other name', lambda x: x.ln + '|' + x.dob)      # CJ Abrams = Paul Abrams
    return links

fg, bb = match(f), match(b)
for _, r in pd.read_csv('manual_decisions.csv', dtype=str, keep_default_na=False).iterrows():
    (fg if r.Source == 'FG' else bb)[r.PlayerIdMlbam] = (r.SourceId, 'manual: ' + r.Reason)

out = pd.DataFrame({
    'PlayerIdMlbam': m.PlayerId,
    'PlayerIdFangraphs': m.PlayerId.map(lambda i: fg.get(i, ('',))[0]),
    'PlayerIdBBref': m.PlayerId.map(lambda i: bb.get(i, ('',))[0]),
    'FirstName': m.FirstName.str.strip(),   # 17 MLBAM names carry trailing spaces
    'LastName': m.LastName.str.strip(),
})
for col, src in (('PlayerIdFangraphs', f), ('PlayerIdBBref', b)):
    ids = out[col][out[col] != '']
    assert ids.is_unique and ids.isin(src.PlayerId).all(), col

out.to_csv('3849571.csv', index=False, encoding='utf-8-sig', lineterminator='\n')
out.assign(FG_how=m.PlayerId.map(lambda i: fg.get(i, ('', 'unmatched'))[1]),
           BB_how=m.PlayerId.map(lambda i: bb.get(i, ('', 'unmatched'))[1])).to_csv('audit_log.csv', index=False)
