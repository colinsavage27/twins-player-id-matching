# twins-player-id-matching

Links each MLBAM player to his FanGraphs and Baseball-Reference IDs, using only the IDs in the three provided files.

## Run
Python 3.13, `pip install -r requirements.txt`, curl on the path.

1. Put `MlbamPlayer.csv`, `FangraphsPlayer.csv` and `BBRefPlayer.csv` (provided by the Minnesota Twins with the assignment) in this folder. They are not committed because they are the team's files.
2. `python match.py` writes `3849571.csv`, `audit_log.csv`, `tier3_links.csv`, `unmatched_sources.csv`.
3. `python verify.py` writes `verification.csv` (calls FanGraphs, Baseball-Reference and the Chadwick register; about 15 minutes, resumable).

## Expected output
- `3849571.csv`: 36,826 rows. FanGraphs linked 36,825, BBRef linked 36,824. UTF-8 with BOM, matching the provided files.
- `unmatched_sources.csv`: 18 rows (11 FanGraphs, 7 BBRef), 0 flagged.
- `tier3_links.csv`: 12 players linked on last name + birthdate with the first name ignored.
- `verification.csv`: FanGraphs confirms 33,992 links, 0 disagree, 2,833 FanGraphs profiles carry no MLBAM ID. BBRef: Chadwick agrees on 36,772, 7 conflict because Chadwick's preferred page is not in the provided file, 45 are not in Chadwick; those 52 are read on the live page (46 birthdates match, 6 college-only pages with no birthdate), 0 disagree.

## Files
- `manual_decisions.csv`: the 13 hard cases and the evidence for each
- `issues.csv`: every problem found and how it was resolved
