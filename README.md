# MLBAM to Fangraphs and Baseball-Reference ID matching

Links each MLBAM player to his Fangraphs and Baseball-Reference IDs, using only the IDs in the three provided files.

- `match.py` builds `3849571.csv`. Auto-match on normalized name + exact birthdate, only when that pair is unique in both files. Each source ID is used once.
- `manual_decisions.csv` holds the 13 hard cases, each with the evidence used (twins with the same name and birthday, source typos, college-only BBRef pages).
- `verify.py` checks every link against an independent source: Fangraphs' own MLBAM ID for each FG profile, and the Chadwick register or the live BBRef page for each BBRef link.
- `issues.csv` logs every problem found and how it was resolved.

Put `MlbamPlayer.csv`, `FangraphsPlayer.csv` and `BBRefPlayer.csv` in this folder, then run `python match.py` and `python verify.py`. Needs pandas and curl. The input files are not included.
