"""Beat -> scene plan.  One plan per scene run; everything a template draws comes from the film
script (`film_script.json`) or, where the script only stores a `focus` number, from the data
below (typed from the repo's scene source for that type)."""
from __future__ import annotations

from . import timeline as T

HANDLERS: dict[str, object] = {}

# What each "host" beat sets up beside the presenter: the claim of that beat in one line.
EXHIBITS = {
    'open-3': ('THE UNCOMFORTABLE PART', 'AN INDUSTRY BUILT FOR PEOPLE 10X YOUR SIZE',
               '“you should set up a family office” — for most viewers, financially destructive', 'recoil'),
    'open-5': ('FIRST, DEFINITIONS', 'It’s not a portfolio. It’s a company.', 'what a family office actually is', 'nod'),
    'ch2-6': ('IN FAIRNESS', 'There is a real case for paying that premium.',
              'this channel doesn’t do one-sided arguments · the alternative has a hidden cost too', 'shrug'),
    'ch2-9': ('THE QUESTION', 'What if you don’t build the full version?', 'that’s where this video gets useful', 'nod'),
    'ch3-5': ('A THIRD STRUCTURE', 'The default for the $5M–$50M bracket.',
              'it didn’t exist in meaningful form fifteen years ago', 'nod'),
    'ch4-3': ('THE LADDER · BY ASSET LEVEL', 'The framework to save this video for.', 'four tiers, from $5M to $250M+', 'nod'),
    'ch4-10': ('NEXT', 'Co-investing.', 'the mechanism most likely to hurt an unprepared family', 'recoil'),
    'ch5-6': ('THE OTHER SIDE OF THE LEDGER', 'The part the co-investing brochures underweight.', None, 'recoil'),
    'ch5-11': ('MARKET CONTEXT', 'Has it been earning its place?', 'the last three years changed what “private markets” means for returns', 'nod'),
    'ch6-0': ('REMEMBER THE OPENING NUMBER', '29%', 'of the average family-office portfolio · private markets · the largest single asset class '
              'in the survey · RBC / Campden', 'nod'),
    'ch6-4': ('THE OTHER SIDE', 'Because the data has one.', None, 'shrug'),
    'ch7-4': ('BE SUSPICIOUS', 'It’s not the audited fact it’s usually presented as.',
              'be suspicious of any advisor who leads with it', 'shrug'),
    'ch7-6': ('GOOD GOVERNANCE', 'Three pillars — and they scale down.', 'you can run all three at twenty million', 'nod'),
    'close-0': ('THE TITLE QUESTION', 'What is “enough” for a family office?', None, 'nod'),
}
LADDER = [  # tier, structure, what you run, all-in cost
    ('$5M–$15M', 'the coordinated advisor network', '5–10 hrs a month · you are the quarterback', '0.5% – 0.8%', 'up'),
    ('$15M–$50M', 'the professionally coordinated VFO', '2–5 hrs a month · hire the quarterback', '0.6% – 1.25%', 'up'),
    ('$50M–$100M', 'the lean single-family office', 'fractional chief of staff + outsourced functions', '0.75% – 1.5%', 'gold'),
    ('$100M–$250M+', 'the real SFO conversation', 'control and complexity — not survival', 'the J.P. Morgan math works for you', 'gold'),
]
WAYS = [  # number, name, tag line, control / terms, the cost, the risk
    ('01', 'SINGLE-DEAL SPVs', 'maximum control', 'terms agreed deal by deal', 'the cost: administrative sprawl — dozens of entities', None),
    ('02', 'CLUB DEALS', 'split the diligence', 'access to bigger deals', 'the rule: agree in writing, before wiring', 'the risk: you inherit partner risk'),
    ('03', 'SIDECARS', 'pre-committed capital', '0.5–1% fees · 10–15% carry', 'deployment across multiple deals', 'the risk: allocation risk on deal flow'),
]
TRAP = [  # number, name, line
    ('01', 'CONCENTRATION', 'a fund position fails at the margin · a co-investment fails at the center'),
    ('02', 'ADVERSE SELECTION', 'you are invited into the deals the sponsor could not fill elsewhere'),
    ('03', 'COMPRESSED DILIGENCE', 'a decision window measured in days, not weeks'),
    ('04', 'FOLLOW-ON OBLIGATIONS', 'no second check → your first check gets diluted — or worse'),
]
PILLARS = [  # number, pillar, what it is, the line
    ('01', 'PEOPLE', 'an investment committee', 'you + your spouse + one independent advisor — decisions as a body, not a mood'),
    ('02', 'AUTHORITY', 'a written charter', 'one page: what the committee approves alone · what needs family consent · what’s off-limits'),
    ('03', 'PROCESS', 'a fixed cadence', 'quarterly meetings · written minutes · every decision recorded with its rationale'),
]
PLAYBOOK = [  # range, what you build
    ('below $15M', 'coordinate your advisors yourself · pay for consolidation', 'up'),
    ('$15M–$50M', 'hire the quarterback — the virtual family office', 'up'),
    ('$50M–$100M', 'the lean office, priced against a multi-family office', 'gold'),
    ('above $100M', 'the real single-family conversation', 'gold'),
]
BESSEMER = [  # year, title, lines, tone
    ('1907', 'SFO founded', ['Henry Phipps', 'Carnegie Steel’s partner'], 'gold'),
    ('1974', 'opened to other families', ['the first multi-family office'], 'up'),
    ('today', 'a private MFO', ['one of America’s first family offices'], 'up'),
]


def _starts(run) -> list[float]:
    out, k = [], 0
    for b in run.beats:
        out.append(run.sentences[k][0] if k < len(run.sentences) else 0.0)
        k += len(T.split_sentences(b['vo']))
    return out


def _word(run, word: str, after: float, fallback: float) -> float:
    for (t, _d, w) in run.words:
        if t >= after and w.strip('.,;:!?').lower() == word:
            return t
    return after + fallback


def h(fn):
    HANDLERS[fn.__name__.replace('_', '-')] = fn
    return fn


def stat_cards(run, p, title_key='title'):
    return {'kind': 'stat', 'title': p.get(title_key), 'kicker': p.get('kicker'), 'source': p.get('source'), 'cards': p.get('cards') or p.get('stats')}


@h
def archegosFall(run, p):
    return {'kind': 'stat', 'kicker': 'MARCH 2021', 'hero': {'value': p['big'], 'tone': 'down'}, 'label': p['label'], 'source': p.get('source')}


@h
def splitNumbers(run, p):
    return {'kind': 'stat', 'kicker': p.get('cornerNote'), 'cards': p['stats']}


@h
def bigText(run, p):
    last = p['lines'][-1].upper()
    return {'kind': 'statement', 'lines': p['lines'], 'reaction': 'slam' if last.endswith('ZERO CHECKS.') or 'BREAKS THE MODEL' in last else 'nod'}


@h
def host(run, p):
    kick, big, sub, reaction = EXHIBITS[run.beats[0]['id']]
    plan = {'kind': 'presenter', 'kicker': kick, 'big': big, 'sub': sub, 'reaction': reaction}
    if run.beats[0]['id'] == 'ch6-0':
        plan['source'] = 'RBC / Campden Wealth · NA Family Office Report'
    return plan


@h
def agendaStack(run, p):
    return {'kind': 'rows', 'title': p['title'], 'kicker': p.get('kicker'), 'items': p['items']}


@h
def companyReframe(run, p):
    return {'kind': 'statement', 'lines': [p['big'], p['sub']], 'reaction': 'nod'}


@h
def orgChart(run, p):
    return {'kind': 'grid', 'title': p['title'], 'kicker': p.get('kicker'), 'root': 'THE FAMILY · THE ONLY CLIENT',
            'items': [{'title': b} for b in p['boxes']]}


@h
def secChecklist(run, p):
    return {'kind': 'rows', 'source': p.get('source'), 'items': p['items']}


@h
def boundaryLine(run, p):
    return {'kind': 'versus', 'left': {'title': p['leftLabel'], 'sub': p.get('leftSub'), 'tone': 'up'},
            'right': {'title': p['rightLabel'], 'sub': p.get('rightSub'), 'tone': 'gold'}, 'verdict': p['caption']}


@h
def fourJobs(run, p):
    return {'kind': 'grid', 'items': p['jobs']}


@h
def valueGap(run, p):
    return {'kind': 'versus', 'left': {'title': p['leftTitle'], 'items': p['leftItems'], 'tone': 'down'},
            'right': {'title': p['rightTitle'], 'items': p['rightItems'], 'tone': 'up'}, 'verdict': p.get('kicker')}


@h
def costTable(run, p):
    return {'kind': 'rows', 'title': p.get('title'), 'source': p.get('source'),
            'items': [{'text': r['aum'], 'value': r['cost'], 'note': r.get('note'), 'tone': r.get('tone')} for r in p['rows']]}


@h
def statCards(run, p):
    return stat_cards(run, p)


@h
def costCurve(run, p):
    pct = {a: v for a, v in p['points']}
    return {'kind': 'curve', 'title': p.get('title'), 'source': p.get('source'), 'points': p['points'], 'band': p.get('band'),
            'yLabel': p.get('yLabel'), 'xLabel': ((p.get('xLabel') or '') + (' · log scale' if p.get('xLabel') else '')),
            'marks': [dict(m, value=pct.get(m['at'], 1.0)) for m in p.get('marks', [])]}


@h
def personnelBar(run, p):
    return {'kind': 'stat', 'title': p.get('title'), 'source': p.get('source'), 'hero': {'value': p['pctLabel'], 'tone': 'gold'},
            'label': 'of the operating budget is people', 'kicker_line': None,
            'bar': {'pct': p['pct'], 'label': '  ·  '.join(p['items']), 'pct_label': p['pctLabel'], 'tone': 'gold'}}


@h
def thresholdZones(run, p):
    return {'kind': 'zones', 'title': p.get('title'), 'source': p.get('source'), 'items': p['zones']}


@h
def stampCard(run, p):
    return {'kind': 'statement', 'lines': [p['stamp'], p['sub']], 'reaction': 'slam'}


@h
def fragmentationTax(run, p):
    return {'kind': 'scatter', 'title': p.get('title'), 'kicker': p.get('kicker'), 'items': [{'title': n} for n in p['nodes']],
            'centre': p['center'], 'drag': p['drag']}


@h
def scaleBalance(run, p):
    return {'kind': 'balance', 'left': {'label': p['leftLabel'], 'value': p['leftValue'], 'tone': 'down'},
            'right': {'label': p['rightLabel'], 'value': p['rightValue'], 'tone': 'up'},
            'verdict': [{'text': p['verdict500'], 'tone': 'up'}, {'text': p['verdict50'], 'tone': 'down'}]}


@h
def bessemerTimeline(run, p):
    st = _starts(run)
    t3 = _word(run, 'today', st[-1], 9.0)
    items = [{'year': y, 'title': ti, 'lines': ln, 'tone': to, 'focus_t': ft}
             for (y, ti, ln, to), ft in zip(BESSEMER, [st[0], st[1] if len(st) > 1 else 8.0, t3])]
    return {'kind': 'timeline', 'title': 'THE PHIPPS EXPERIMENT', 'items': items}


@h
def mfoModel(run, p):
    s = p['stats']
    items = [{'n': '01', 'text': f"{s[0]['big']} {s[0]['label']}", 'tone': 'up'}, {'n': '02', 'text': f"{s[1]['big']} {s[1]['label']}", 'tone': 'gold'}]
    items += [{'n': '03', 'text': g} for g in p['gets']]
    return {'kind': 'rows', 'title': p.get('title'), 'kicker_line': p.get('kicker'), 'items': items}


@h
def tradeoffList(run, p):
    return {'kind': 'rows', 'title': p.get('title'), 'kicker_line': p.get('kicker'), 'items': p['items']}


@h
def vfoAssembly(run, p):
    return {'kind': 'statement', 'lines': [p['title'], p['sub']], 'reaction': 'nod'}


@h
def vfoNetwork(run, p):
    # hub_sub is compacted: the script's line cannot fit the free band under the hub at the 40 px floor
    return {'kind': 'network', 'title': p.get('title'), 'hub': p['quarterback'], 'hub_sub': 'you or a chief of staff',
            'items': [{'title': s} for s in p['specialists']], 'software': p.get('software'), 'software_label': p.get('softwareLabel')}


@h
def adoptionJump(run, p):
    return {'kind': 'bars', 'title': p.get('title'), 'source': p.get('source'), 'kicker': p.get('kicker'),
            'bars': [{'label': p['from']['label'], 'value': p['from']['pct'], 'tone': 'muted', 'fmt': '{}%'},
                     {'label': p['to']['label'], 'value': p['to']['pct'], 'tone': 'up', 'fmt': '{}%'}], 'vmax': 100}


@h
def decisionLadder(run, p):
    st = _starts(run)
    items = [{'n': f'0{i + 1}', 'title': t[0], 'lines': [t[1], t[2], t[3]], 'tone': t[4], 'focus_t': st[i] if i < len(st) else 99.0}
             for i, t in enumerate(LADDER)]
    return {'kind': 'rows', 'title': 'THE LADDER · BY ASSET LEVEL', 'items': items}


@h
def complexityVs(run, p):
    return {'kind': 'versus', 'left': {'title': p['leftTitle'], 'items': p['leftItems'], 'tone': 'up'},
            'right': {'title': p['rightTitle'], 'items': p['rightItems'], 'tone': 'gold'}, 'verdict': p.get('kicker')}


@h
def coinvestDef(run, p):
    return {'kind': 'versus', 'left': {'title': p['leftTitle'], 'items': p['leftItems'], 'tone': 'down'},
            'right': {'title': p['rightTitle'], 'items': p['rightItems'], 'tone': 'up'}}


@h
def directShift(run, p):
    return {'kind': 'bars', 'title': p.get('title'), 'source': p.get('source'), 'kicker': p.get('kicker'),
            'bars': [{'label': b['label'], 'value': b['pct'], 'tone': b.get('tone'), 'fmt': '{}%'} for b in p['bars']],
            'vmax': 100, 'stat': p.get('stat')}


@h
def spvRingfence(run, p):
    return {'kind': 'ring', 'title': p.get('title'), 'inside': p['inside'], 'outside': p['outside'], 'costs': p['costs'], 'kicker': p.get('kicker')}


@h
def threeWays(run, p):
    st = _starts(run)
    items = [{'n': w[0], 'title': f"{w[1]}  ·  {w[2]}", 'lines': [x for x in w[3:] if x], 'tone': 'up' if i == 0 else 'gold' if i == 1 else 'up',
              'focus_t': st[i] if i < len(st) else 99.0} for i, w in enumerate(WAYS)]
    return {'kind': 'rows', 'title': 'THREE WAYS TO PLAY', 'items': items}


@h
def pillarTrio(run, p):
    st = _starts(run)
    items = [{'n': t[0], 'title': f"{t[1]}  ·  {t[2]}", 'lines': [t[3]], 'tone': 'gold',
              'focus_t': st[i] if i < len(st) else 99.0} for i, t in enumerate(PILLARS)]
    return {'kind': 'rows', 'title': 'GOOD GOVERNANCE · THREE PILLARS', 'items': items}


@h
def trapdoorList(run, p):
    st = _starts(run)
    items = [{'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down', 'focus_t': st[i] if i < len(st) else 99.0} for i, t in enumerate(TRAP)]
    return {'kind': 'rows', 'title': 'THE TRAPDOOR', 'items': items}


@h
def barsCompare(run, p):
    return {'kind': 'bars', 'title': p.get('title'), 'source': p.get('source'), 'footnote': p.get('footnote'),
            'bars': [{'label': b['label'], 'value': b['value'], 'tone': b.get('tone'), 'tag': b.get('tag'), 'unit': '%'} for b in p['bars']]}


@h
def vintageChart(run, p):
    return {'kind': 'bars', 'title': p.get('title'), 'source': p.get('source'), 'footnote': p.get('footnote'),
            'bars': [{'label': b['label'], 'value': b['value'], 'tone': b.get('tone'), 'tag': b.get('tag'), 'unit': '%'} for b in p['bars']]}


@h
def lockupVisual(run, p):
    return {'kind': 'stat', 'title': p.get('title'), 'kicker': f"“{p['quote']}”".replace('““', '“').replace('””', '”'),
            'cards': [p['stat'], p['stat2']],
            'bar': {'pct': float(p['stat']['big'].rstrip('%')), 'label': f"{p['companies']:,} buyout-backed companies", 'pct_label': 'held for more than 4 years', 'tone': 'down'}}


@h
def recoveryStats(run, p):
    return stat_cards(run, p)


@h
def balancedScale(run, p):
    return {'kind': 'versus', 'left': {'title': p['leftTitle'], 'items': p['leftItems'], 'tone': 'up'},
            'right': {'title': p['rightTitle'], 'items': p['rightItems'], 'tone': 'down'}}


@h
def governancePostmortem(run, p):
    return {'kind': 'rows', 'title': p.get('title'), 'kicker': p.get('kicker'), 'kicker_line': p.get('verdict'), 'items': p['failures']}


@h
def successionGap(run, p):
    return stat_cards(run, p)


@h
def mythStrike(run, p):
    return {'kind': 'myth', 'myth': p['myth'], 'origin': p['origin'], 'items': [{'text': s} for s in p['strikes']], 'verdict': p.get('verdict')}


@h
def governanceCard(run, p):
    return {'kind': 'rows', 'title': p.get('title'), 'kicker_line': p.get('kicker'),
            'items': [{'n': str(i + 1), 'text': s} for i, s in enumerate(p['items'])]}


@h
def enoughAnswer(run, p):
    # S-15: the scene opens with its title (the chapter question) instead of an unanchored list
    return {'kind': 'rows', 'title': 'What “enough” actually means', 'source': p.get('source'),
            'items': [{'text': r['verdict'], 'value': r['range'], 'tone': r.get('tone')} for r in p['rows']]}


@h
def complexityReframe(run, p):
    return {'kind': 'stat', 'hero': {'value': p['big'], 'tone': 'gold'}, 'label': p['sub'], 'sub': 'not net worth'}


@h
def playbookLadder(run, p):
    return {'kind': 'rows', 'title': 'THE PLAYBOOK, COMPRESSED',
            'items': [{'text': r[0], 'note': r[1], 'tone': r[2]} for r in PLAYBOOK]}


@h
def bookendLine(run, p):
    return {'kind': 'versus', 'left': {'title': p['left']['year'], 'sub': p['left']['text'], 'tone': p['left'].get('tone')},
            'right': {'title': p['right']['year'], 'sub': p['right']['text'], 'tone': p['right'].get('tone')}}


@h
def commentPrompt(run, p):
    return {'kind': 'prompt', 'question': p['question'],
            'items': [{'n': '1', 'text': '$5M–$15M', 'note': 'the coordinated advisor network', 'tone': 'up'},
                      {'n': '2', 'text': '$15M–$50M', 'note': 'the virtual family office', 'tone': 'up'},
                      {'n': '3', 'text': '$50M+', 'note': 'the family office', 'tone': 'gold'}],
            'chips': ['COMMENT YOUR TIER', 'SHARE WITH ONE PERSON']}


@h
def endScreen(run, p):
    return {'kind': 'end', 'next': 'The Co-Investment Diligence Checklist'}


def plan_for(run) -> dict:
    b = run.beats[0]
    plan = HANDLERS[b['type']](run, dict(b.get('props') or {}))
    plan.setdefault('source', b.get('props', {}).get('source') if b.get('props') else None)
    return plan
