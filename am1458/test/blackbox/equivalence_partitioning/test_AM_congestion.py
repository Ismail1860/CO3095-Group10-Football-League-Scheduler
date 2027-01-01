# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Anay Makan
# Function under test: check_congestion (Anay-7)

#the setup is team T1 in a league with T2 and T3, a 7 day window and a limit of 3 matches
#the last match of the season is round 38 on 15 May, round 36 is on 1 May so the final 3 rounds start then

#Partitions

"""
e1 team exists, e2 no team exists
e3 window has 1 day or more, e4 has no window
e5 league matches r counted, e6 cp matches r counted too
e7 is under the limit so its okay
e8 is one over the limit so a warning is given
e9 has two or more over the limit so critical alert
e10 postponed match with no new date isnt counted
e11 postponed with a new date is counted
e12, 2 or more away trips over 200 miles so it rises one level
e13 only 1 away trip over 200 miles so we have no change
e14 window ends in the final 3 rounds, goes up one level
e15 critical so it can't raise above
e16 worst window and its dates are returned
e17 team has no match so it's okay

"""

from datetime import date

from league.constants import CheckStatus, MatchStatus
from league.models import Match, CupRound
from league.constraints.AM_congestion import check_congestion

TEAMS = ["T1", "T2", "T3"]


def end_of_season():
    #t1 aren't in these two matches, used to set where final 3 rounds start
    return [Match("F36", 36, "T2", "T3", match_date=date(2027, 5, 1)),
            Match("F38", 38, "T2", "T3", match_date=date(2027, 5, 15))]


def home_games(how_many):
    #team 1 plays at home on days in a row starting at 4th January
    fixtures = []
    for i in range(how_many):
        fixtures.append(Match("G" + str(i), 5, "T1", "T2", match_date=date(2027, 1, 4 + i)))
    return fixtures


#ac1 e2
#input team T9, not in the league
#expected CRITICAL, doesn't exist, no dates
def test_unknown_team_is_rejected():
    result, start, end = check_congestion("T9", TEAMS, end_of_season(), [], {}, 7, 3)
    assert result.status == CheckStatus.CRITICAL
    assert "does not exist" in result.messages[0]
    assert start is None
    assert end is None


#ac2 e4
#input window of 0 days
#expected CRITICAL, window must be at least 1 day, no dates
def test_zero_day_window_is_rejected():
    result, start, end = check_congestion("T1", TEAMS, end_of_season(), [], {}, 0, 3)
    assert result.status == CheckStatus.CRITICAL
    assert "at least 1 day" in result.messages[0]
    assert start is None


#ac2 e4
#input window of -5 days
#expected CRITICAL, rejected the same as 0
def test_negative_window_is_rejected():
    result, start, end = check_congestion("T1", TEAMS, end_of_season(), [], {}, -5, 3)
    assert result.status == CheckStatus.CRITICAL


#ac4 e1 e3 e5 e7
#input 3 home games in 7 days, limit 3
#expected OK, window 4 to 10 January
def test_at_the_limit_is_ok():
    fixtures = home_games(3) + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.OK
    assert result.messages == []
    assert start == date(2027, 1, 4)
    assert end == date(2027, 1, 10)


#ac5 e8
#input 4 games in 7 days, limit 3
#expected WARNING, 4 matches
def test_one_over_the_limit_is_a_warning():
    fixtures = home_games(4) + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.WARNING
    assert "4 matches" in result.messages[0]


#ac6 e9
#input 5 games in 7 days, limit 3
#expected CRITICAL, 5 matches
def test_two_over_the_limit_is_critical():
    fixtures = home_games(5) + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.CRITICAL
    assert "5 matches" in result.messages[0]


#ac3 e6
#input 3 league games and a cup game on 8 January
#expected WARNING because the cup game makes it 4
def test_cup_match_is_counted():
    fixtures = home_games(3) + end_of_season()
    cup = CupRound("C1", "FA Cup", date(2027, 1, 8), ["T1"])
    result, start, end = check_congestion("T1", TEAMS, fixtures, [cup], {}, 7, 3)
    assert result.status == CheckStatus.WARNING
    assert "4 matches" in result.messages[0]


#ac7 e10
#input 3 games and a postponed game that hasn't got a new date
#expected OK because the postponed game isn't counted
def test_postponed_match_without_new_date_is_not_counted():
    postponed = Match("P1", 5, "T1", "T2", match_date=date(2027, 1, 9),
                      status=MatchStatus.POSTPONED)
    fixtures = home_games(3) + [postponed] + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.OK


#ac7 e11
#input 3 games and a postponed game moved to 9 January (old date in its history)
#expected WARNING because the moved game is counted
def test_postponed_match_with_new_date_is_counted():
    postponed = Match("P1", 5, "T1", "T2", match_date=date(2027, 1, 9),
                      status=MatchStatus.POSTPONED)
    postponed.date_history.append(date(2027, 1, 2))
    fixtures = home_games(3) + [postponed] + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.WARNING


#ac8 e12
#input 2 away games, 250 and 300 miles, in the window (only 2 games so normally OK)
#expected WARNING, gone up one level because of the travel
def test_two_long_away_trips_go_up_a_level():
    fixtures = [Match("A1", 5, "T2", "T1", match_date=date(2027, 1, 4)),
                Match("A2", 6, "T3", "T1", match_date=date(2027, 1, 6))] + end_of_season()
    miles = {"A1": 250, "A2": 300}
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], miles, 7, 3)
    assert result.status == CheckStatus.WARNING
    assert "over 200 miles" in result.messages[1]


#ac8 e13
#input 2 away games, 250 and 100 miles
#expected OK, only 1 trip is over 200 miles
def test_one_long_away_trip_does_not_change_level():
    fixtures = [Match("A1", 5, "T2", "T1", match_date=date(2027, 1, 4)),
                Match("A2", 6, "T3", "T1", match_date=date(2027, 1, 6))] + end_of_season()
    miles = {"A1": 250, "A2": 100}
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], miles, 7, 3)
    assert result.status == CheckStatus.OK


#ac9 e14
#input 1 game on 8 May, which is in the final 3 rounds
#expected WARNING, gone up one level, window 8 to 14 May
def test_window_in_final_three_rounds_goes_up_a_level():
    fixtures = [Match("L1", 37, "T1", "T2", match_date=date(2027, 5, 8))] + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.WARNING
    assert "final 3 rounds" in result.messages[1]
    assert start == date(2027, 5, 8)
    assert end == date(2027, 5, 14)


#ac8 ac9 e15
#input 5 games (already CRITICAL) that are also in the final 3 rounds
#expected still CRITICAL, it can't go any higher
def test_critical_cannot_go_higher():
    fixtures = []
    for i in range(5):
        fixtures.append(Match("L" + str(i), 37, "T1", "T2", match_date=date(2027, 5, 2 + i)))
    fixtures = fixtures + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.CRITICAL


#ac10 e16
#input 2 games in January and 4 games in February
#expected WARNING for the February window 1 to 7 February
def test_worst_window_is_returned():
    fixtures = home_games(2)
    for i in range(4):
        fixtures.append(Match("X" + str(i), 9, "T1", "T2", match_date=date(2027, 2, 1 + i)))
    fixtures = fixtures + end_of_season()
    result, start, end = check_congestion("T1", TEAMS, fixtures, [], {}, 7, 3)
    assert result.status == CheckStatus.WARNING
    assert start == date(2027, 2, 1)
    assert end == date(2027, 2, 7)


#ac10 e17
#input T1 has no matches at all
#expected OK with no dates
def test_team_with_no_matches_is_ok():
    result, start, end = check_congestion("T1", TEAMS, end_of_season(), [], {}, 7, 3)
    assert result.status == CheckStatus.OK
    assert start is None
    assert end is None