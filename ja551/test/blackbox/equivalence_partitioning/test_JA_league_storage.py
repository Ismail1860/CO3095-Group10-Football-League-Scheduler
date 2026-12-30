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


class TestLeagueStorage(unittest.TestCase):

    def testValidFile(self):
        league, errors = load(json.dumps(good()))
        self.assertEqual(errors, [])
        self.assertEqual(league.name, "Sunday")

    def testFileNotFound(self):
        league, errors = load_league(FOLDER + "/missing.json")
        self.assertEqual(errors, ["file not found"])

    def testEmptyFile(self):
        league, errors = load("   ")
        self.assertEqual(errors, ["file is empty"])

    def testInvalidJson(self):
        league, errors = load("{not json")
        self.assertEqual(errors, ["file is not valid JSON"])

    def testMissingSection(self):
        data = good()
        del data["fixtures"]
        league, errors = load(json.dumps(data))
        self.assertEqual(errors, ["missing section: fixtures"])

    def testVersionTooNew(self):
        data = good()
        data["version"] = 3
        league, errors = load(json.dumps(data))
        self.assertEqual(errors, ["file version is too new"])

    def testOlderVersionMigrated(self):
        data = good()
        data["version"] = 1
        league, errors = load(json.dumps(data))
        self.assertEqual(errors, [])

    def testDuplicateTeamId(self):
        data = good()
        data["teams"].append({"id": "T1"})
        league, errors = load(json.dumps(data))
        self.assertIn("duplicate team id", errors)

    def testFixtureUnknownTeam(self):
        data = good()
        data["fixtures"][0]["away"] = "T9"
        league, errors = load(json.dumps(data))
        self.assertIn("fixture has an unknown team", errors)

    def testResultMissingFixture(self):
        data = good()
        data["results"][0]["fixture"] = "M9"
        league, errors = load(json.dumps(data))
        self.assertIn("result for a missing fixture", errors)

    def testSaveWorks(self):
        path = FOLDER + "/saved.json"
        self.assertEqual(save_league(League(), path), [])
        league, errors = load_league(path)
        self.assertEqual(errors, [])
        self.assertEqual(league.name, "Sunday")

    def testSaveWritesTempFile(self):
        path = FOLDER + "/saved2.json"
        save_league(League(), path)
        league, errors = load_league(path + ".tmp")
        self.assertEqual(errors, [])

    def testSaveFails(self):
        path = FOLDER + "/no_such_folder/saved.json"
        self.assertEqual(save_league(League(), path), ["could not save the league"])


if __name__ == '__main__':
    unittest.main()