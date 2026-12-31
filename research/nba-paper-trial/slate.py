"""Capture pregame NBA forecasts and quotes and screen the latest prices."""
import argparse
from datetime import timedelta
from decimal import Decimal
from itertools import combinations
import json
import math
import os
from pathlib import Path
import re
import urllib.error
from urllib.request import Request, urlopen

from monitor import BOARD, EASTERN, ODDS, espn_quotes, now, quote_pair, read_json, timestamp

DESK = 'https://www.thestatdeskhq.app/nba/'
BOOKS = 'draftkings,fanduel,betmgm,williamhill_us,espnbet'
ALIASES = {'lac': 'losangelesclippers', 'laclippers': 'losangelesclippers',
           'lalakers': 'losangeleslakers'}
MAX_AGE = timedelta(minutes=30)


def team_key(name):
    key = re.sub('[^a-z0-9]', '', name.lower())
    return ALIASES.get(key, key)


def slate_events(days):
    result = {}
    for day in days:
        board, _ = read_json(BOARD, {'dates': day, 'limit': 100})
        for game in board.get('events', []):
            competition = game['competitions'][0]
            teams = {team['homeAway']: team['team'] for team in competition['competitors']}
            result[game['id']] = {
                'tip': game['date'],
                'teams': [teams[side]['abbreviation'] for side in ('home', 'away')],
                'names': [team_key(teams[side]['displayName']) for side in ('home', 'away')],
                'competition': competition,
            }
    return result


def desk_forecasts(events, html=None):
    if html is None:
        request = Request(DESK, headers={'User-Agent': 'Mozilla/5.0'})
        with urlopen(request, timeout=12) as response:
            html = response.read().decode()
    match = re.search(r'^const D = (.+);\s*$', html, flags=re.MULTILINE)
    if not match:
        raise ValueError('Stat Desk board data not found')
    data = json.loads(match[1])
    observed = now()
    built = timestamp(data['built']).replace(tzinfo=EASTERN)
    if built > observed + timedelta(minutes=2):
        raise ValueError('Stat Desk board build is ahead of the capture clock')
    forecasts = {}
    for game in data['games']:
        event = events.get(game['id'])
        if not event or event['competition']['status']['type']['state'] != 'pre':
            continue
        tip = timestamp(event['tip'])
        if observed >= tip or timestamp(game['tip']) != tip:
            continue
        probability = float(game['m_p'])
        scores = [float(game['m_h']), float(game['m_a'])]
        if not 0 < probability < 1 or not all(math.isfinite(score) for score in scores):
            continue
        forecasts[game['id']] = {
            'event': game['id'], 'tip': event['tip'], 'teams': event['teams'],
            'observed_at': observed.isoformat(), 'board_built_at': built.isoformat(),
            'home_win_probability': probability, 'scores': scores,
        }
    return forecasts


def aggregator_quotes(events, books, key):
    payload, observed = read_json(ODDS, {
        'bookmakers': books, 'markets': 'spreads,h2h', 'oddsFormat': 'american', 'apiKey': key,
    })
    rows = []
    for game in payload:
        names = [team_key(game[side]) for side in ('home_team', 'away_team')]
        tip = timestamp(game['commence_time'])
        matches = [(gid, event) for gid, event in events.items() if event['names'] == names
                   and abs(timestamp(event['tip']) - tip) <= timedelta(minutes=20)
                   and event['competition']['status']['type']['state'] == 'pre'
                   and observed < min(timestamp(event['tip']), tip)]
        if len(matches) != 1:
            continue
        gid, event = matches[0]
        for book in game['bookmakers']:
            quote = dict(event=gid, tip=event['tip'], teams=event['teams'], book=book['key'],
                         source='odds-api', observed_at=observed.isoformat(),
                         provider_event=game['id'])
            for market in book['markets']:
                updated = market.get('last_update') or book.get('last_update')
                if not updated or not timedelta(minutes=-2) <= observed - timestamp(updated) <= MAX_AGE:
                    continue
                sides = {team_key(outcome['name']): outcome for outcome in market['outcomes']}
                try:
                    home, away = (sides[name] for name in names)
                    if market['key'] == 'spreads':
                        quote['line'], quote['prices'] = quote_pair(
                            (home['point'], home['price']), (away['point'], away['price']))
                        quote['spread_updated_at'] = updated
                    elif market['key'] == 'h2h':
                        prices = [int(outcome['price']) for outcome in (home, away)]
                        if all(abs(price) >= 100 for price in prices):
                            quote['moneylines'] = prices
                            quote['moneyline_updated_at'] = updated
                except (KeyError, TypeError, ValueError, ArithmeticError):
                    continue
            if quote.get('line') or quote.get('moneylines'):
                rows.append(quote)
    return rows


def append_rows(path, rows):
    with path.open('a') as stream:
        for row in rows:
            stream.write(json.dumps(row, allow_nan=False) + '\n')


def archive_quotes(path, quotes):
    first = {}
    if path.exists():
        with path.open() as stream:
            for line in stream:
                row = json.loads(line)
                identity = row['source'], row['book'], row['event']
                for field in ('line', 'moneylines'):
                    if row.get(field):
                        first.setdefault((*identity, field), row)
    for row in quotes:
        for field in ('line', 'moneylines'):
            if row.get(field):
                key = row['source'], row['book'], row['event'], field
                baseline = first.setdefault(key, row)
                row[f'first_{field}'] = baseline[field]
                row[f'first_{field}_observed_at'] = baseline['observed_at']
                if field == 'line':
                    row['first_spread_prices'] = baseline['prices']
    append_rows(path, quotes)


def review(quotes, forecasts, min_edge):
    moves, moneyline, margins = [], [], []
    # Prefer ESPN for a book opener. Keep both source quotes in the archive.
    latest = {}
    for row in sorted(quotes, key=lambda item: item['source'] != 'espn'):
        for market in ('line', 'moneylines'):
            if row.get(market):
                latest.setdefault((row['event'], row['book'], market), row)
    for (event, _, market), row in latest.items():
        f = forecasts.get(event)
        for side, team in enumerate(row['teams']):
            pick = dict(event=event, book=row['book'], team=team, source=row['source'],
                        observed_at=row['observed_at'])
            if market == 'line':
                line = Decimal(row['line'][side])
                pick |= dict(line=str(line), odds=row['prices'][side])
                reference = row.get('opening', row['first_line'])
                move = Decimal(reference[side]) - line
                if move >= Decimal('1.5'):
                    moves.append(pick | {'move_points': float(move),
                                         'basis': 'book opener' if 'opening' in row else 'first observed'})
                if f:
                    scores = f['scores']
                    gap = scores[side] - scores[1 - side] + float(line)
                    if gap > 0:
                        margins.append(pick | {'projected_cover_margin': round(gap, 2)})
            elif f:
                price = row['moneylines'][side]
                decimal = 1 + (price / 100 if price > 0 else 100 / -price)
                probability = f['home_win_probability'] if side == 0 else 1 - f['home_win_probability']
                if probability - 1 / decimal >= min_edge:
                    moneyline.append(pick | dict(odds=price, model_probability=probability,
                                                 break_even=1 / decimal, model_ev=probability * decimal - 1))
    moneyline.sort(key=lambda r: r['model_ev'], reverse=True)
    margins.sort(key=lambda r: r['projected_cover_margin'], reverse=True)
    pairs = []
    for first, second in combinations(moneyline, 2):
        if first['event'] == second['event'] or first['book'] != second['book']:
            continue
        decimal = 1 / (first['break_even'] * second['break_even'])
        probability = first['model_probability'] * second['model_probability']
        pairs.append(dict(book=first['book'], legs=[first, second],
                          estimated_decimal=decimal, independent_model_probability=probability,
                          estimated_model_ev=probability * decimal - 1))
    pairs.sort(key=lambda r: r['estimated_model_ev'], reverse=True)
    return dict(spread_moves=moves, moneyline_candidates=moneyline, spread_projections=margins,
                illustrative_two_leg_moneylines=pairs[:10])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', required=True, type=Path)
    parser.add_argument('--date', help='Eastern slate date, YYYYMMDD')
    parser.add_argument('--books', default=BOOKS, help='The Odds API bookmaker keys')
    parser.add_argument('--min-edge', type=float, default=0.03)
    parser.add_argument('--desk-file', type=Path, help='Use a saved Stat Desk board for verification')
    args = parser.parse_args()
    if not 0 <= args.min_edge < 1:
        parser.error('--min-edge must be in [0, 1)')
    local = now().astimezone(EASTERN).date()
    days = [args.date] if args.date else [(local + timedelta(days=offset)).strftime('%Y%m%d')
                                         for offset in (0, 1)]
    events = slate_events(days)
    quotes, errors = [], []
    try:
        forecasts = desk_forecasts(events, args.desk_file.read_text() if args.desk_file else None)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f'Stat Desk capture failed ({type(exc).__name__})')
        forecasts = {}
    for day in days:
        try:
            _, rows, issues = espn_quotes(day, include_moneylines=True)
            quotes.extend(rows)
            errors.extend(issues)
        except (urllib.error.URLError, ValueError):
            errors.append(f'ESPN quote fetch failed for {day}')
    key = os.environ.get('NBA_ODDS_API_KEY')
    if key:
        try:
            quotes.extend(aggregator_quotes(events, args.books, key))
        except (urllib.error.URLError, ValueError, KeyError):
            errors.append('The Odds API fetch failed. Check the key, quota, and request configuration.')
    args.state.mkdir(parents=True, exist_ok=True)
    archive_quotes(args.state / 'quotes.jsonl', quotes)
    append_rows(args.state / 'forecasts.jsonl', forecasts.values())
    report = {'created_at': now().isoformat(), 'slates': days, 'errors': errors,
              'book_coverage': {book: sum(row['book'] == book for row in quotes)
                                for book in sorted({row['book'] for row in quotes})},
              'forecast_games': len(forecasts),
              'odds_api_enabled': bool(key),
              **review(quotes, forecasts, args.min_edge)}
    target = args.state / 'latest.json'
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    temporary.replace(target)
    print(json.dumps(report, allow_nan=False))
    if errors and not quotes:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
