"""Grade the spread monitor's first paper signals against ESPN finals."""
import argparse
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from monitor import BOARD, EASTERN, read_json, timestamp


def settle(rows, finals):
    groups = defaultdict(lambda: dict(wins=0, losses=0, pushes=0, pending=0,
                                      stake_cents=0, net_cents=0))
    tickets, seen = [], set()
    for row in rows:
        identity = (row['source'], row['book'], row['opening_basis'], row['event'])
        if not row['first_trigger'] or identity in seen:
            continue
        seen.add(identity)
        group = groups[identity[:-1]]
        side = row['teams'].index(row['trigger_side'])
        ticket = dict(event=row['event'], team=row['trigger_side'], source=row['source'],
                      book=row['book'], basis=row['opening_basis'], line=row['line'][side],
                      price=row['prices'][side], observed_at=row['observed_at'])
        score = finals.get(row['event'])
        if score is None:
            group['pending'] += 1
            tickets.append(ticket | {'result': 'pending'})
            continue
        adjusted = score[side] - score[1 - side] + Decimal(ticket['line'])
        price = ticket['price']
        profit = Decimal(price * 10) if price > 0 else Decimal(100000) / -price
        result, net = ('wins', int(profit.quantize(Decimal(1), rounding=ROUND_HALF_UP))) if adjusted > 0 else (
            ('losses', -1000) if adjusted < 0 else ('pushes', 0))
        group[result] += 1
        group['stake_cents'] += 1000
        group['net_cents'] += net
        tickets.append(ticket | {'result': result, 'net_cents': net})
    return dict(tickets=tickets, groups=[
        dict(source=key[0], book=key[1], basis=key[2], **value,
             roi=value['net_cents'] / value['stake_cents'] if value['stake_cents'] else None)
        for key, value in sorted(groups.items())
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations', type=Path)
    args = parser.parse_args()
    rows = [row for line in args.observations.open() if (row := json.loads(line))['first_trigger']]
    days = {timestamp(row['tip']).astimezone(EASTERN).strftime('%Y%m%d') for row in rows}
    finals = {}
    for day in sorted(days):
        board, _ = read_json(BOARD, {'dates': day, 'limit': 100})
        for event in board.get('events', []):
            competition = event['competitions'][0]
            if competition['status']['type']['name'] != 'STATUS_FINAL':
                continue
            scores = {team['homeAway']: int(team['score']) for team in competition['competitors']}
            finals[event['id']] = [scores['home'], scores['away']]
    print(json.dumps(settle(rows, finals), indent=2))


if __name__ == '__main__':
    main()
