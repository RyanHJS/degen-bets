"""Reproduce the 25-rule NBA screen from frozen inputs."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np

# Qualification: 200 distinct later games, positive across all three later
# chronological blocks and discovery, and positive lower 95% slate interval.
RULES = (
    'Follow 1.5-point move ATS', 'Follow 1.5-point move ML',
    'Follow move ATS, same legs as parlay', 'Follow move ML, same legs as parlay',
    'Follow 1.5-point move ATS, half-point worse',
    'Follow move with model agreement ATS', 'Follow move against model ATS',
    'Follow move at 2 points ATS', 'Best-priced book follow ATS',
    'Model winner ML at open', 'Model winner ML at close',
    'Model spread edge >=2 at open', 'Model spread edge >=2 at close',
    'Market favorite ML at open', 'Market underdog ATS at open',
    'Market favorite ML at close', 'Market underdog ATS at close',
    'Model and market agree ML at open', 'Model disagrees with market ML at open',
    'Follow move ATS, two-leg', 'Follow move ML, two-leg',
    'Highest two market favorites ML, two-leg',
    'Highest two model favorites ML, two-leg',
    'Highest two model favorites ML, singles',
    'Highest two market favorites ML, singles',
)
HERE = Path(__file__).resolve().parent

def american_decimal(odds):
    return Decimal(1) + (Decimal(odds) / 100 if odds > 0 else Decimal(100) / -odds)

def side(x):
    return int(x < 0) if x else None

def make_leg(game, quote, market, pick, penalty=0):
    if pick is None or None in quote[market] or (market == 'ats' and quote['line'] is None):
        return None
    margin = game['home_score'] - game['away_score']
    line = quote['line'] if market == 'ats' else 0
    adjusted = (margin + line) * (1 if pick == 0 else -1)
    adjusted -= penalty
    price = american_decimal(quote[market][pick])
    return (game['id'], price, (adjusted > 0) - (adjusted < 0))

def net(legs):
    gross = Decimal(1)
    for _, price, result in legs:
        gross *= price if result == 1 else result == 0
    return int(((gross - 1) * 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    with gzip.open(HERE / 'replay-input.json.gz', 'rt') as source:
        games = json.load(source)
    assert len(games) == len({game['id'] for game in games}) == 1995
    baskets = defaultdict(list)
    tickets = defaultdict(list)
    periods = {season: sorted({g['date'] for g in games if g['season_y'] == season})
               for season in (2025, 2026)}
    groups = [list(block) for block in np.array_split(periods[2026], 3)]
    for game in sorted(games, key=lambda g: (g['tip'], g['id'])):
        gid, day = game['id'], game['date']
        model = game['team_margin']
        quotes = game['quotes']
        for pair in quotes.values():
            for quote in pair.values():
                if quote['line'] is not None:
                    quote['line'] = Decimal(quote['line'])
        options = defaultdict(list)
        for book in ('100', '58'):
            if book not in quotes:
                continue
            opening, closing = (quotes[book][when] for when in ('open', 'close'))
            move = opening['line'] - closing['line'] if None not in (opening['line'], closing['line']) else 0
            for when, quote in (('open', opening), ('close', closing)):
                favorite = None
                if None not in quote['ml']:
                    favorite = side(american_decimal(quote['ml'][1]) - american_decimal(quote['ml'][0]))
                gap = model + float(quote['line']) if quote['line'] is not None else 0
                spread_dog = side(quote['line']) if quote['line'] is not None else None
                def record(rule, market, pick, penalty=0):
                    leg = make_leg(game, quote, market, pick, penalty)
                    if leg:
                        options[rule].append((book, leg))
                record(f'Model winner ML at {when}', 'ml', side(model))
                if abs(gap) >= 2:
                    record(f'Model spread edge >=2 at {when}', 'ats', side(gap))
                record(f'Market favorite ML at {when}', 'ml', favorite)
                record(f'Market underdog ATS at {when}', 'ats', spread_dog)
                if when == 'open' and favorite is not None and model:
                    tag = 'Model and market agree' if favorite == side(model) else 'Model disagrees with market'
                    record(f'{tag} ML at open', 'ml', side(model))
                if when == 'close':
                    for label, pick, rank in (
                        ('Highest two market favorites ML', favorite,
                         1 / american_decimal(quote['ml'][favorite]) if favorite is not None else 0),
                        ('Highest two model favorites ML', side(model), abs(model)),
                    ):
                        leg = make_leg(game, quote, 'ml', pick)
                        if leg:
                            baskets[day, book, label].append((rank, game['tip'], leg))
                    if abs(move) >= Decimal('1.5'):
                        pick = side(move)
                        record('Follow 1.5-point move ATS', 'ats', pick)
                        record('Follow 1.5-point move ATS, half-point worse', 'ats', pick, Decimal('0.5'))
                        record('Follow 1.5-point move ML', 'ml', pick)
                        if gap:
                            tag = 'with model agreement' if pick == side(gap) else 'against model'
                            record(f'Follow move {tag} ATS', 'ats', pick)
                        if abs(move) >= 2:
                            record('Follow move at 2 points ATS', 'ats', pick)
                        for label, market in (('Follow move ATS', 'ats'), ('Follow move ML', 'ml')):
                            leg = make_leg(game, quote, market, pick)
                            if leg:
                                baskets[day, book, label].append((abs(move), game['tip'], leg))
        for rule, choices in options.items():
            for book, leg in choices:
                tickets[rule, book].append((day, (leg,)))
            when = 'open' if rule.endswith('at open') else 'close'
            market = 'ml' if 'ML' in rule else 'ats'
            eligible = []
            for book in ('100', '58'):
                pair = quotes.get(book)
                if pair is None:
                    continue
                quote = pair[when]
                if None in quote[market] or (market == 'ats' and quote['line'] is None):
                    continue
                if rule.startswith('Follow ') and (pair['open']['line'] is None or quote['line'] is None):
                    continue
                eligible.append(book)
            if eligible and choices[0][0] == eligible[0]:
                tickets[rule, 'preferred'].append((day, (choices[0][1],)))
        # Line shopping compares both books on the same side and identical spread.
        following = options.get('Follow 1.5-point move ATS', [])
        dk = quotes.get('100')
        dk_eligible = dk is not None and all(dk[x]['line'] is not None for x in ('open','close')) and None not in dk['close']['ats']
        if following and (not dk_eligible or following[0][0] == '100'):
            chosen_book, chosen = following[0]
            chosen_quote = quotes[chosen_book]['close']
            pick = side(quotes[chosen_book]['open']['line'] - chosen_quote['line'])
            alternatives = [
                make_leg(game, pair['close'], 'ats', pick)
                for pair in quotes.values() if pair['close']['line'] == chosen_quote['line']
            ]
            best = max((leg for leg in alternatives if leg), key=lambda leg: leg[1])
            assert chosen[2] == best[2] and chosen[1] <= best[1]
            tickets['Best-priced book follow ATS', 'preferred'].append((day, (best,)))

    for day in periods[2025] + periods[2026]:
        for label in ('Follow move ATS', 'Follow move ML', 'Highest two market favorites ML',
                      'Highest two model favorites ML'):
            covered = []
            for book in ('100', '58'):
                ranked = sorted(baskets[day, book, label], key=lambda row: (-row[0], row[1], row[2][0]))
                if len(ranked) >= 2:
                    legs = tuple(row[2] for row in ranked[:2])
                    assert legs[0][0] != legs[1][0]
                    covered.append((book, legs))
            for book, legs in covered + ([('preferred', covered[0][1])] if covered else []):
                tickets[label + ', two-leg', book].append((day, legs))
                if label.startswith('Follow'):
                    tickets[label + ', same legs as parlay', book].extend((day, (leg,)) for leg in legs)
                if label.startswith('Highest'):
                    tickets[label + ', singles', book].extend((day, (leg,)) for leg in legs)
    assert set(rule for rule, _ in tickets) == set(RULES)
    summary = []
    for (rule, book), rows in sorted(tickets.items()):
        by_day = defaultdict(list)
        for day, legs in rows:
            by_day[day].append((legs, net(legs)))
        def stats(days):
            selected = [entry for day in days for entry in by_day[day]]
            n = len(selected)
            distinct = len({gid for legs, _ in selected for gid, _, _ in legs})
            total = sum(cents for _, cents in selected)
            return (n, distinct, total / 100, (total / (10*n) if n else None))
        old, later = (stats(periods[s]) for s in (2025, 2026))
        blocks = [stats(group) for group in groups]
        daily = np.array([(len(by_day[d]), sum(c for _, c in by_day[d])) for d in periods[2026]])
        idx = np.random.default_rng(20260101).integers(0, len(daily), (5000, len(daily)))
        counts, cents = daily[idx].sum(axis=1).T
        valid = counts > 0
        interval = np.percentile(cents[valid] / (10 * counts[valid]), [2.5, 97.5]).tolist() if later[0] else [None,None]
        clears = (later[1]>=200 and old[3] is not None and old[3]>0 and
                  all(b[3] is not None and b[3]>0 for b in blocks) and interval[0]>0)
        summary.append(dict(rule=rule, book=book, discovery=old, later=later,
                            later_blocks=blocks, interval=interval, clears=bool(clears)))
    (output / 'results.json').write_text(json.dumps(dict(blocks=[(g[0],g[-1]) for g in groups],
           stats_fields=['tickets','distinct_games','net_dollars','roi_percent'], rules=summary), indent=2))
    with (output/'tickets.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['rule', 'book', 'date', 'legs_id_decimal_outcome', 'net_cents'])
        for (rule, book), rows in sorted(tickets.items()):
            for day, legs in rows:
                writer.writerow([rule, book, day, ' '.join(f'{gid}:{price}:{result}' for gid,price,result in legs), net(legs)])
    for r in summary:
        if r['book']=='preferred' or r['later'][1]>=200 and r['later'][3]>0:
            print(r['book'],r['rule'],r['discovery'],r['later'],[round(b[3],2) if b[3] is not None else None for b in r['later_blocks']], [round(i,2) if i is not None else None for i in r['interval']],r['clears'])

if __name__ == '__main__':
    main()
