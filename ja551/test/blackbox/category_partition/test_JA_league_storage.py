import json
import tempfile
import unittest

from league.setup.JA_league_storage import load_league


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


class TestLeagueStorageCategoryPartition(unittest.TestCase):

    def testFrame1Missing(self):
        self.assertEqual(load_league(FOLDER + "/nothing.json")[1], ["file not found"])

    def testFrame2Empty(self):
        self.assertEqual(load("  ")[1], ["file is empty"])

    def testFrame3Invalid(self):
        self.assertEqual(load("[1, 2")[1], ["file is not valid JSON"])

    def testFrame4MissingSection(self):
        data = good()
        del data["results"]
        self.assertEqual(load_data(data)[1], ["missing section: results"])

    def testFrame5Newer(self):
        data = good()
        data["version"] = 5
        self.assertEqual(load_data(data)[1], ["file version is too new"])

    def testFrame6DuplicateTeam(self):
        data = good()
        data["teams"].append({"id": "T2"})
        self.assertIn("duplicate team id", load_data(data)[1])

    def testFrame7UnknownTeam(self):
        data = good()
        data["fixtures"][0]["home"] = "T7"
        self.assertIn("fixture has an unknown team", load_data(data)[1])

    def testFrame8MissingFixture(self):
        data = good()
        data["results"][0]["fixture"] = "M5"
        self.assertIn("result for a missing fixture", load_data(data)[1])

    def testFrame9Current(self):
        league, errors = load_data(good())
        self.assertEqual((errors, league.name), ([], "Sunday"))

    def testFrame10Older(self):
        data = good()
        data["version"] = 1
        league, errors = load_data(data)
        self.assertEqual((errors, league.name), ([], "Sunday"))


if __name__ == '__main__':
    unittest.main()