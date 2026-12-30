import csv, json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class ReplayTest(unittest.TestCase):
    def test_public_replay_uses_only_games_before_target_and_returns_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            history=base/'history.csv'
            with history.open('w') as f:
                w=csv.writer(f);w.writerow(['date','home','away','home_score','away_score','season_y'])
                w.writerows([['2026-12-27','AAA','BBB',100,100,2027],['2026-12-28','BBB','AAA',100,100,2027],['2026-12-29','AAA','BBB',900,1,2027],['2026-12-30','BBB','AAA',1,900,2027]])
            games=base/'games.json';games.write_text(json.dumps([{'id':'x','date':'2026-12-29','home':'AAA','away':'BBB'}]))
            out=base/'result.json'
            run=subprocess.run([sys.executable,str(ROOT/'scripts/forecast.py'),'replay','--history',str(history),'--games',str(games),'--cutoff','2026-12-29','--output',str(out)],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            game=json.loads(out.read_text())['games'][0]
            self.assertEqual(game['history'],{'count':2,'latestDate':'2026-12-28'})
            self.assertEqual([game['homeScore'],game['awayScore']],[100.0,100.0])

if __name__=='__main__': unittest.main()
