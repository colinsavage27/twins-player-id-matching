# twins-player-id-matching

Links each MLBAM player to his Fangraphs and Baseball-Reference IDs.

- `match.py` builds `3849571.csv`
- `manual_decisions.csv` holds the 13 hard cases and the evidence for each
- `verify.py` checks every link against Fangraphs and Baseball-Reference
- `issues.csv` logs every problem found and how it was resolved
