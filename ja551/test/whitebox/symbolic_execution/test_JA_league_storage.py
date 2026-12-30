import json
import unittest

from league.setup.JA_league_storage import load_league, save_league


def good():
    return {"version": 2,
            "league": {"name": "Sunday", "team_count": 2,
                       "start_date": "2026-08-01", "end_date": "2027-05-01",
                       "fmt": "single", "win_pts": 3, "draw_pts": 1, "loss_pts": 0},
            "teams": [{"id": 1}, {"id": 2}],
            "fixtures": [{"id": 10, "home": 1, "away": 2}],
            "results": [{"fixture": 10}]}


def load(text):
    f = open("test_league.json", "w")
    f.write(text)
    f.close()
    league, errors = load_league("test_league.json")
    return errors


class League:
    def to_dict(self):
        return good()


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
        self.assertEqual(save_league(League(), "test_league.json"), [])

    def testSaveFails(self):
        errors = save_league(League(), "no_folder/test_league.json")
        self.assertEqual(errors, ["could not save the league"])


if __name__ == '__main__':
    unittest.main()
