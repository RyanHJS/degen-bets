#!/usr/bin/env python3
"""Freeze public NBA schedule, score history and injury reports without keys."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import urllib.request

ALIASES = {'GS': 'GSW', 'NO': 'NOP', 'NY': 'NYK', 'SA': 'SAS', 'UTAH': 'UTA', 'WSH': 'WAS'}


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'NBA-research-board/1.0'})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, help='New private snapshot directory')
    parser.add_argument('--historical-odds', type=int, nargs='?', const=600, default=0, metavar='N', help='Optionally fetch latest N current-season event summaries for historical quotes (default flag value600); sequential 0.2s pacing')
    parser.add_argument('--history', help='Optional existing frozen completed-score CSV; otherwise acquire prior and current season')
    parser.add_argument('--cutoff', default='2026-12-30', help='Only final games before this NBA calendar date enter history')
    parser.add_argument('--dates', nargs='+', default=['20261229', '20261230', '20261231'])
    args = parser.parse_args()
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=False)
    manifest = []
    def one(item):
        filename, url = item
        try:
            body = fetch(url)
            data = json.loads(body)
            if len(data.get('events', [])) >= 1000:
                raise ValueError('Possible ESPN result truncation; snapshot rejected')
            (output / filename).write_bytes(body)
            return dict(file=filename, url=url, fetchedAt=datetime.now(timezone.utc).isoformat(), sha256=hashlib.sha256(body).hexdigest(), events=len(data.get('events', [])))
        except Exception as error:
            return dict(file=filename, url=url, fetchedAt=datetime.now(timezone.utc).isoformat(), error=str(error))
    requests = [(f'espn-{day}.json', f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={day}&limit=1000') for day in args.dates]
    if not args.history:
        date = datetime.strptime(args.cutoff, '%Y-%m-%d')
        season_start = date.year if date.month >= 7 else date.year-1
        for year in [season_start-1, season_start, season_start+1]:
            for month in range(1, 13):
                if month in [7, 8, 9]:
                    continue
                day = f'{year}{month:02}'
                if f'{season_start-1}10' <= day <= date.strftime('%Y%m'):
                    requests.append((f'history-{day}.json', f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={day}&limit=1000'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        manifest.extend(pool.map(one, requests))
    failures = [entry for entry in manifest if entry.get('error')]
    if failures:
        (output / 'manifest.json').write_text(json.dumps(manifest, indent=2))
        raise SystemExit(f'Required source failed; preserving partial snapshot: {failures}')
    if args.history:
        body = Path(args.history).read_bytes()
    else:
        records = {}
        for file in sorted(output.glob('history-*.json')):
            for event in json.loads(file.read_text()).get('events', []):
                date = event['date'][:10]
                competition = event['competitions'][0]
                # ESPN NBA scoreboard dates use the American slate date, not UTC date.
                date = datetime.fromisoformat(event['date'].replace('Z', '+00:00')).astimezone(__import__('zoneinfo').ZoneInfo('America/New_York')).strftime('%Y-%m-%d')
                if event.get('season', {}).get('type') != 2 or not event['status']['type']['completed'] or date >= args.cutoff:
                    continue
                teams = {team['homeAway']: team for team in competition['competitors']}
                h, a = teams['home'], teams['away']
                line = next(iter(competition.get('odds', [])), {})
                spread = line.get('spread')
                if spread is not None:
                    spread = -abs(float(spread)) if line.get('homeTeamOdds', {}).get('favorite') else abs(float(spread))
                records[event['id']] = dict(id=event['id'], date=date, away=ALIASES.get(a['team']['abbreviation'], a['team']['abbreviation']), home=ALIASES.get(h['team']['abbreviation'], h['team']['abbreviation']), away_score=a['score'], home_score=h['score'], close_spread=spread, close_total=line.get('overUnder'), season_y=int(date[:4])+(int(date[5:7]) >= 7), source='ESPN final scoreboard')
        buffer = io.StringIO()
        fields = ['id', 'date', 'away', 'home', 'away_score', 'home_score', 'close_spread', 'close_total', 'season_y', 'source']
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        writer.writerows(sorted(records.values(), key=lambda row: (row['date'], row['id'])))
        body = buffer.getvalue().encode()
    if args.historical_odds:
        import time
        records = list(csv.DictReader(io.StringIO(body.decode())))
        date = datetime.strptime(args.cutoff, '%Y-%m-%d')
        season_start = date.year if date.month >= 7 else date.year-1
        eligible = [row for row in records if row['date'] >= f'{season_start}-10-01' and row.get('id')]
        for row in eligible[-args.historical_odds:]:
            event_id = row['id'].removesuffix('.0')
            filename = f'history-summary-{event_id}.json'
            entry = one((filename, f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={event_id}'))
            manifest.append(entry)
            if not entry.get('error'):
                quotes = json.loads((output / filename).read_text()).get('pickcenter', [])
                quote = next((value for value in quotes if value.get('provider', {}).get('id') == '100'), next(iter(quotes), {}))
                spread = quote.get('spread')
                if spread is not None and quote.get('overUnder') is not None:
                    row['close_spread'] = -abs(float(spread)) if quote.get('homeTeamOdds', {}).get('favorite') else abs(float(spread))
                    row['close_total'] = quote['overUnder']
            time.sleep(.2)
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
        body = buffer.getvalue().encode()
    (output / 'history.csv').write_bytes(body)
    manifest.append(dict(file='history.csv', origin='supplied frozen history' if args.history else 'ESPN completed previous and current season games before cutoff; no keys', cutoff=args.cutoff, sha256=hashlib.sha256(body).hexdigest()))
    summaries = []
    for day in args.dates:
        if day < args.cutoff.replace('-', ''):
            continue
        for event in json.loads((output / f'espn-{day}.json').read_text()).get('events', []):
            event_id = event['id']
            summaries.append((f'summary-{event_id}.json', f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={event_id}'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        manifest.extend(pool.map(one, summaries))
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({'snapshot': str(output), 'files': len(manifest), 'optionalInjuryFailures': [item for item in manifest if item.get('error')]}))

if __name__ == '__main__':
    main()
