import json
import unittest
from datetime import date

from league.models import League, Team, Match, Result
from league.setup.JA_league_storage import load_league, save_league


def good():
    return {"version": 2,
            "league": {"name": "Sunday", "team_count": 2,
                       "season_start": "2026-08-01", "season_end": "2027-05-01",
                       "fmt": "single", "win_points": 3, "draw_points": 1, "loss_points": 0},
            "teams": [{"id": 1}, {"id": 2}],
            "fixtures": [{"id": 10, "home": 1, "away": 2}],
            "results": [{"fixture": 10}]}


def load(text):
    f = open("test_league.json", "w")
    f.write(text)
    f.close()
    league, errors = load_league("test_league.json")
    return errors


def make_league():
    league = League("Sunday", 2, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    league.teams.append(Team("T1", "T1", "AAA"))
    league.teams.append(Team("T2", "T2", "BBB"))
    first = Match("M1", 1, "T1", "T2")
    first.result = Result("M1", 2, 1)
    league.matches.append(first)
    league.matches.append(Match("M2", 2, "T2", "T1"))
    return league


class TestLeagueStorage(unittest.TestCase):

    def testFileNotFound(self):
        league, errors = load_league("no_such_file.json")
        self.assertEqual(errors, ["file not found"])

    def testEmptyFile(self):
        self.assertEqual(load(""), ["file is empty"])

    def testInvalidJson(self):
        self.assertEqual(load("{bad"), ["file is not valid JSON"])

    def testMissingSection(self):
        data = good()
        del data["teams"]
        self.assertEqual(load(json.dumps(data)), ["missing section: teams"])

    def testVersionTooNew(self):
        data = good()
        data["version"] = 3
        self.assertEqual(load(json.dumps(data)), ["file version is too new"])

    def testOldVersion(self):
        data = good()
        data["version"] = 1
        self.assertEqual(load(json.dumps(data)), [])

    def testDuplicateTeam(self):
        data = good()
        data["teams"].append({"id": 1})
        self.assertEqual(load(json.dumps(data)), ["duplicate team id"])

    def testUnknownTeam(self):
        data = good()
        data["fixtures"].append({"id": 11, "home": 1, "away": 9})
        self.assertEqual(load(json.dumps(data)), ["fixture has an unknown team"])

    def testMissingFixture(self):
        data = good()
        data["results"].append({"fixture": 99})
        self.assertEqual(load(json.dumps(data)), ["result for a missing fixture"])

    def testSaveWorks(self):
        self.assertEqual(save_league(make_league(), "test_league.json"), [])

    def testSaveFails(self):
        errors = save_league(make_league(), "no_folder/test_league.json")
        self.assertEqual(errors, ["could not save the league"])


if __name__ == '__main__':
    unittest.main()