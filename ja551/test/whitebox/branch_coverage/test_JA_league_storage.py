
import json
import tempfile
import unittest
from datetime import date

from league.models import League, Team, Match, Result
from league.setup.JA_league_storage import load_league, save_league

FOLDER = tempfile.mkdtemp()


def good():
    return {"version": 2,
            "league": {"name": "Sunday", "team_count": 2,
                       "season_start": "2026-08-01", "season_end": "2027-05-01",
                       "fmt": "single", "win_points": 3, "draw_points": 1, "loss_points": 0},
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


def make_league():
    league = League("Sunday", 2, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    league.teams.append(Team("T1", "T1", "AAA"))
    league.teams.append(Team("T2", "T2", "BBB"))
    first = Match("M1", 1, "T1", "T2")
    first.result = Result("M1", 2, 1)
    league.matches.append(first)
    league.matches.append(Match("M2", 2, "T2", "T1"))
    return league


class TestLeagueStorageBranch(unittest.TestCase):

    def testOpenFails(self):
        self.assertEqual(load_league(FOLDER + "/nothing.json")[1], ["file not found"])

    def testEmptyTrue(self):
        self.assertEqual(load(" ")[1], ["file is empty"])

    def testJsonFails(self):
        self.assertEqual(load("nope")[1], ["file is not valid JSON"])

    def testSectionMissingTrue(self):
        data = good()
        del data["version"]
        self.assertEqual(load_data(data)[1], ["missing section: version"])

    def testNewerTrue(self):
        data = good()
        data["version"] = 3
        self.assertEqual(load_data(data)[1], ["file version is too new"])

    def testOlderNoZones(self):
        data = good()
        data["version"] = 1
        self.assertEqual(load_data(data)[1], [])

    def testOlderWithZones(self):
        data = good()
        data["version"] = 1
        data["league"]["start_date"] = "2026-08-01"
        self.assertEqual(load_data(data)[1], [])

    def testDuplicateTrue(self):
        data = good()
        data["teams"].append({"id": "T1"})
        self.assertIn("duplicate team id", load_data(data)[1])

    def testHomeUnknownTrue(self):
        data = good()
        data["fixtures"][0]["home"] = "T9"
        self.assertEqual(load_data(data)[1], ["fixture has an unknown team"])

    def testAwayUnknownTrue(self):
        data = good()
        data["fixtures"][0]["away"] = "T9"
        self.assertEqual(load_data(data)[1], ["fixture has an unknown team"])

    def testResultMissingTrue(self):
        data = good()
        data["results"][0]["fixture"] = "M9"
        self.assertEqual(load_data(data)[1], ["result for a missing fixture"])

    def testAllFalse(self):
        self.assertEqual(load_data(good())[1], [])

    def testSaveWorks(self):
        self.assertEqual(save_league(make_league(), FOLDER + "/s2.json"), [])


    def testSaveFails(self):
        self.assertEqual(save_league(make_league(), FOLDER + "/no/s.json"), ["could not save the league"])


if __name__ == '__main__':
    unittest.main()
