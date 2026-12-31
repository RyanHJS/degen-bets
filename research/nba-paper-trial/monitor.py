"""Paper-track the first observed 1.5-point move per game and sportsbook."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

BOARD = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
CORE = 'https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events'
ODDS = 'https://api.the-odds-api.com/v4/sports/basketball_nba/odds'
EASTERN = ZoneInfo('America/New_York')


def now():
    return datetime.now(timezone.utc)


def timestamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def read_json(url, params=None):
    if params:
        url += '?' + urlencode(params)
    with urlopen(Request(url), timeout=10) as response:
        return json.load(response), now()


def quote_pair(home, away):
    points = [Decimal(str(side[0])) for side in (home, away)]
    prices = [int(side[1]) for side in (home, away)]
    if not all(point.is_finite() and point * 2 % 1 == 0 for point in points):
        raise ValueError('invalid spread')
    if points[0] != -points[1] or any(abs(price) < 100 for price in prices):
        raise ValueError('incomplete spread or price')
    return [str(point) for point in points], prices


def espn_quotes(day, include_moneylines=False):
    board, _ = read_json(BOARD, {'dates': day, 'limit': 100})
    games = [game for game in board.get('events', [])
             if game['competitions'][0]['status']['type']['state'] == 'pre'
             and timestamp(game['date']) > now()]

    def get(game):
        gid = game['id']
        try:
            data, observed = read_json(f'{CORE}/{gid}/competitions/{gid}/odds')
        except URLError as exc:
            return [], [f'ESPN {gid}: {exc}']
        if timestamp(game['date']) <= observed:
            return [], []
        teams = {team['homeAway']: team['team']['abbreviation']
                 for team in game['competitions'][0]['competitors']}
        rows, errors = [], []
        for book in data.get('items', []):
            key = {'100': 'draftkings', '58': 'espnbet'}.get(str(book['provider']['id']))
            if not key:
                continue
            try:
                parsed = []
                for moment in ('open', 'current'):
                    sides = [book[f'{side}TeamOdds'][moment] for side in ('home', 'away')]
                    parsed.append(quote_pair(*[(side['pointSpread']['american'],
                                               side['spread']['american']) for side in sides]))
                (opening, opening_prices), (current, prices) = parsed
            except (KeyError, ArithmeticError, TypeError, ValueError):
                errors.append(f'ESPN {gid} {key}: missing or invalid opener/current spread')
                continue
            moneylines = None
            if include_moneylines:
                try:
                    values = [int(book[f'{side}TeamOdds']['current']['moneyLine']['american'])
                              for side in ('home', 'away')]
                    if all(abs(value) >= 100 for value in values):
                        moneylines = values
                except (KeyError, TypeError, ValueError):
                    pass
            rows.append(dict(event=gid, tip=game['date'], teams=[teams['home'], teams['away']],
                             book=key, source='espn', observed_at=observed.isoformat(),
                             opening=opening, opening_prices=opening_prices,
                             opening_basis='book opener', line=current, prices=prices, moneylines=moneylines))
        return rows, errors

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(get, games))
    return len(games), [row for rows, _ in results for row in rows], [
        error for _, errors in results for error in errors]


def api_quotes(day, key):
    data, observed = read_json(ODDS, {'bookmakers': 'draftkings,espnbet',
                                      'markets': 'spreads', 'oddsFormat': 'american',
                                      'apiKey': key})
    games = [game for game in data if timestamp(game['commence_time']) > observed
             and timestamp(game['commence_time']).astimezone(EASTERN).strftime('%Y%m%d') == day]
    rows, errors = [], []
    for game in games:
        teams = [game['home_team'], game['away_team']]
        for book in game['bookmakers']:
            try:
                market = next(item for item in book['markets'] if item['key'] == 'spreads')
                sides = {side['name']: side for side in market['outcomes']}
                line, prices = quote_pair(*[(sides[team]['point'], sides[team]['price']) for team in teams])
            except (KeyError, StopIteration, ArithmeticError, TypeError, ValueError):
                errors.append(f'Odds API {game["id"]} {book["key"]}: missing or invalid spread')
                continue
            rows.append(dict(event=game['id'], tip=game['commence_time'], teams=teams,
                             book=book['key'], source='odds-api', observed_at=observed.isoformat(),
                             source_updated_at=market.get('last_update') or book.get('last_update'),
                             opening_basis='first observed quote', line=line, prices=prices))
    return len(games), rows, errors


def record(rows, path):
    baselines, signaled = {}, set()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with path.open() as previous:
            for line in previous:
                row = json.loads(line)
                identity = (row['source'], row['event'], row['book'])
                baselines.setdefault(identity, row['opening'])
                if row['first_trigger']:
                    signaled.add(identity)
    triggers = 0
    with path.open('a') as log:
        for row in rows:
            identity = (row['source'], row['event'], row['book'])
            if 'opening' not in row:
                row['opening'] = baselines.setdefault(identity, row['line'])
            moves = [Decimal(opening) - Decimal(line)
                     for opening, line in zip(row['opening'], row['line'])]
            side = next((side for side, move in enumerate(moves) if move >= Decimal('1.5')), None)
            row['first_trigger'] = side is not None and identity not in signaled
            row['move_home'] = str(moves[0])
            row['trigger_side'] = None if side is None else row['teams'][side]
            log.write(json.dumps(row) + '\n')
            log.flush()
            if row['first_trigger']:
                signaled.add(identity)
                triggers += 1
                print(f'{row["observed_at"]} SIGNAL {row["book"]} {row["teams"][side]} '
                      f'{row["line"][side]} at {row["prices"][side]:+d}, moved {moves[side]} '
                      f'from {row["opening"][side]} ({row["opening_basis"]})', flush=True)
    return triggers


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--date', help='Eastern slate date, YYYYMMDD (default: current Eastern date)')
    cli.add_argument('--source', choices=('espn', 'odds-api'), default='espn')
    cli.add_argument('--log', type=Path, default=Path(__file__).with_name('observations.jsonl'))
    cli.add_argument('--interval', type=float, default=120, help='seconds between observations')
    cli.add_argument('--quiet', action='store_true', help='print signals and feed errors only')
    cli.add_argument('--polls', type=int, default=1, help='number of observations, 0 polls until stopped')
    args = cli.parse_args()
    if args.interval <= 0 or args.polls < 0:
        cli.error('interval must be positive and polls nonnegative')
    key = os.environ.get('NBA_ODDS_API_KEY')
    if args.source == 'odds-api' and not key:
        cli.error('set NBA_ODDS_API_KEY in the environment for this source')
    poll = 0
    while not args.polls or poll < args.polls:
        day = args.date or now().astimezone(EASTERN).strftime('%Y%m%d')
        try:
            count, rows, errors = espn_quotes(day) if args.source == 'espn' else api_quotes(day, key)
            triggered = record(rows, args.log)
            by_book = {book: sum(row['book'] == book for row in rows) for book in ('draftkings', 'espnbet')}
            if not args.quiet:
                print(f'{day}: {count} pregame games, {by_book}, {triggered} first signals', flush=True)
            for error in errors:
                print(error, flush=True)
        except URLError as exc:
            if args.polls == 1:
                cli.exit(1, f'{args.source}: {exc}\n')
            print(f'{args.source}: {exc}', flush=True)
        poll += 1
        if not args.polls or poll < args.polls:
            time.sleep(args.interval)


if __name__ == '__main__':
    main()
