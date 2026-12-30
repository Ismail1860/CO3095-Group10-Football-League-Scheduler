import json
import tempfile
import unittest
from datetime import date

from league.setup.JA_league_storage import load_league, save_league


FOLDER = tempfile.mkdtemp()


def good():
    return {"version": 2,
            "league": {"name": "Sunday", "team_count": 2,
                       "start_date": "2026-08-01", "end_date": "2027-05-01",
                       "fmt": "single", "win_pts": 3, "draw_pts": 1, "loss_pts": 0},
            "teams": [{"id": "T1"}, {"id": "T2"}],
            "fixtures": [{"id": "M1", "home": "T1", "away": "T2"}],
            "results": [{"fixture": "M1"}]}


def load(text):
    path = FOLDER + "/test_league.json"
    f = open(path, "w")
    f.write(text)
    f.close()
    return load_league(path)


def load_data(data):
    return load(json.dumps(data))


class Team:
    def __init__(self, team_id):
        self.team_id = team_id


class Match:
    def __init__(self, match_id, home, away, result):
        self.match_id = match_id
        self.home_team_id = home
        self.away_team_id = away
        self.result = result


class League:
    def __init__(self):
        self.name = "Sunday"
        self.team_count = 2
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 1)
        self.fmt = "single"
        self.win_pts = 3
        self.draw_pts = 1
        self.loss_pts = 0
        self.teams = [Team("T1"), Team("T2")]
        self.fixtures = [Match("M1", "T1", "T2", "2-1"), Match("M2", "T2", "T1", None)]


class TestLeagueStoragePath(unittest.TestCase):

    def testPath1(self):
        self.assertEqual(load_league(FOLDER + "/nothing.json")[1], ["file not found"])

    def testPath2(self):
        self.assertEqual(load("")[1], ["file is empty"])

    def testPath3(self):
        self.assertEqual(load("{")[1], ["file is not valid JSON"])

    def testPath4FirstSection(self):
        data = good()
        del data["version"]
        self.assertEqual(load_data(data)[1], ["missing section: version"])

    def testPath5LastSection(self):
        data = good()
        del data["results"]
        self.assertEqual(load_data(data)[1], ["missing section: results"])

    def testPath6(self):
        data = good()
        data["version"] = 3
        self.assertEqual(load_data(data)[1], ["file version is too new"])

    def testPath7LoopsZero(self):
        data = good()
        data["teams"] = []
        data["fixtures"] = []
        data["results"] = []
        self.assertEqual(load_data(data)[1], [])

    def testPath8LoopsOnce(self):
        data = good()
        data["version"] = 1
        data["teams"] = [{"id": "T1"}]
        data["fixtures"] = [{"id": "M1", "home": "T1", "away": "T1"}]
        self.assertEqual(load_data(data)[1], [])

    def testPath9BothUnknown(self):
        data = good()
        data["fixtures"][0]["home"] = "X"
        data["fixtures"][0]["away"] = "Y"
        data["results"] = []
        self.assertEqual(load_data(data)[1], ["fixture has an unknown team", "fixture has an unknown team"])

    def testPath10SaveEmpty(self):
        league = League()
        league.teams = []
        league.fixtures = []
        path = FOLDER + "/s3.json"
        self.assertEqual(save_league(league, path), [])
        self.assertEqual(load_league(path)[1], [])

    def testPath11SaveFails(self):
        self.assertEqual(save_league(League(), FOLDER + "/no/s.json"), ["could not save the league"])


if __name__ == '__main__':
    unittest.main()
