#!/usr/bin/env python3
"""Fit and check the model's "chance he plays" from the round snapshots (history/round-N.json with actual points).

The site's projection is a blend of FantaSheet's xPTS and his form. How good it is for picking a team depends on whether a
player plays at all: 3 in 10 players who have a game in a round do not play, and the old chance came from injury status only
(Out, Doubtful, Day to day), which says nothing about a fit player who sits. Minutes tell: a player who played 3 games of 25+
minutes nearly always plays, one who got 4 minutes does not (corr with playing 0.55 against 0.45 for status alone).

    python3 -I tools/fit_model.py [history_dir]

Prints the coefficients to paste into CHANCE in index.html, how the fit does on rounds it was not trained on (leave one round
out), and how much the top picks score with and without the chance. Standard library only, like the builder.
"""
import glob, json, math, os, sys

HIST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'history')
FEATS = ['m3', 'n', 'share']                        # last-3 minutes, games on record (max 5), games share of his club's
STATUS = {'Out': 0, 'Doubtful': .3, 'Day to day': .75}   # the same table as PLAY_CHANCE in index.html


def load():
    """[(round, features, played, actual_fpt, price, base_projection, status_chance)] for every player with a game that round."""
    rows = []
    for f in sorted(glob.glob(os.path.join(HIST, 'round-*.json')), key=lambda p: int(os.path.basename(p)[6:-5])):
        h = json.load(open(f, encoding='utf-8'))
        A = (h.get('actual') or {}).get('players')
        if not A: continue
        teams = {}
        for p in h['players']: teams[p['team']] = max(teams.get(p['team'], 0), p.get('gp') or 0)
        playing = {c for fx in h['fixtures'] for c in fx[1:3]}
        for p in h['players']:
            if p['team'] not in playing: continue
            lg = [g for g in (p.get('log') or []) if g['d'] < h['deadline'] and (g.get('min') or 0) > 0]
            a = A.get(str(p['id']))
            played = bool(a and (a.get('min') or 0) > 0 and a.get('fpt') is not None)
            n = min(len(lg), 5)
            m3 = sum(g['min'] for g in lg[:3]) / len(lg[:3]) if lg else 0.0
            share = (p.get('gp') or 0) / teams[p['team']] if teams.get(p['team']) else 0.0
            l3 = sum(g['fpt'] for g in lg[:3]) / len(lg[:3]) if lg else (p.get('fpt') or 0)
            season = p.get('fpt') if p.get('fpt') is not None else l3
            own = .6 * l3 + .4 * season
            x = p.get('xpts') or 0
            base = (.5 * x + .5 * own) if x > 0 else own            # the site's blend, before the win adjustment
            rows.append(dict(r=h['round'], f=[m3, n, share], n=n, played=played, act=a['fpt'] if played else 0.0, price=p['price'],
                             base=base, st=STATUS.get(p.get('status'), 1.0), status=p.get('status')))
    return rows


def solve(X, y, lam=1.0):
    """Ridge least squares by the normal equations (intercept not shrunk), Gauss-Jordan; a handful of columns."""
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) + (lam if i == j and i > 0 else 0) for j in range(k)] for i in range(k)]
    b = [sum(r[i] * t for r, t in zip(X, y)) for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]; b[i], b[p] = b[p], b[i]
        for r in range(k):
            if r != i:
                m = A[r][i] / A[i][i]
                A[r] = [u - m * v for u, v in zip(A[r], A[i])]; b[r] -= m * b[i]
    return [b[i] / A[i][i] for i in range(k)]


def corr(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else float('nan')


def chance(w, f): return min(1.0, max(0.0, w[0] + sum(c * v for c, v in zip(w[1:], f))))


def main():
    rows = load()
    if not rows: sys.exit('no rounds with actual points in ' + HIST)
    fit = [r for r in rows if r['st'] == 1.0 and r['n'] >= 1]       # fit players with games on record: the ones status cannot tell apart
    rounds = sorted({r['r'] for r in rows})
    print(f'{len(rows)} player-rounds, rounds {rounds[0]}–{rounds[-1]}; {len(fit)} fit players with games on record; {100 * (1 - sum(r["played"] for r in rows) / len(rows)):.0f}% of everyone did not play')
    w = solve([[1] + r['f'] for r in fit], [float(r['played']) for r in fit])
    print('CHANCE =', json.dumps({'b': round(w[0], 4), **{k: round(c, 4) for k, c in zip(FEATS, w[1:])}}), ' (chance = b + m3·m3 + n·n + share·share, between 0 and 1; players with no game on record keep 1)')
    # leave one round out: the chance from rounds that did not include this one
    for r in rows:
        if r['st'] == 1.0 and r['n'] >= 1:
            pass
    pred = {}
    for k in rounds:
        wk = solve([[1] + r['f'] for r in fit if r['r'] != k], [float(r['played']) for r in fit if r['r'] != k])
        for i, r in enumerate(rows):
            if r['r'] == k: pred[i] = chance(wk, r['f']) if r['n'] >= 1 else 1.0
    new = [r['st'] if r['st'] < 1 else pred[i] for i, r in enumerate(rows)]
    old = [r['st'] for r in rows]
    pl = [float(r['played']) for r in rows]
    print(f'corr of the chance with playing, rounds it was not trained on: status only {corr(old, pl):.3f}, with minutes {corr(new, pl):.3f}')
    fit_i = [i for i, r in enumerate(rows) if r['st'] == 1.0 and r['n'] >= 1]
    qs = sorted(fit_i, key=lambda i: pred[i]); m = len(qs) // 5
    print('calibration (fit players, fifths by chance): predicted → played')
    for a in range(5):
        g = qs[a * m:(a + 1) * m if a < 4 else len(qs)]
        print(f'  {sum(pred[i] for i in g) / len(g):.2f} → {sum(pl[i] for i in g) / len(g):.2f}  (n={len(g)})')
    # what it does to the picks: mean points of the top K by (base × chance) against base × status chance, per round, same K
    def top(score, k, cap=None):
        out = []
        for rd in rounds:
            idx = [i for i, r in enumerate(rows) if r['r'] == rd and (cap is None or r['price'] <= cap)]
            idx.sort(key=lambda i: -score[i]); out.append(sum(rows[i]['act'] for i in idx[:k]) / len(idx[:k]))
        return out
    s_old = [r['base'] * r['st'] for r in rows]; s_new = [r['base'] * new[i] for i, r in enumerate(rows)]
    print('mean points of the top picks by projection (no win adjustment), old chance → new chance, gain ± 1 standard error over rounds:')
    for name, k, cap in (('top 5', 5, None), ('top 10', 10, None), ('top 30', 30, None), ('top 10, 8 cr or less', 10, 8), ('top 10, 6 cr or less', 10, 6)):
        a, b = top(s_old, k, cap), top(s_new, k, cap); d = [y - x for x, y in zip(a, b)]
        mu = sum(d) / len(d); se = math.sqrt(sum((v - mu) ** 2 for v in d) / (len(d) - 1) / len(d)) if len(d) > 1 else float('nan')
        print(f'  {name:22} {sum(a) / len(a):5.1f} → {sum(b) / len(b):5.1f}  {mu:+.2f} ± {se:.2f}')


if __name__ == '__main__':
    main()
