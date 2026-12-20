#!/usr/bin/env python3
"""Build data.json for the Fazani Round Planner from FantaSheet; EuroLeague scores come from the official box scores.

Usage: python3 -I elbuild.py <work_dir> <old_data.json or -> <out_data.json>
Downloads go into <work_dir>/pages (keep it separate from this script's folder).
The daily report's fields (see carried()) and squad are carried over from the old data.json; edit them afterwards.

       python3 -I elbuild.py --history <data.json> <history_dir>
Run on the finished data.json: saves history/round-N.json before the deadline and fills its actuals after the round.

       python3 -I elbuild.py --alerts <previous data.json> <data.json>
Run on the finished data.json: writes `alerts`, the players whose status changed since the previous one.
When the previous one is from the same day, its alerts are kept (the deadline-day afternoon check).
"""
import sys, os, re, json, html, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor

BASE = "https://euroleague.fantasheet.com"
TEAMS = {1:"EFS",2:"MIL",3:"BJK",4:"CZV",5:"DUB",6:"BAR",7:"BAY",8:"FBT",9:"HTA",10:"KBA",
         11:"ASV",12:"MTA",13:"OLY",14:"PAO",15:"PBB",16:"PAR",17:"RMB",18:"VAL",19:"VIR",20:"ZAL"}
SHORT = {'Efes':'EFS','Baskonia':'KBA','Villeurbanne':'ASV','Maccabi':'MTA','Olympiacos':'OLY','Panathinaikos':'PAO',
         'Paris':'PBB','Partizan':'PAR','Madrid':'RMB','Valencia':'VAL','Virtus':'VIR','Milan':'MIL','Žalgiris':'ZAL',
         'Beşiktaş':'BJK','Red Star':'CZV','Dubai':'DUB','Barça':'BAR','Bayern':'BAY','Fenerbahçe':'FBT','Hapoel':'HTA'}
DOMESTIC = {'RMB':'ACB','BAR':'ACB','VAL':'ACB','KBA':'ACB','FBT':'BSL','EFS':'BSL','BJK':'BSL','OLY':'GBL','PAO':'GBL',
            'CZV':'ABA','PAR':'ABA','DUB':'ABA','MTA':'Israel','HTA':'Israel','MIL':'LBA','VIR':'LBA','BAY':'BBL',
            'PBB':'LNB','ASV':'LNB','ZAL':'LKL'}
MON = {'Sept':9,'Sep':9,'Oct':10,'Nov':11,'Dec':12,'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Aug':8}
N = r'(-?[\d.]+)'
FULL = ['Anadolu Efes Istanbul','Kosner Baskonia Vitoria-Gasteiz','LDLC ASVEL Villeurbanne','Maccabi Playtika Tel Aviv','Maccabi Rapyd Tel Aviv',
        'Olympiacos Piraeus','Panathinaikos AKTOR Athens','Paris Basketball','Partizan Mozzart Bet Belgrade','Real Madrid','Valencia Basket',
        'Virtus Segafredo Bologna','Virtus Bologna','EA7 Emporio Armani Milano','Armani Olimpia Milan','Žalgiris Kaunas','Beşiktaş Istanbul',
        'Crvena Zvezda Meridianbet Belgrade','Dubai Basketball','FC Barcelona','FC Bayern Munich','Fenerbahçe Tarfin Istanbul','Hapoel IBI Tel Aviv']

def date(d):
    dd, m = d.split(); mo = MON[m]; y = 2026 if mo >= 8 else 2027
    return f'{y}-{mo:02d}-{int(dd):02d}'
def num(s):
    s = s.replace('±','').replace('−','-').replace('+','').replace(' ','').replace('%','')
    try: return float(s)
    except ValueError: return None
def txt(p):
    t = open(p, encoding='utf-8', errors='replace').read()
    t = re.sub(r'<script.*?</script>', '', t, flags=re.S)
    t = re.sub(r'<style.*?</style>', '', t, flags=re.S)
    t = t.replace('<!-- -->', '')
    t = re.sub(r'<[^>]+>', '|', t)
    t = html.unescape(t)
    return re.sub(r'(\s*\|\s*)+', ' | ', t)
def flat(t): return re.sub(r'\s+', ' ', t.replace(' | ', ' '))

def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 2000: return path
    r = subprocess.run(['curl','-sS','-L','--max-time','40','-o',path,url])
    return path if r.returncode == 0 else None

def parse_log(t, domestic=False):
    gl = t[t.find('PIR pub. Box'):t.find('Totals (')]
    gl = gl.replace(' * ', ' ')  # '*' after a provisional credit change shifted the row and mixed games
    out = []
    for g in re.finditer(r'(\d{1,2} \w+) (.+?) \1 · ([WL]) (\d+)–(\d+) (.+?) (✈️ )?[WL] \d+–\d+ '+N+' '+N+' '+N+r' (\S+) '+N+r' (\S+) (\S+) (\S+) '+N+' '+N+' '+N+' '+N+' '+N+' '+N+' '+N+' '+N+' '+N+' '+N+' ', gl):
        opp = g.group(2) if domestic else SHORT.get(g.group(2), g.group(2))
        cr = num(g.group(11)) if g.group(11) not in ('-', '—') else None
        out.append({'d':date(g.group(1)),'opp':opp,'ha':'A' if g.group(7) else 'H','res':f'{g.group(3)} {g.group(4)}-{g.group(5)}',
                    'min':num(g.group(8)),'pts':int(num(g.group(9))),'fpt':num(g.group(10)),'pir':num(g.group(12)),'cr':cr,
                    'reb':num(g.group(16)),'stl':num(g.group(21)),'tov':num(g.group(22)),'ast':num(g.group(23)),'blk':num(g.group(24))})
    # Since 29 Oct 2026 FantaSheet fills the shooting and rebound columns with the same dummy cells for every game
    # ("8/12 3 1/4 5 2 …"), so the row above no longer matches. Read the columns that are still real (minutes, points,
    # FPT, credit change, PIR) and leave the box-score detail empty rather than take the dummy numbers.
    short = []
    for g in re.finditer(r'(\d{1,2} \w+) (.+?) \1 · ([WL]) (\d+)–(\d+) (.+?) (✈️ )?[WL] \d+–\d+ '+N+' '+N+' '+N+r' (\S+) '+N+r' .*?Full box score', gl):
        opp = g.group(2) if domestic else SHORT.get(g.group(2), g.group(2))
        cr = num(g.group(11)) if g.group(11) not in ('-', '—') else None
        short.append({'d':date(g.group(1)),'opp':opp,'ha':'A' if g.group(7) else 'H','res':f'{g.group(3)} {g.group(4)}-{g.group(5)}',
                      'min':num(g.group(8)),'pts':int(num(g.group(9))),'fpt':num(g.group(10)),'pir':num(g.group(12)),'cr':cr,
                      'reb':None,'stl':None,'tov':None,'ast':None,'blk':None})
    return short if len(short) > len(out) else out

def parse_player(f, team_code):
    t = flat(txt(f))
    pid = int(os.path.basename(f).split('.')[0])
    seg = re.search(r'EuroLeague ?2026-27 EuroLeague (.+?) ☆', t).group(1)
    for full in FULL:
        k = seg.find(full)
        if k >= 0: seg = seg[k+len(full):]; break
    name = re.sub(r'#\d+|🔥|🧊', '', seg).strip()
    pm_ = re.search(r'☆ ⇄ Fantasy (Guard|Forward|Center)(.*?) (?:Pop|Price)', t)
    pos = {'Guard':'G','Forward':'F','Center':'C'}[pm_.group(1)]
    sm = re.search(r'\b(Out|Doubtful|Questionable|Day to day|Injured)\b', pm_.group(2))
    status = ('Out' if 'Out' in pm_.group(2) else sm.group(1)) if sm else None
    # ownership: share of fantasy teams holding him, and its change since last round
    po = re.search(r'Pop ([\d.]+) ?%(?: ?([▲▼]) ?([\d.]+))?', t)
    pop = num(po.group(1)) if po else None
    pop_chg = (-1 if po.group(2) == '▼' else 1) * num(po.group(3)) if po and po.group(2) else None
    m = re.search(r'Price \? '+N+r'( \( ?([+−-]) ?([\d.]+) ?\))?', t)
    price = num(m.group(1)) if m else None
    chg = num(m.group(3)+m.group(4)) if m and m.group(2) else None
    hist = re.findall(r'([\d.]+) ([+−±-]?[\d.]+) After R(\d+)', t)
    if chg is None and hist: chg = num(hist[-1][1])
    fm = re.search(r'FPT / game \? '+N, t); pm = re.search(r'PIR / game \? '+N, t)
    ss = t[t.find('Season stats'):t.find('Game log')]
    gp = re.search(r'GP (\d+)', ss); gp = int(gp.group(1)) if gp else 0
    def st(k):
        m = re.search(k+r' \( ?\d+ GP ?\) '+N, ss); return num(m.group(1)) if m else None
    nx = re.search(r'Next game R(\d+) · (vs|@) (.+?) · (\d+ \w+)', t)
    nxt = {'opp':SHORT.get(nx.group(3)),'ha':'H' if nx.group(2)=='vs' else 'A','date':date(nx.group(4)),'round':int(nx.group(1))} if nx else None
    p25 = re.search(r'Last season · EuroLeague 2025-26 .*?PIR (?:avg )?'+N, t)
    return {'id':pid,'status':status,'name':name,'short':name.split()[-1] if not name.split()[-1].rstrip('.') in ('Jr','III','II') else name.split()[-2],
            'team':team_code,'pos':pos,'price':price,'chg':chg,'gp':gp,
            'fpt':num(fm.group(1)) if fm else None,'pir':num(pm.group(1)) if pm else None,
            'min':st('MIN'),'pts':st('PTS'),'reb':st('REB'),'ast':st('AST'),
            'log':parse_log(t),'next':nxt,'hist':[[int(r_),num(p_),num(c_)] for p_,c_,r_ in hist],
            'start':num(re.search(r'([\d.]+) Start', t).group(1)) if re.search(r'([\d.]+) Start', t) else None,'pir2526':num(p25.group(1)) if p25 else None,
            'pop':pop,'popChg':pop_chg}

def parse_domestic(f):
    t = flat(txt(f))
    return parse_log(t, domestic=True)

def parse_team(f):
    t = txt(f)
    ids = []
    for m in re.finditer(r'href="/players/(\d+)-([^"?#]+)"', open(f, encoding='utf-8').read()):
        if (int(m.group(1)), m.group(2)) not in ids: ids.append((int(m.group(1)), m.group(2)))
    s = t[t.find('Price gap |'):]
    # Price | Δ Price | Rise % | xPTS. Once he has played this round, FantaSheet marks the price change "est." in a cell of its
    # own; without the optional (?:est\. \| ) the Rise % was read as xPTS (#66: Bryant 53 instead of 21.1)
    R = re.compile(r'☆ \| ⇄ \| (.+?) \| (?:[🔥🧊] \| )?(.+?) \| (?:[🔥🧊] \| )?([GFC]) \| \3 \| ([\d.]+) \| ([^|]+?) \| (?:est\. \| )?([^|]+?) \| ([^|]+?) \|')
    rows = {}
    for m in R.finditer(s):
        rows[m.group(2).strip()] = {'rise':num(m.group(6)),'xpts':num(m.group(7))}
    return ids, rows

def parse_team_stats(f):
    t = flat(txt(f))
    out = {}
    names = {'Olympiacos':'OLY','Valencia':'VAL','Panathinaikos':'PAO','Real Madrid':'RMB','Madrid':'RMB','Barça':'BAR','Barcelona':'BAR',
             'Fenerbahçe':'FBT','Efes':'EFS','Anadolu Efes':'EFS','Beşiktaş':'BJK','Red Star':'CZV','Crvena Zvezda':'CZV','Dubai':'DUB',
             'Bayern':'BAY','Hapoel':'HTA','Maccabi':'MTA','Milan':'MIL','Partizan':'PAR','Paris':'PBB','Villeurbanne':'ASV','ASVEL':'ASV',
             'Virtus':'VIR','Žalgiris':'ZAL','Baskonia':'KBA'}
    for m in re.finditer(r'\b\d{1,2} (\S+(?: \S+)?) (\d+) ([\d.]+) ([+−-]\d+) % ([\d.]+) ([+−-]\d+) % ([\d.]+) ([+−-]\d+) % ([\d.]+) ([+−-]\d+) % ([\d.]+) ([+−-]\d+) %', t):
        nm = m.group(1)
        code = names.get(nm) or names.get(nm.split()[-1]) or names.get(nm.split()[0])
        if code and code not in out:
            out[code] = {'pir_allowed':num(m.group(5)),'vs_g':num(m.group(8)),'vs_f':num(m.group(10)),'vs_c':num(m.group(12))}
    return out

def parse_coaches(f):
    t = txt(f)
    i = t.find('Coaches'); s = t[i:]
    out = []
    for m in re.finditer(r'\| ([^|]+?) \| ([^|]+?) \| ([\d.]+) \| ([\d.]+) \| ([+−±-]?[\d.]+) \| (-?\d+)(?= \|)', s):
        out.append({'name':m.group(1).strip(),'teamname':m.group(2).strip(),'price':num(m.group(4)),'chg':num(m.group(5)),'pts':int(m.group(6))})
    return out


SOFA = "https://api.sofascore.com/api/v1"
SOFA_Q = {'ASV':'ASVEL','BAR':'Barcelona','BAY':'Bayern','BJK':'Besiktas','CZV':'Crvena zvezda','DUB':'Dubai','EFS':'Anadolu Efes',
          'FBT':'Fenerbahce','HTA':'Hapoel Tel Aviv','KBA':'Baskonia','MIL':'Olimpia Milano','MTA':'Maccabi Tel Aviv','OLY':'Olympiacos',
          'PAO':'Panathinaikos','PAR':'Partizan','PBB':'Paris Basketball','RMB':'Real Madrid','VAL':'Valencia Basket','VIR':'Virtus Bologna','ZAL':'Zalgiris'}
def sget(path):
    r = subprocess.run(['curl','-sS','--max-time','30','-A','Mozilla/5.0',SOFA+path], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {}
def norm(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z ]', '', s).split()
# Official EuroLeague box scores: the source for every EuroLeague score (PIR, minutes, points).
# Only the current round's games are read; older games come from FantaSheet's game log.
EL_API = 'https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/games'
EL_BOX = 'https://live.euroleague.net/api/Boxscore?seasoncode=E2026&gamecode='
EL_CODE = {'BAS':'KBA','BES':'BJK','IST':'EFS','MAD':'RMB','MUN':'BAY','PAM':'VAL','PAN':'PAO','PRS':'PBB','RED':'CZV','TEL':'MTA','ULK':'FBT'}

def el_name(s):
    return [w for w in norm(s.replace(',', ' ').replace('-', ' ')) if w not in ('jr', 'ii', 'iii', 'iv')]

# Pace (#28): possessions per game, from the official box scores' team totals. Fast games make more PIR for everyone.
def possessions(tot):
    """A team's possessions in one game: shots + 0.44 x free throws - offensive rebounds + turnovers."""
    return (tot['FieldGoalsAttempted2'] + tot['FieldGoalsAttempted3'] + 0.44 * tot['FreeThrowsAttempted']
            - tot['OffensiveRebounds'] + tot['Turnovers'])

def pace_games(pages):
    """[(date, club, possessions, opponent's possessions)] for every finished EuroLeague game of the season."""
    f = get(EL_API, os.path.join(pages, 'el_games.json'))
    try: games = [g for g in json.load(open(f))['data'] if g.get('played')]
    except Exception: return []
    def box(g):
        return g, get(EL_BOX + str(g['gameCode']), os.path.join(pages, f"el_box{g['gameCode']}.json"))
    with ThreadPoolExecutor(8) as ex: boxes = list(ex.map(box, games))
    out = []
    for g, bf in boxes:
        try: a, b = (possessions(s['totr']) for s in json.load(open(bf))['Stats'])
        except Exception: continue
        loc, road = (EL_CODE.get(g[s]['club']['code'], g[s]['club']['code']) for s in ('local', 'road'))
        d = g['date'][:10]
        out += [(d, loc, a, b), (d, road, b, a)]
    return out

def coach_name(s):
    """'BANCHI, LUCA' (the official box score) -> 'Luca Banchi'."""
    last, _, first = (s or '').partition(',')
    return ' '.join(w.capitalize() for w in (first + ' ' + last).split())

def bench_coach(names):
    """The club's head coach from its box scores, oldest game first: the name on its last two games when they agree.
    One game is not enough: an assistant stands in for a game (Milan's game 136). None when they differ."""
    names = [n for n in names if n]
    return coach_name(names[-1]) if len(names) >= 2 and names[-1] == names[-2] else None

def official_coaches(pages):
    """{club: head coach} from the official box scores of the finished games. FantaSheet's coach table keeps a name
    after the club has changed coach (Milan: Poeta, when Banchi had coached it for weeks)."""
    f = get(EL_API, os.path.join(pages, 'el_games.json'))
    try: games = sorted((g for g in json.load(open(f))['data'] if g.get('played')), key=lambda g: g['date'])
    except Exception: return {}
    by = {}
    for g in games:
        try: stats = json.load(open(os.path.join(pages, f"el_box{g['gameCode']}.json")))['Stats']
        except Exception: continue
        for side, s in zip(('local', 'road'), stats):
            by.setdefault(EL_CODE.get(g[side]['club']['code'], g[side]['club']['code']), []).append(s.get('Coach'))
    return {c: n for c, n in ((c, bench_coach(v)) for c, v in by.items()) if n}

def pace_table(games, before):
    """{club: {pace, pace_for, pace_allowed, pace_gp}} from the games played before the date. pace is the average game
    (both teams' possessions over two); pace_for and pace_allowed are the club's own and its opponents' possessions."""
    by = {}
    for d, club, own, opp in games:
        if d < before: by.setdefault(club, []).append((own, opp))
    r = lambda v: round(v, 1)
    return {c: {'pace': r(sum(a + b for a, b in g) / 2 / len(g)), 'pace_for': r(sum(a for a, _ in g) / len(g)),
                'pace_allowed': r(sum(b for _, b in g) / len(g)), 'pace_gp': len(g)} for c, g in by.items()}

def add_pace(defence, games, before):
    """Pace into each club's defence entry, so the history snapshot of the round carries it too."""
    for c, v in pace_table(games, before).items():
        if c in defence: defence[c].update(v)

def pace_hist(games, deadlines):
    """{round: {club: pace}} as it stood before each round's deadline, for the rounds whose snapshot has no pace
    (history files are never rewritten, so the scorecard reads these instead)."""
    return {n: {c: v['pace'] for c, v in pace_table(games, d).items()} for n, d in deadlines.items()}

def official_games(pages):
    """{(date, club): [(name words, line)]} for the finished games of the current round (the latest round with a game played).
    Older games do not change, so they stay as FantaSheet's game log has them."""
    f = get(EL_API, os.path.join(pages, 'el_games.json'))
    try: games = [g for g in json.load(open(f))['data'] if g.get('played')]
    except Exception: return {}
    if not games: return {}
    rnd = max(g['round'] for g in games)
    games = [g for g in games if g['round'] == rnd]
    def box(g):
        return g, get(EL_BOX + str(g['gameCode']), os.path.join(pages, f"el_box{g['gameCode']}.json"))
    with ThreadPoolExecutor(8) as ex: boxes = list(ex.map(box, games))
    out = {}
    for g, bf in boxes:
        try: stats = json.load(open(bf))['Stats']
        except Exception: continue
        loc, road = (EL_CODE.get(g[s]['club']['code'], g[s]['club']['code']) for s in ('local', 'road'))
        ls, rs = g['local']['score'], g['road']['score']
        d = g['date'][:10]
        for side, club, opp, ha, win in ((0, loc, road, 'H', ls > rs), (1, road, loc, 'A', rs > ls)):
            players = []
            for x in stats[side]['PlayersStats']:
                m = re.match(r'(\d+):(\d+)', str(x.get('Minutes') or ''))
                if not m: continue  # DNP
                pir = x['Valuation']
                players.append((el_name(x['Player']), {'d': d, 'opp': opp, 'ha': ha, 'res': f"{'W' if win else 'L'} {ls}-{rs}",
                    'min': round(int(m.group(1)) + int(m.group(2)) / 60, 1), 'pts': x['Points'], 'pir': float(pir),
                    'fpt': round(pir + (abs(pir) / 10 if win else 0), 1), 'reb': float(x['TotalRebounds']), 'stl': float(x['Steals']),
                    'tov': float(x['Turnovers']), 'ast': float(x['Assistances']), 'blk': float(x['BlocksFavour']), 'src': 'official'}))
            out[(d, club)] = players
    return out

def official_next(games):
    """{club: [upcoming game]} from the official schedule's unplayed games, in Banja Luka time, shaped like teamNext's
    Sofascore games (EuroLeague only)."""
    from zoneinfo import ZoneInfo
    tz, out = ZoneInfo('Europe/Sarajevo'), {}
    for g in sorted((g for g in games if not g.get('played')), key=lambda g: g['utcDate']):
        dt = datetime.datetime.fromisoformat(g['utcDate'].replace('Z', '+00:00')).astimezone(tz)
        loc, road = (EL_CODE.get(g[s]['club']['code'], g[s]['club']['code']) for s in ('local', 'road'))
        for club, opp, side, ha in ((loc, road, 'road', 'H'), (road, loc, 'local', 'A')):
            out.setdefault(club, []).append({'d': dt.date().isoformat(), 't': dt.strftime('%H:%M'), 'comp': f"EuroLeague R{g['round']}",
                                             'el': True, 'opp': g[side]['club']['name'], 'ha': ha, 'oc': opp})
    return out

def el_next(official, n=5):
    """{club: its next n EuroLeague games} from official_next(), for the Coaches page's Next 5 games (#63): round, date,
    tip-off (Banja Luka time), opponent's code, H or A. A game already played is not in the official list."""
    out = {}
    for club, gs in official.items():
        lst = []
        for g in gs:
            m = re.search(r'R(\d+)$', g.get('comp', ''))
            if m and g.get('oc'): lst.append({'r': int(m.group(1)), 'd': g['d'], 't': g['t'], 'oc': g['oc'], 'ha': g['ha']})
        out[club] = lst[:n]
    return out

def official_dates(fixtures, elNext, rnd, elSeason=None):
    """FantaSheet's next-game date can lag a moved game (Round 15: KBA–MTA and VIR–PAR shown on Fri 4 Dec, official Thu 3 Dec
    21:00), and then the game has no tip-off time and the wrong turn. Where the official schedule (el_next) has the same
    home/away game in this round, its date and tip-off win. Changes `fixtures` in place; returns the games it changed.
    el_next lists only games not yet played, so once the moved game is played (Round 15, Thu 3 Dec 21:00) it is gone from
    there while FantaSheet still shows it on the wrong day; the season schedule (el_season) keeps played games, so it is
    asked next (the site then showed those two games on Fri 4 Dec with no time, though they had been played).
    FantaSheet can also have home and away the wrong way round (Round 17: PAR–EFS on Wed 16 Dec, official EFS–PAR on Tue
    15 Dec 18:15); then the official game wins whole, home and away too."""
    moved = []
    def official(h, a):
        o = next((g for g in (elNext or {}).get(h, []) if g.get('r') == rnd and g.get('oc') == a and g.get('ha') == 'H'), None)
        return o or next((dict(d=g.get('d'), t=g.get('t')) for g in elSeason or [] if g.get('r') == rnd and g.get('h') == h and g.get('a') == a), None)
    for f in fixtures:
        h, a = f[1], f[2]
        o = official(h, a)
        if not o and official(a, h): h, a = a, h; o = official(h, a)
        if not o or not o.get('d'): continue
        new = [o['d'], h, a] + ([o['t']] if o.get('t') else f[3:4] if (o['d'], h) == (f[0], f[1]) else [])
        if (o['d'], h) != (f[0], f[1]): moved.append(f'{h}-{a}')
        f[:] = new
    return moved

def el_season(games):
    """The whole season's EuroLeague schedule for the Teams tab's round arrows: one row a game, by round, then tip-off.
    r: round; d, t: date and tip-off in Banja Luka time (t None until the league confirms the hour); h, a: home and away
    club codes; s: the final score, home first ("92–77"), once played."""
    from zoneinfo import ZoneInfo
    tz, out = ZoneInfo('Europe/Sarajevo'), []
    for g in sorted(games, key=lambda g: (g['round'], g['utcDate'])):
        dt = datetime.datetime.fromisoformat(g['utcDate'].replace('Z', '+00:00')).astimezone(tz)
        h, a = (EL_CODE.get(g[s]['club']['code'], g[s]['club']['code']) for s in ('local', 'road'))
        row = {'r': g['round'], 'd': dt.date().isoformat(), 't': dt.strftime('%H:%M') if g.get('confirmedHour', True) else None, 'h': h, 'a': a}
        if g.get('played'): row['s'] = f"{g['local']['score']}–{g['road']['score']}"
        out.append(row)
    return out

def fill_next(team_next, times, official):
    """When Sofascore gave a club no EuroLeague game (it refuses requests some days), use the official schedule's.
    Tip-off times missing from Sofascore come from it too. Returns the clubs filled."""
    filled = []
    for club, gs in official.items():
        if not any(g.get('el') for g in team_next.get(club) or []):
            team_next[club] = gs[:3]; filled.append(club)
        for g in gs: times.setdefault(g['d'] + '|' + club, g['t'])
    return filled

def find_line(name, lines):
    """His line among one club's players in one game: same name words, else same surname and first initial, else a unique surname."""
    w = el_name(name)
    for ow, line in lines:
        if set(ow) == set(w): return line
    last = w[-1] if w else ''
    hits = [(ow, line) for ow, line in lines if last in ow]
    for ow, line in hits:
        if any(o[0] == w[0][0] for o in ow if o != last): return line
    return hits[0][1] if len(hits) == 1 else None

def apply_official(players, games):
    """Put the official numbers into each player's game log for the games read (replacing FantaSheet's row of that day)."""
    used = 0
    for p in players:
        log = {g['d']: g for g in p.get('log', [])}
        for (d, club), lines in games.items():
            if club != p['team']: continue
            line = find_line(p['name'], lines)
            if not line: continue
            fs = log.get(d, {})
            log[d] = dict(line, cr=fs.get('cr'))
            used += 1
        p['log'] = sorted(log.values(), key=lambda g: g['d'], reverse=True)
    return used

def sofa_team_id(code, cache):
    if code in cache: return cache[code]
    d = sget('/search/teams?q=' + SOFA_Q[code].replace(' ', '%20'))
    for r in d.get('results', []):
        e = r.get('entity', {})
        if e.get('sport', {}).get('slug') == 'basketball' and e.get('gender', 'M') == 'M' and not re.search(r'U\d|Women|II\b|B$', e.get('name','')):
            cache[code] = e['id']; return e['id']
    return None
COMP = {'ACB':'Liga ACB','LBA':'Lega A Basket','GBL':'Stoiximan GBL','ABA':'AdmiralBet ABA League','LNB':'France Pro A',
        'BBL':'Germany BBL','LKL':'Betsafe-LKL','BSL':'Turkish Basketball Super League','Israel':'Israeli Basketball Super League'}
DOM_ROW = re.compile(r'(\d{1,2} [A-Z][a-z]+) (.+?) \1 · ([WL]) (\d+)–(\d+) (.+?) (✈️ )?[WL] \d+–\d+ '
                     r'([\d.]+) ([−-]?\d+) ([−-]?[\d.]+) (\S+) (~ ?)?([−-]?[\d.]+)(?= )')
def parse_dom(t):
    """A player's domestic game log from FantaSheet's ?phase=domestic page (flat text): date, opponent, result,
    minutes, points and PIR. Rebounds and assists on that page are placeholders for visitors without an account,
    so they are not read. PIR marked "~" is approximate (blocks against not published)."""
    if 'Domestic stats' not in t: return []
    gl = t[t.find('Game log'):t.find('Totals (')]
    out = []
    for g in DOM_ROW.finditer(gl):
        out.append({'d': date(g.group(1)), 'opp': g.group(2), 'oppFull': g.group(6), 'ha': 'A' if g.group(7) else 'H',
                    'win': g.group(3) == 'W', 'hs': int(g.group(4)), 'as': int(g.group(5)),
                    'min': num(g.group(8)), 'pts': int(num(g.group(9))), 'pir': num(g.group(13)), 'approx': bool(g.group(12))})
    return out

def fs_domestic(players, since):
    """Domestic (non-EuroLeague) games since `since` for the 20 clubs, from each player's FantaSheet domestic game log.
    A club's game list is the union of its players' logs; a player with EuroLeague games who is missing from a game
    his club played is marked absent (rested or left out)."""
    clubs = {}
    for p in players:
        for g in p.pop('domLog', []) or []:
            if g['d'] < since: continue
            k = (g['d'], g['opp'])
            clubs.setdefault(p['team'], {}).setdefault(k, g)
            p['dom'].append({'d': g['d'], 'comp': COMP[p['domLeague']], 'opp': g['oppFull'], 'ha': g['ha'],
                             'res': ('W' if g['win'] else 'L') + f" {g['hs']}-{g['as']}", 'min': g['min'], 'pts': g['pts'],
                             'reb': None, 'ast': None, 'pir': g['pir'], 'approx': g['approx'], 'dnp': not g['min'], 'key': k})
    games = []
    for code, gs in clubs.items():
        comp = COMP[DOMESTIC[code]]
        for (d, opp), g in gs.items():
            games.append({'d': d, 'comp': comp, 'team': code, 'opp': g['oppFull'], 'ha': g['ha'],
                          'score': f"{g['hs']}–{g['as']}", 'result': 'W' if g['win'] else 'L'})
            for p in players:
                if p['team'] != code or not p.get('gp') or any(x['key'] == (d, opp) for x in p['dom']): continue
                p['dom'].append({'d': d, 'comp': comp, 'opp': g['oppFull'], 'ha': g['ha'],
                                 'res': ('W' if g['win'] else 'L') + f" {g['hs']}-{g['as']}", 'min': 0, 'pts': 0,
                                 'reb': None, 'ast': None, 'pir': None, 'dnp': True, 'absent': True, 'key': (d, opp)})
    for p in players:
        for x in p['dom']: x.pop('key', None)
        p['dom'].sort(key=lambda x: x['d'], reverse=True)
    return sorted(games, key=lambda x: (x['d'], x['team']), reverse=True)

def carried(old):
    """The parts of data.json the daily report writes; this script can't produce them, so they pass through as they are."""
    return {
        'results': old.get('results', []), 'news': old.get('news', []), 'report': old.get('report', {}),
        # free-trade windows for this round and the next; the planner sets its switch from it
        'tradeWindow': old.get('tradeWindow'),
        # the season's 6 free-trade window rounds with where they came from; null until a reliable source lists them
        'tradeWindows': old.get('tradeWindows'),
        # who is out or doubtful, for the "Watch before the deadline" card
        'injuries': old.get('injuries'),
    }

def trade_base(old, rnd):
    """The squad when round rnd's market opened: the one that played the round before. The planner counts the round's 4 trades
    from it, so trades already saved on My team count too. Taken from the last data.json of the round before, whose squad is
    the one saved while that round was played (no trades then); kept as it is for the rest of the round. None when unknown."""
    tb = old.get('tradeBase')
    if tb and tb.get('round') == rnd: return tb
    sq = old.get('squad') or {}
    if old.get('round') == (rnd or 0) - 1 and sq.get('players') and sq.get('coach'):
        if old.get('deadline') and old.get('updated', '') <= old['deadline']:
            print(f"WARNING tradeBase for round {rnd} from data of {old.get('updated')}, before round {old['round']}'s deadline: "
                  'trades saved after it are not in it')
        # its bank too: prices do not move during the market, so this squad plus this bank is the team value until the deadline
        bank = (old.get('lineup') or {}).get('bank')
        return {'round': rnd, 'players': list(sq['players']), 'coach': sq['coach'],
                **({'bank': round(float(bank), 1)} if bank is not None else {}), 'from': old.get('updated')}
    return None


def snapshot(data):
    """The inputs the planner projects a round from, as they stood before its deadline (history/round-N.json)."""
    keep = ('id', 'name', 'team', 'pos', 'price', 'status', 'xpts', 'rise', 'fpt', 'gp', 'next', 'pop')
    lineup = data.get('lineup') or {}
    return {
        'round': data.get('round'), 'deadline': data.get('deadline'), 'taken': data.get('updated'),
        'players': [{**{k: p.get(k) for k in keep},
                     'log': [{k: g.get(k) for k in ('d', 'fpt', 'min', 'opp', 'ha', 'res')} for g in p.get('log', [])[:5]]}
                    for p in data.get('players', [])],
        'defence': data.get('defence'), 'fixtures': data.get('fixtures'), 'coaches': data.get('coaches'),
        # each club's next two EuroLeague games: this round and the look-ahead round
        'teamNext': {c: [{k: v for k, v in g.items() if k != 'comp'} for g in gs if g.get('el')][:2]
                     for c, gs in (data.get('teamNext') or {}).items()},
        'tradeWindow': data.get('tradeWindow'), 'injuries': data.get('injuries'),
        'squad': {**(data.get('squad') or {}), **{k: lineup.get(k) for k in ('slots', 'cap', 'bank')}},
    }

def write_history(data, hist_dir):
    """Keep a record of each round: the snapshot on the first run on or before its deadline day, never overwritten."""
    os.makedirs(hist_dir, exist_ok=True)
    rnd, today = data.get('round'), data.get('updated')
    path = os.path.join(hist_dir, f'round-{rnd}.json')
    if rnd and data.get('deadline') and today <= data['deadline'] and not os.path.exists(path):
        save(path, snapshot(data))
        print(f'history: wrote {path}')
    for name in sorted(os.listdir(hist_dir)):
        if not re.fullmatch(r'round-\d+\.json', name): continue
        p = os.path.join(hist_dir, name)
        snap = json.load(open(p, encoding='utf-8'))
        if fill_played(snap, data):
            save(p, snap)
            print(f'history: the team he played in {p}')
        if fill_actual(snap, data):
            save(p, snap)
            print(f'history: actuals in {p}')

def fill_played(snap, data):
    """The team he played the round with (#109): his last save from the site between the round's deadline and its last game
    day. The snapshot is taken on the first run of deadline day, often before his trades are saved, so its squad can be the
    team before them. A newer save in the round replaces an older one; a save outside the round is another round's team.
    firstCap is the round's first captain, the armband at the first tip-off: the captain of a save made on deadline
    day (the first game day). A later save keeps it, because its cap is where the armband has moved to since. Without a
    deadline-day save there is no firstCap and the site takes the snapshot's squad, his last save before deadline day.
    Returns True when played changed."""
    fixtures, lineup, squad = snap.get('fixtures') or [], data.get('lineup') or {}, data.get('squad') or {}
    saved = lineup.get('updated')
    if not fixtures or not saved or not snap.get('deadline') or not squad.get('players'): return False
    if not snap['deadline'] <= saved <= max(f[0] for f in fixtures): return False
    if (snap.get('played') or {}).get('updated', '') > saved: return False
    played = {'players': list(squad['players']), 'coach': squad.get('coach'),
              **{k: lineup.get(k) for k in ('slots', 'cap', 'bank', 'updated')}}
    first = lineup.get('cap') if saved == snap['deadline'] else (snap.get('played') or {}).get('firstCap')
    if first is not None: played['firstCap'] = first
    if snap.get('played') == played: return False
    snap['played'] = played
    return True

def fill_actual(snap, data):
    """After the round's last game day, add what happened: each player's FPT, minutes and credit change (None = did not play)
    and each coach's points. Parts already filled are left alone. Returns True when something was added."""
    fixtures = snap.get('fixtures') or []
    if not fixtures or data.get('updated') <= max(f[0] for f in fixtures): return False
    actual = snap.setdefault('actual', {'players': None, 'coaches': None})
    added = False
    if actual['players'] is None:
        day = {}  # club -> date of its game this round (one EuroLeague game a day, so the date finds it in the log)
        for d, h, a, *_ in fixtures: day[h] = day[a] = d
        now = {p['id']: p for p in data.get('players', [])}
        actual['players'] = {}
        for p in snap.get('players', []):
            if p['team'] not in day: continue
            g = next((g for g in now.get(p['id'], {}).get('log', []) if g['d'] == day[p['team']]), None)
            actual['players'][str(p['id'])] = {'fpt': g['fpt'], 'min': g['min'], 'cr': g.get('cr')} if g else None
        added = True
    # coaches[].last = points in [coachRound, the round before]
    back = (data.get('coachRound') or 0) - snap.get('round', 0)
    if actual['coaches'] is None and back in (0, 1):
        actual['coaches'] = {c['team']: c['last'][back] for c in data.get('coaches', []) if len(c.get('last', [])) > back}
        added = True
    return added

def round_schedule(fixtures, rnd, *before):
    """The round's fixtures, deadline and turns. `fixtures` come from each player's next game, so once a club has played this
    round its game is gone (its next game is next round's). Games of the same round in an earlier data.json or the history
    snapshot are kept, unless the club has a game in `fixtures` (moved); a game on the day it is played may come without its
    tip-off time, which is then taken from them too. Deadline = the round's first game day."""
    clubs = {c for f in fixtures for c in f[1:3]}
    keep, times = {}, {}
    for src in before:
        if not src or src.get('round') != rnd: continue
        for f in src.get('fixtures') or []:
            if len(f) > 3: times.setdefault(tuple(f[:3]), f[3])
            if f[1] not in clubs and f[2] not in clubs: keep.setdefault(tuple(f[:3]), list(f))
    fixtures = [f + [times[tuple(f)]] if len(f) == 3 and tuple(f) in times else f for f in fixtures]
    fixtures = sorted(fixtures + list(keep.values()))
    days = sorted({f[0] for f in fixtures})
    return fixtures, (days[0] if days else None), {d: datetime.date.fromisoformat(d).strftime('%a %-d %b') for d in days}


def xpts_jumps(players, snap, factor=2.0):
    """Players whose xPTS moved more than x2 from the round's deadline snapshot: a sign the team table was misread (#66).
    Values both under 5 are left out: a bench player going from 1 to 3 is noise."""
    was = {p['id']: p.get('xpts') for p in snap.get('players', [])}
    out = []
    for p in players:
        a, b = was.get(p['id']), p.get('xpts')
        if a and b and max(a, b) >= 5 and max(a, b) > factor * min(a, b): out.append(f"{p['name']} {a} → {b}")
    return out

def status_alerts(old, new):
    """Players whose status changed since the previous data.json: [{id, name, team, from, to, src, d, mine}].
    A player's status is his entry in the daily report's injury list, else his FantaSheet flag, else Available.
    Older data has no injury list (None); then only the FantaSheet flags are compared."""
    use_inj = old.get('injuries') is not None and new.get('injuries') is not None
    def status(p, data):
        e = next((x for x in data.get('injuries') or [] if x.get('name') == p['name'] and x.get('team') == p['team']), None)
        if use_inj and e: return e.get('status'), e.get('src') or 'Injury report'
        if p.get('status'): return p['status'], 'FantaSheet'
        return 'Available', 'No longer listed'
    before = {p['id']: p for p in old.get('players', [])}
    mine = set((new.get('squad') or {}).get('players') or [])
    out = []
    for p in new.get('players', []):
        if p['id'] not in before: continue
        (was, _), (now, src) = status(before[p['id']], old), status(p, new)
        if was != now:
            out.append({'id': p['id'], 'name': p['name'], 'team': p['team'], 'from': was, 'to': now, 'src': src,
                        'd': new.get('updated'), 'mine': p['id'] in mine})
    # a second run on the same day (the deadline-day afternoon check) keeps the morning's alerts:
    # a player who changed twice gets one alert from his morning status, and none if he is back where he was
    if old.get('updated') == new.get('updated'):
        for a in old.get('alerts') or []:
            later = next((x for x in out if x['id'] == a['id']), None)
            if later: later['from'] = a['from']
            else: out.append(a)
        out = [a for a in out if a['from'] != a['to']]
    return out

def save(path, obj):
    with open(path, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

def main():
    work, oldp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    pages = os.path.join(work, 'pages'); os.makedirs(pages, exist_ok=True)
    old = json.load(open(oldp)) if oldp != '-' and os.path.exists(oldp) else {}
    # teams
    with ThreadPoolExecutor(8) as ex:
        tfiles = list(ex.map(lambda tid: get(f'{BASE}/teams/{tid}', os.path.join(pages, f'team{tid}.html')), TEAMS))
    roster, xp = [], {}
    for tid, f in zip(TEAMS, tfiles):
        ids, rows = parse_team(f)
        for pid, slug in ids: roster.append((pid, slug, TEAMS[tid]))
        xp.update(rows)
    seen = set(); roster = [r for r in roster if not (r[0] in seen or seen.add(r[0]))]
    def fetch(r):
        pid, slug, _ = r
        a = get(f'{BASE}/players/{pid}-{slug}', os.path.join(pages, f'{pid}.html'))
        b = get(f'{BASE}/players/{pid}-{slug}?phase=domestic', os.path.join(pages, f'{pid}-dom.html'))
        return a, b
    with ThreadPoolExecutor(10) as ex: files = list(ex.map(fetch, roster))
    players, bad = [], []
    for (pid, slug, tc), (a, b) in zip(roster, files):
        try:
            p = parse_player(a, tc)
            p['dom'] = []
            p['domLeague'] = DOMESTIC[tc]
            try: p['domLog'] = parse_dom(flat(txt(b))) if b else []
            except Exception: p['domLog'] = []
            x = xp.get(p['name'])
            p['xpts'] = x['xpts'] if x else None
            p['rise'] = x['rise'] if x else None
            if p['price'] is None: continue
            if p['gp'] == 0 and p['price'] < 4.5: continue
            players.append(p)
        except Exception as e:
            bad.append((pid, slug, repr(e)[:80]))
    games = official_games(pages)
    print('official box scores (current round)', len(games) // 2, 'games, player lines used', apply_official(players, games))
    cache = old.get('sofaIds', {})
    since = (datetime.date.today() - datetime.timedelta(days=12)).isoformat()
    domgames = fs_domestic(players, since)
    if not domgames: print('WARNING: no domestic games found on FantaSheet in the last 12 days; the report must say domestic data is missing')
    # team defence
    sf = get(f'{BASE}/teams/stats', os.path.join(pages, 'teamstats.html'))
    defence = parse_team_stats(sf) if sf else {}
    # pace from every finished game; and as each past round's deadline saw it, for snapshots taken before pace existed
    pgames = pace_games(pages)
    add_pace(defence, pgames, '9999')
    hdir = os.path.join(os.path.dirname(os.path.abspath(oldp)) if oldp != '-' else '.', 'history')
    deadlines = {}
    for name in sorted(os.listdir(hdir)) if os.path.isdir(hdir) else []:
        m = re.fullmatch(r'round-(\d+)\.json', name)
        if not m: continue
        h = json.load(open(os.path.join(hdir, name), encoding='utf-8'))
        if h.get('deadline') and not any('pace' in v for v in (h.get('defence') or {}).values()): deadlines[int(m.group(1))] = h['deadline']
    print(f'pace: {len(pgames) // 2} games, {sum("pace" in v for v in defence.values())} clubs; past rounds {sorted(deadlines)}')
    # coaches from latest price-changes page
    rf = get(f'{BASE}/fantasy-rounds', os.path.join(pages, 'rounds.html'))
    rnums = sorted({int(x) for x in re.findall(r'/round-(\d+)/price-changes', open(rf, encoding='utf-8').read())}) if rf else []
    coaches = old.get('coaches', [])
    if rnums:
        last = rnums[-1]
        cf = get(f'{BASE}/round-{last}/price-changes', os.path.join(pages, f'pc{last}.html'))
        tn = {'Efes':'EFS','Madrid':'RMB','Beşiktaş':'BJK','Red Star':'CZV','Dubai':'DUB','Hapoel':'HTA','Maccabi':'MTA','Virtus':'VIR',
              'Fenerbahçe':'FBT','Olympiacos':'OLY','Baskonia':'KBA','Paris':'PBB','Bayern':'BAY','Milan':'MIL','Barça':'BAR',
              'Partizan':'PAR','Valencia':'VAL','Panathinaikos':'PAO','Villeurbanne':'ASV','Žalgiris':'ZAL'}
        parsed = [c for c in parse_coaches(cf) if c['teamname'] in tn] if cf else []
        if len(parsed) >= 18:
            prev = {c['team']: c for c in coaches}
            coaches = []
            for c in parsed:
                code = tn[c['teamname']]
                p0 = prev.get(code, {}).get('last', [])
                lastpts = [c['pts']] + (p0[:1] if p0 and old.get('coachRound') != last else p0[1:2])
                coaches.append({'name':c['name'],'team':code,'price':c['price'],'chg':c['chg'],'last':lastpts})
            old['coachRound'] = last
    # the coach's name is the official one: who sat on the club's bench in its last two EuroLeague games
    bench = official_coaches(pages)
    renamed = [f"{c['team']} {c['name']} -> {bench[c['team']]}" for c in coaches if bench.get(c['team']) and norm(bench[c['team']]) != norm(c['name'])]
    coaches = [{**c, 'name': bench[c['team']]} if bench.get(c['team']) and norm(bench[c['team']]) != norm(c['name']) else c for c in coaches]
    if renamed: print('coach names from the official box scores: ' + '; '.join(renamed))
    # fixtures from next games
    fx = {}
    for p in players:
        n = p.get('next')
        if not n or not n.get('opp'): continue
        h, a = (p['team'], n['opp']) if n['ha']=='H' else (n['opp'], p['team'])
        fx[(n['date'], h, a)] = n.get('round')
    rounds = sorted({r for r in fx.values() if r})
    nxt_round = rounds[0] if rounds else old.get('round')
    fixtures = sorted([[d, h, a] for (d, h, a), r in fx.items() if r == nxt_round])
    hp = os.path.join(os.path.dirname(os.path.abspath(outp)), 'history', f'round-{nxt_round}.json')
    snap = json.load(open(hp, encoding='utf-8')) if os.path.exists(hp) else {}
    # tip-off times for the next round + each club's upcoming fixtures (Europe/Sarajevo)
    times = {}; teamNext = {}; elNext = old.get('elNext'); elSeason = old.get('elSeason')  # kept from the last build if the official schedule fails
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo('Europe/Sarajevo')
        code_of = {tid: code for code, tid in cache.items()}  # Sofascore team id -> club code, for the opponent's code (oc)
        for code, tid in cache.items():
            evs = sget(f'/team/{tid}/events/next/0').get('events', [])
            lst = []
            for e in evs[:10]:
                tn = e.get('tournament', {}).get('name', '')
                dt = datetime.datetime.fromtimestamp(e['startTimestamp'], tz)
                home = e['homeTeam']['id'] == tid
                ot = e['awayTeam' if home else 'homeTeam']
                g = {'d': dt.date().isoformat(), 't': dt.strftime('%H:%M'), 'comp': re.sub(r',.*', '', tn),
                     'el': 'euroleague' in tn.lower(), 'opp': ot['name'], 'ha': 'H' if home else 'A'}
                if ot.get('id') in code_of: g['oc'] = code_of[ot['id']]
                lst.append(g)
                if 'euroleague' in tn.lower():
                    times.setdefault(dt.date().isoformat() + '|' + code, dt.strftime('%H:%M'))
            teamNext[code] = lst
    except Exception as ex:
        print('tip-off times failed', ex)
    try:
        sched = json.load(open(get(EL_API, os.path.join(pages, 'el_games.json'))))['data']
        official = official_next(sched)
        elNext = el_next(official)
        elSeason = el_season(sched)
        filled = fill_next(teamNext, times, official)
        if filled: print(f'WARNING: Sofascore gave no EuroLeague game for {len(filled)} clubs; used the official schedule:', ' '.join(sorted(filled)))
    except Exception as ex:
        print('WARNING: official schedule failed, next games and tip-off times may be missing', ex)
    moved = official_dates(fixtures, elNext, nxt_round, elSeason)
    if moved:
        print('fixtures: date or time taken from the official schedule for', ' '.join(moved))
        for p in players:  # his next game as the official schedule has it (date, home/away)
            n = p.get('next')
            if not n or n.get('round') != nxt_round: continue
            f_ = next((f_ for f_ in fixtures if p['team'] in f_[1:3] and n.get('opp') in f_[1:3]), None)
            if f_: n['date'], n['ha'] = f_[0], 'H' if f_[1] == p['team'] else 'A'
    for f_ in fixtures:
        t_ = times.get(f_[0] + '|' + f_[1]) or times.get(f_[0] + '|' + f_[2])
        if t_ and len(f_) == 3: f_.append(t_)
    fixtures, deadline, turns = round_schedule(fixtures, nxt_round, old, snap)
    # his team: squad.json next to data.json (written from the site's My team editor)
    squad, budget, lineup = old.get('squad'), old.get('budget', 99.6), old.get('lineup')
    sqp = os.path.join(os.path.dirname(os.path.abspath(oldp)) if oldp != '-' else '.', 'squad.json')
    if os.path.exists(sqp):
        sq = json.load(open(sqp, encoding='utf-8'))
        byid = {p['id']: p for p in players}
        squad = {'players': sq['players'], 'coach': sq['coach']}
        missing = [i for i in sq['players'] if i not in byid]
        cprice = next((c['price'] for c in coaches if c['team'] == sq['coach']), 0)
        budget = round(sum(byid[i]['price'] for i in sq['players'] if i in byid) + cprice + float(sq.get('bank', 0)), 1)
        lineup = {'slots': sq.get('slots'), 'cap': sq.get('cap'), 'bank': sq.get('bank', 0), 'updated': sq.get('updated')}
        print(f"squad.json from {sq.get('updated')}: value {budget}" + (f" missing ids {missing}" if missing else ''))
    data = {
        'updated': datetime.date.today().isoformat(), 'round': nxt_round, 'roundLabel': f'Round {nxt_round}',
        'deadline': deadline or old.get('deadline'), 'team': old.get('team','Boškovi Fazani'),
        'budget': budget, 'squad': squad, 'lineup': lineup, 'squadNote': old.get('squadNote',''),
        'turns': turns, 'fixtures': fixtures, 'players': players, 'coaches': coaches, 'defence': defence,
        'tradeBase': trade_base(old, nxt_round), 'paceHist': pace_hist(pgames, deadlines),
        'coachRound': old.get('coachRound'), 'domGames': domgames, 'sofaIds': cache, 'teamNext': teamNext, 'elNext': elNext, 'elSeason': elSeason,
        **carried(old),
    }
    json.dump(data, open(outp, 'w'), ensure_ascii=False, separators=(',',':'))
    print(f'domestic games {len(domgames)} (FantaSheet) lines {sum(len(p["dom"]) for p in players)} sofa ids {len(cache)}'); print(f'players {len(players)} roster {len(roster)} bad {len(bad)} fixtures {len(fixtures)} round {nxt_round} defence {len(defence)} coaches {len(coaches)} ownership {sum(p.get("pop") is not None for p in players)}')
    for b in bad[:15]: print('  bad', b)
    if snap:
        jumps = xpts_jumps(players, snap)
        if jumps: print(f'WARNING xPTS moved more than x2 since the deadline snapshot ({len(jumps)} players; FantaSheet table misread?):', '; '.join(jumps[:10]))

if __name__ == '__main__':
    if sys.argv[1:2] == ['--history']:
        write_history(json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3])
    elif sys.argv[1:2] == ['--alerts']:
        prev, cur = (json.load(open(f, encoding='utf-8')) for f in sys.argv[2:4])
        cur['alerts'] = status_alerts(prev, cur)
        save(sys.argv[3], cur)
        print(f"alerts: {len(cur['alerts'])} ({sum(a['mine'] for a in cur['alerts'])} in his squad)")
    else:
        main()
