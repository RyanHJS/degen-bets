#!/usr/bin/env python3
"""Replay date-safe score forecasts or build the frozen NBA board."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd


def predict(history, date, home, away, cutoff=None):
    date = pd.Timestamp(date)
    end = min(date, pd.Timestamp(cutoff)) if cutoff else date
    past = history[history.date < end].dropna(subset=['home_score', 'away_score'])
    if past.empty:
        raise ValueError('No completed history before forecast date')
    teams = sorted(set(past.home) | set(past.away))
    if home not in teams or away not in teams:
        raise ValueError('Team has no completed earlier history')
    index = {team: i for i, team in enumerate(teams)}
    def design(rows):
        matrix = np.zeros((len(rows) * 2, 2 + 2 * len(teams)))
        matrix[:, 0] = 1
        for i, row in enumerate(rows.itertuples()):
            matrix[2*i, 1] = 1
            matrix[2*i, 2+index[row.home]] = 1
            matrix[2*i, 2+len(teams)+index[row.away]] = 1
            matrix[2*i+1, 2+index[row.away]] = 1
            matrix[2*i+1, 2+len(teams)+index[row.home]] = 1
        return matrix
    x = design(past)
    age = (date - past.date).dt.days.to_numpy()
    season_weight = np.where(past.season_y.to_numpy() < date.year + (date.month >= 7), .5, 1.)
    weight = np.repeat(np.exp2(-age / 75.) * season_weight, 2)
    penalty = np.eye(x.shape[1]) * 200.
    penalty[0, 0] = 0
    y = past[['home_score', 'away_score']].to_numpy().ravel()
    coef = np.linalg.solve(x.T @ (x * weight[:, None]) + penalty, x.T @ (y * weight))
    target = pd.DataFrame([{'home': home, 'away': away}])
    score = design(target) @ coef
    return score, {'count': len(past), 'latestDate': past.date.max().strftime('%Y-%m-%d')}


def load_history(path):
    history = pd.read_csv(path)
    history.date = pd.to_datetime(history.date)
    return history


ALIASES = {'GS': 'GSW', 'NO': 'NOP', 'NY': 'NYK', 'SA': 'SAS', 'UTAH': 'UTA', 'WSH': 'WAS'}


def code(value):
    return ALIASES.get(value, value)


def schedule(snapshot, day):
    payload = json.loads((snapshot / f'espn-{day.replace("-", "")}.json').read_text())
    output = []
    for event in payload.get('events', []):
        match = event['competitions'][0]
        teams = {team['homeAway']: team for team in match['competitors']}
        line = next(iter(match.get('odds', [])), {})
        home, away = teams['home']['team'], teams['away']['team']
        def quote(market, side, field='odds'):
            value = line.get(market, {}).get(side, {}).get('close', {}).get(field)
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
        home_spread = quote('pointSpread', 'home', 'line')
        if home_spread is None and line.get('spread') is not None:
            home_spread = -abs(float(line['spread'])) if line.get('homeTeamOdds', {}).get('favorite') else abs(float(line['spread']))
        output.append(dict(id=event['id'], date=day, tip=event['date'], status=event['status']['type']['name'],
                           home=dict(code=code(home['abbreviation']), name=home['displayName']),
                           away=dict(code=code(away['abbreviation']), name=away['displayName']),
                           odds=dict(book=line.get('provider', {}).get('name'), source=f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={day.replace("-", "")}&limit=1000', updatedAt=None,
                                     homeSpread=home_spread, total=line.get('overUnder'), homeMoneyline=quote('moneyline', 'home'), awayMoneyline=quote('moneyline', 'away'),
                                     homeSpreadPrice=quote('pointSpread', 'home'), awaySpreadPrice=quote('pointSpread', 'away'), overPrice=quote('total', 'over'), underPrice=quote('total', 'under'))))
    return output


def augment_completed(history, snapshot, cutoff):
    rows = []
    for file in sorted(snapshot.glob('espn-*.json')):
        day = file.stem.removeprefix('espn-')
        date = f'{day[:4]}-{day[4:6]}-{day[6:]}'
        if date >= cutoff:
            continue
        for event in json.loads(file.read_text()).get('events', []):
            if not event['status']['type']['completed']:
                continue
            teams = {team['homeAway']: team for team in event['competitions'][0]['competitors']}
            home, away = teams['home'], teams['away']
            rows.append(dict(date=pd.Timestamp(date), home=code(home['team']['abbreviation']), away=code(away['team']['abbreviation']), home_score=float(home['score']), away_score=float(away['score']), season_y=int(date[:4]) + (int(date[5:7]) >= 7), close_spread=np.nan, close_total=np.nan, source='ESPN final scoreboard'))
    if not rows:
        return history
    keys = ['date', 'home', 'away']
    refreshed = pd.DataFrame(rows).set_index(keys).combine_first(history.set_index(keys)).reset_index()
    return refreshed.sort_values(keys).reset_index(drop=True)


def residual_archive(history, cutoff):
    rows = []
    recent = history[(history.date >= pd.Timestamp('2026-10-01')) & (history.date < pd.Timestamp(cutoff))]
    for row in recent.itertuples():
        date = row.date.strftime('%Y-%m-%d')
        score, _ = predict(history, date, row.home, row.away, cutoff)
        actual = np.array([row.home_score, row.away_score])
        independent = actual - score
        spread, total = getattr(row, 'close_spread', np.nan), getattr(row, 'close_total', np.nan)
        blended = None
        market_error = None
        if pd.notna(spread) and pd.notna(total):
            market = np.array([(total-spread)/2, (total+spread)/2])
            blended = (actual - (.75*score + .25*market)).tolist()
            market_error = (actual-market).tolist()
        rows.append(dict(date=date, home=row.home, away=row.away, actual=actual.tolist(), score=score.tolist(), independent=independent.tolist(), blended=blended, market=market_error, spread=None if pd.isna(spread) else float(spread), total=None if pd.isna(total) else float(total)))
    return rows


def distribution(score, errors, seed, odds, samples=True):
    rng = np.random.default_rng(seed)
    draws = np.maximum(0., np.asarray(score) + np.asarray(errors)[rng.integers(0, len(errors), 5000)])
    latent_margin = draws[:, 0] - draws[:, 1]
    draws = np.rint(draws).astype(int)
    tied = draws[:, 0] == draws[:, 1]
    home_tiebreak = (latent_margin > 0) | ((latent_margin == 0) & (rng.random(len(draws)) < .5))
    draws[tied & home_tiebreak, 0] += 1
    draws[tied & ~home_tiebreak, 1] += 1
    margin, total = draws[:, 0] - draws[:, 1], draws.sum(axis=1)
    home_win = float((margin > 0).mean())
    away_win = float((margin < 0).mean())
    probabilities = dict(homeWin=home_win, awayWin=away_win, tie=float((margin == 0).mean()),
                         homeCover=None, awayCover=None, spreadPush=None, over=None, under=None, totalPush=None,
                         homeBlowout=float((margin >= 15).mean()), awayBlowout=float((margin <= -15).mean()))
    if odds.get('homeSpread') is not None:
        covered = margin + odds['homeSpread']
        probabilities.update(homeCover=float((covered > 0).mean()), awayCover=float((covered < 0).mean()), spreadPush=float((covered == 0).mean()))
    if odds.get('total') is not None:
        difference = total - odds['total']
        probabilities.update(over=float((difference > 0).mean()), under=float((difference < 0).mean()), totalPush=float((difference == 0).mean()))
    quantiles = {key: dict(zip(['p10', 'p50', 'p90'], [round(float(value), 2) for value in np.quantile(values, [.1, .5, .9])])) for key, values in dict(homeScore=draws[:, 0], awayScore=draws[:, 1], margin=margin, total=total).items()}
    result = dict(probabilities=probabilities, percentiles=quantiles)
    if samples:
        result['samples'] = draws.round(5).tolist()
    return result


def calibration(archive):
    start = '2026-12-16'
    scores = {'history_only': [], 'market_blend': [], 'market_only': []}
    records = []
    for row in archive:
        if row['date'] < start:
            continue
        earlier = [past for past in archive if past['date'] < row['date']]
        for kind, key in [('history_only', 'independent'), ('market_blend', 'blended'), ('market_only', 'market')]:
            if kind != 'history_only' and row[key] is None:
                continue
            pool = [past[key] for past in earlier if past[key] is not None]
            if len(pool) < 30:
                continue
            score = np.asarray(row['score'])
            if kind != 'history_only':
                market_score = np.array([(row['total']-row['spread'])/2, (row['total']+row['spread'])/2])
                score = .75*score + .25*market_score if kind == 'market_blend' else market_score
            seed = int(__import__('hashlib').sha256(f"calibration:{row['date']}:{row['home']}:{kind}".encode()).hexdigest()[:8], 16)
            p = distribution(score, pool, seed, {}, samples=False)['probabilities']['homeWin']
            actual = int(row['actual'][0] > row['actual'][1])
            scores[kind].append((p, actual))
            records.append(dict(date=row['date'], home=row['home'], away=row['away'], model=kind, probability=p, outcome=actual, residualCount=len(pool), latestResidualDate=max(past['date'] for past in earlier if past[key] is not None)))
    result = dict(status='chronological diagnostic; not a prospective untouched holdout', startDate=start,
                  note='Fixed ridge alpha 200, half-life 75 days and 75/25 blend follow earlier study; this date range overlaps the earlier study holdout. No new tuning. Market quotes are saved closing fields without independently verified pretip timestamps. Reliability is descriptive and small bins are uncertain.', markets={})
    for kind, pairs in scores.items():
        bins = []
        for low in [0, .2, .4, .6, .8]:
            bucket = [(p, actual) for p, actual in pairs if low <= p < low+.2 or (low == .8 and p == 1)]
            bins.append(dict(fromProbability=low, toProbability=round(low+.2, 1), count=len(bucket), predicted=None if not bucket else float(np.mean([x[0] for x in bucket])), observed=None if not bucket else float(np.mean([x[1] for x in bucket]))))
        result['markets'][kind] = dict(count=len(pairs), brier=None if not pairs else float(np.mean([(p-actual)**2 for p, actual in pairs])), reliability=bins)
    return result, records


def build(args):
    import hashlib
    from datetime import datetime, timezone
    snapshot = Path(args.snapshot)
    manifest = json.loads((snapshot / 'manifest.json').read_text())
    source = {entry['file']: entry for entry in manifest if 'file' in entry}
    history = augment_completed(load_history(snapshot / 'history.csv'), snapshot, args.cutoff)
    archive = residual_archive(history, args.cutoff)
    report, replays = calibration(archive)
    games = []
    for day in args.dates:
        for game in schedule(snapshot, day):
            fetched = source[f'espn-{day.replace("-", "")}.json'].get('fetchedAt', '')
            if game['status'] != 'STATUS_SCHEDULED' or (fetched and pd.Timestamp(game['tip']) <= pd.Timestamp(fetched)):
                continue
            seed = int(hashlib.sha256(f"20261229:{game['id']}:v1".encode()).hexdigest()[:8], 16)
            score, past = predict(history, day, game['home']['code'], game['away']['code'], args.cutoff)
            quote = game['odds']
            quote['fetchedAt'] = source[f'espn-{day.replace("-", "")}.json'].get('fetchedAt')
            quote['status'] = 'snapshot; exact book update time unavailable' if quote['book'] else 'unavailable'
            kind = 'market_blend' if quote['homeSpread'] is not None and quote['total'] is not None else 'history_only'
            if kind == 'market_blend':
                market = np.array([(quote['total']-quote['homeSpread'])/2, (quote['total']+quote['homeSpread'])/2])
                independent = score.copy()
                score = .75*score + .25*market
            else:
                independent = score.copy()
            key = 'blended' if kind == 'market_blend' else 'independent'
            earlier = [row for row in archive if row['date'] < min(day, args.cutoff) and row[key] is not None]
            residual_kind = kind
            if not earlier:
                earlier = [row for row in archive if row['date'] < min(day, args.cutoff)]
                key = 'independent'
                residual_kind = 'independent_proxy_no_historical_lines'
            errors = [row[key] for row in earlier]
            if not errors:
                raise ValueError('No earlier paired residuals; cannot estimate probabilities')
            v1 = dict(status='available', kind=kind, homeScore=round(float(score[0]), 2), awayScore=round(float(score[1]), 2), margin=round(float(score[0]-score[1]), 2), total=round(float(score.sum()), 2), independentHomeScore=round(float(independent[0]), 2), independentAwayScore=round(float(independent[1]), 2), history=past,
                      simulation=dict(count=5000, seed=seed, residualCount=len(errors), latestResidualDate=max(row['date'] for row in earlier), residualModel=residual_kind, method='paired empirical score residual bootstrap; integer rounded final scores; rounded ties add one point to latent leader (seeded coin for latent tie); approximate overtime settlement'),
                      **distribution(score, errors, seed, quote))
            rest = {}
            for side in ['home', 'away']:
                team = game[side]['code']
                played = history[(history.date < pd.Timestamp(min(day, args.cutoff))) & ((history.home == team) | (history.away == team))]
                last = played.date.max()
                prior_scheduled = [pd.Timestamp(other['date']) for slate in args.dates if slate < day for other in schedule(snapshot, slate) if team in [other['home']['code'], other['away']['code']]]
                scheduled_last = max([last] + prior_scheduled)
                rest[side] = dict(lastCompletedDate=last.strftime('%Y-%m-%d'), previousScheduledDate=scheduled_last.strftime('%Y-%m-%d'), daysOff=max(0, (pd.Timestamp(day)-scheduled_last).days-1), backToBack=(pd.Timestamp(day)-scheduled_last).days == 1, status='schedule-derived assuming intervening scheduled game is played; verify postponements')
            injuries = []
            summary_path = snapshot / f"summary-{game['id']}.json"
            if summary_path.exists():
                for team in json.loads(summary_path.read_text()).get('injuries', []):
                    for injury in team.get('injuries', []):
                        injuries.append(dict(team=code(team['team']['abbreviation']), player=injury['athlete']['displayName'], status=injury.get('status'), reportedAt=injury.get('date'), detail=injury.get('details', {}).get('type'), expectedMinutes=None, impact=None))
            game['injuries'] = dict(status='reported' if summary_path.exists() else 'unavailable', source=f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={game['id']}", fetchedAt=source.get(summary_path.name, {}).get('fetchedAt'), players=injuries, limitation='Reported injury status does not establish expected minutes or team scoring impact.')
            game['v1'] = v1
            game['v2'] = dict(status='unavailable', reason='No verified pregame player expected minutes and offensive/defensive impact inputs. Rest is shown separately; no V2 probability or promotion.', rest=rest, scenarios=[], requiredInputs=['player', 'team', 'expectedMinutes', 'baselineMinutes', 'offensePointsPer48', 'defensePointsPer48', 'availabilityProbability', 'source', 'asOf'])
            game['warnings'] = ['Integer final-score simulation; rounded ties add one point to latent leader. This approximates overtime and settlement.', 'Research estimate; no proven betting edge.', 'Team score model does not explicitly separate pace, lineups or injuries.', 'Simulated probabilities are marginal; same-game bets must use the paired samples.']
            if day > args.cutoff:
                game['warnings'].append('Provisional as-of forecast; intervening games can change team estimates, rest and availability. Refresh after completed games.')
            if residual_kind != kind:
                game['warnings'].append('Historical bookmaker lines unavailable. Simulation uses independent-model error proxy; blended probabilities lack matched calibration.')
            if kind == 'history_only':
                game['warnings'].append('No bookmaker lines available. V1 uses history only; market comparison is unavailable.')
            games.append(game)
    result = dict(schemaVersion=1, researchStatus='research_pass_pending_independent_validation', generatedAt=datetime.now(timezone.utc).isoformat(), asOf=max(entry.get('fetchedAt', '') for entry in manifest), trainingCutoffDate=args.cutoff, dates=args.dates,
                  source=dict(name='ESPN scoreboard; Draft Kings fallback', bet365='Unavailable as verified event-level prices; see private acquisition manifest', snapshots=[{key: value for key, value in entry.items() if key in ['url', 'fetchedAt', 'sha256', 'events', 'file']} for entry in manifest if entry.get('file', '').startswith('espn-')], historySha256=hashlib.sha256((snapshot/'history.csv').read_bytes()).hexdigest()),
                  methodology=dict(name='Opponent-adjusted score ridge + paired error bootstrap', marketWeight=.25, independentWeight=.75, alpha=200, recencyHalfLifeDays=75, cutoffRule='Only completed game dates strictly earlier than min(target date, cutoff date). Same-day results excluded.', blowoutPoints=15, probabilityCaution='Empirical estimates; 5000 draws reduce Monte Carlo noise but do not establish calibration or eliminate model uncertainty.', calibration=report), calibration=report, games=games)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False))
    (output.parent/'calibration.json').write_text(json.dumps(report, indent=2, allow_nan=False))
    (output.parent/'replay.json').write_text(json.dumps(replays, separators=(',', ':'), allow_nan=False))
    render_report(result, output.parent/'forecasts.html')
    print(json.dumps(dict(output=str(output), games=len(games), residuals=len(archive), calibration=report['markets'])))


def render_report(result, path):
    from html import escape
    def number(value):
        return 'Unavailable' if value is None else f'{value:+g}'
    def percent(value):
        return 'Unavailable' if value is None else f'{value:.1%}'
    def breakeven(value):
        if value is None:
            return 'Unavailable'
        return percent(abs(value)/(abs(value)+100) if value < 0 else 100/(value+100))
    cards = []
    for game in result['games']:
        v, q, p = game['v1'], game['odds'], game['v1']['probabilities']
        home, away = escape(game['home']['name']), escape(game['away']['name'])
        injuries = ''.join(f"<li>{escape(row['team'])} · {escape(row['player'])} · {escape(str(row['status']))} · reported {escape(str(row['reportedAt']))}</li>" for row in game['injuries']['players']) or '<li>No injury rows reported. This does not prove full availability.</li>'
        rest = ''.join(f"<li>{escape(game[side]['code'])}: {value['daysOff']} scheduled days off; {'back-to-back' if value['backToBack'] else 'not a scheduled back-to-back'}; latest completed game {value['lastCompletedDate']}; previous scheduled game {value['previousScheduledDate']}.</li>" for side, value in game['v2']['rest'].items())
        warnings = ''.join(f'<li>{escape(note)}</li>' for note in game['warnings'])
        market = f"<p>Source: {escape(q['book'] or 'No available book')} via ESPN · fetched {escape(str(q['fetchedAt']))}. Exact book update time unknown.</p>"
        probability = f"<div class='metrics'><p><strong>Moneyline · model probability</strong><br>{away}: {percent(p['awayWin'])}<br>{home}: {percent(p['homeWin'])}</p><p><strong>Moneyline · quoted price target</strong><br>{away}: {number(q['awayMoneyline'])}, break-even {breakeven(q['awayMoneyline'])}<br>{home}: {number(q['homeMoneyline'])}, break-even {breakeven(q['homeMoneyline'])}</p><p><strong>Spread · home {number(q['homeSpread'])}</strong><br>Home cover {percent(p['homeCover'])}<br>Away cover {percent(p['awayCover'])}<br>Push {percent(p['spreadPush'])}</p><p><strong>Total · {q['total'] if q['total'] is not None else 'Unavailable'}</strong><br>Over {percent(p['over'])}<br>Under {percent(p['under'])}<br>Push {percent(p['totalPush'])}</p></div>"
        side = home if p['homeWin'] >= p['awayWin'] else away
        cards.append(f"<article><p class='date'>{escape(game['date'])} · {escape(game['tip'])}</p><h2>{away} at {home}</h2><div class='metrics'><p><strong>V1 center · away–home</strong><br><b>{v['awayScore']:.1f} – {v['homeScore']:.1f}</b></p><p><strong>Independent center · away–home</strong><br>{v['independentAwayScore']:.1f} – {v['independentHomeScore']:.1f}</p></div><p>Model side by win probability: <strong>{side}</strong>. Method: {escape(v['kind'].replace('_',' '))}. Price targets below are separate from the model side. Research / PASS pending independent validation; these unverified quotes create no betting action.</p>{probability}{market}<details><summary>Injury reports, rest, simulation and missing inputs</summary><h3>Schedule context</h3><ul>{rest}</ul><p>Schedule-derived rest assumes intervening games are played. Refresh for postponements and completed results.</p><h3>Injury report</h3><ul>{injuries}</ul><p>Expected minutes and player impacts are unavailable. V2 is unavailable, so these reports do not change the forecast.</p><h3>Simulation evidence</h3><p>{v['simulation']['count']:,} seeded draws from {v['simulation']['residualCount']} earlier paired errors. Latest residual date {v['simulation']['latestResidualDate']}. Latest training result {v['history']['latestDate']} across {v['history']['count']:,} games. Residual model: {escape(v['simulation']['residualModel'])}.</p><ul>{warnings}</ul><p><a href='{escape(q['source'],quote=True)}'>ESPN source</a></p></details></article>")
    metrics = result['calibration']['markets']
    baseline, blend = metrics['market_only'], metrics['market_blend']
    conclusion = 'Market-only beats V1 on the matched retrospective Brier diagnostic.' if baseline['count'] and baseline['count'] == blend['count'] and baseline['brier'] < blend['brier'] else 'No demonstrated independently validated improvement over the market.'
    diagnostic = ''.join(f"<li>{escape(name.replace('_',' '))}: {row['count']} games; Brier {row['brier'] if row['brier'] is not None else 'unavailable'}.</li>" for name,row in metrics.items())
    path.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Frozen NBA score replay</title><style>body{{font:16px system-ui;background:#101722;color:#edf0f5;margin:0;line-height:1.5}}main{{max-width:1100px;margin:auto;padding:24px}}h1{{font-size:28px}}h2{{font-size:22px}}article{{background:#192333;border:1px solid #465265;border-radius:12px;padding:20px;margin:20px 0}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}}.date{{color:#bad2ea}}a{{color:#96d5ff}}summary{{cursor:pointer;font-weight:650;padding:10px 0}}b{{font-size:24px}}li{{margin-bottom:7px}}@media(max-width:600px){{main{{padding:14px}}article{{padding:16px}}h1{{font-size:24px}}}}</style><main><h1>NBA frozen score replay · December 30–31, 2026</h1><p>Acquired {escape(result['asOf'])}. Training uses completed NBA calendar dates strictly before {escape(result['trainingCutoffDate'])}. This report contains only games scheduled after source acquisition.</p><p>V1 uses opponent-adjusted score ridge alpha 200, unpenalized intercept, estimated home advantage, 75-day recency half-life and half weight on previous-season results. The score center combines 75% independent and 25% market when spread and total are available. Missing quotes retain a labeled history-only forecast.</p><p>Each forecast has 5,000 seeded paired empirical error draws, rounded to integer final scores. Rounded ties add one point to the unrounded leader, with a seeded coin for exact latent ties. This approximates overtime, permits integer-line pushes and is also used in calibration. December 31 forecasts are provisional before intervening games. Bet365 event prices are unavailable; ESPN Draft Kings is the public fallback. No proven edge or betting action is claimed.</p>{''.join(cards)}<h2>Chronological diagnostic</h2><ul>{diagnostic}</ul><p><strong>{escape(conclusion)} Every displayed price is research / PASS pending independent validation.</strong></p><p>Market-only uses the market-implied margin and total plus its own earlier paired score-error distribution. Market blend and market-only use the same dated games when quotes exist; history-only may have additional games. Predictions clustered near 50% may indicate excessive shrinkage. These dates overlap the earlier study holdout and historical quote timestamps were not independently verified. No fresh untouched validation or V2 promotion is claimed.</p><p><a href="games.json">Full forecast and simulation JSON</a> · <a href="calibration.json">Reliability bins</a> · <a href="replay.json">Chronological evaluation records</a></p></main></html>""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    replay = sub.add_parser('replay')
    replay.add_argument('--history', required=True)
    replay.add_argument('--games', required=True)
    replay.add_argument('--cutoff', required=True)
    replay.add_argument('--output', required=True)
    board = sub.add_parser('build')
    board.add_argument('--snapshot', required=True)
    board.add_argument('--cutoff', default='2026-12-30')
    board.add_argument('--dates', nargs='+', default=['2026-12-30', '2026-12-31'])
    board.add_argument('--output', default='board/data/games.json')
    args = parser.parse_args()
    if args.command == 'build':
        return build(args)
    history = load_history(args.history)
    rows = []
    for game in json.loads(Path(args.games).read_text()):
        score, past = predict(history, game['date'], game['home'], game['away'], args.cutoff)
        rows.append(dict(game, homeScore=round(float(score[0]), 6), awayScore=round(float(score[1]), 6), history=past))
    Path(args.output).write_text(json.dumps({'games': rows}, indent=2, allow_nan=False))

if __name__ == '__main__':
    main()
