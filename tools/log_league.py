#!/usr/bin/env python3
"""Record where he stands in his league after a round: history/league.json.

We have no league data on file, so "is the model working" could only be judged by points. Rank is the real result, and the
league's other teams say what a good round is. The site does not give these numbers to the builder, so he reads them off the
league table once a round and this keeps them.

    python3 -I tools/log_league.py ROUND --rank 9 --of 10 --points 1234 [--round-points 136] [--leader 1500]
                                   [--average 1180] [--team-value 112.3] [--note "..."] [--replace]
    python3 -I tools/log_league.py --show

One entry a round, keyed by the round number; an existing round is kept unless --replace. Standard library only.
"""
import argparse, json, os, sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'history', 'league.json')
FIELDS = ['rank', 'of', 'points', 'round_points', 'leader', 'average', 'team_value', 'note']


def load(path=PATH):
    if not os.path.exists(path): return {'rounds': {}}
    with open(path, encoding='utf-8') as f: return json.load(f)


def record(data, rnd, entry, replace=False):
    """Adds one round's entry to `data` in place; raises ValueError for a bad or repeated entry."""
    if not isinstance(rnd, int) or rnd < 1: raise ValueError('round must be a number from 1')
    if entry.get('rank') is None or entry.get('of') is None: raise ValueError('rank and of (the number of teams) are required')
    if not 1 <= entry['rank'] <= entry['of']: raise ValueError(f"rank {entry['rank']} is not between 1 and {entry['of']}")
    if str(rnd) in data['rounds'] and not replace: raise ValueError(f'round {rnd} is already recorded; use --replace to change it')
    data['rounds'][str(rnd)] = {k: v for k, v in entry.items() if v is not None}
    data['rounds'] = dict(sorted(data['rounds'].items(), key=lambda kv: int(kv[0])))
    return data


def show(data):
    if not data['rounds']: return 'no league data yet'
    lines = ['round  rank   points  round  leader  average  value']
    for r, e in data['rounds'].items():
        g = lambda k: '–' if e.get(k) is None else e[k]
        lines.append(f"R{r:<4} {e['rank']:>2}/{e['of']:<3} {g('points'):>7} {g('round_points'):>6} {g('leader'):>7} {g('average'):>8} {g('team_value'):>6}")
    return '\n'.join(lines)


def main(argv=None, path=PATH):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('round', nargs='?', type=int)
    ap.add_argument('--rank', type=int); ap.add_argument('--of', type=int, default=10)
    ap.add_argument('--points', type=float); ap.add_argument('--round-points', type=float, dest='round_points')
    ap.add_argument('--leader', type=float); ap.add_argument('--average', type=float)
    ap.add_argument('--team-value', type=float, dest='team_value'); ap.add_argument('--note')
    ap.add_argument('--replace', action='store_true'); ap.add_argument('--show', action='store_true')
    a = ap.parse_args(argv)
    data = load(path)
    if a.show or a.round is None:
        print(show(data)); return 0
    try:
        record(data, a.round, {k: getattr(a, k) for k in FIELDS}, a.replace)
    except ValueError as e:
        print('not recorded:', e, file=sys.stderr); return 1
    with open(path, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=1); f.write('\n')
    print(show(data)); return 0


if __name__ == '__main__':
    sys.exit(main())
