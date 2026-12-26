"""Integration test for Yousef's fixture generation pipeline."""

from datetime import date

from league.models import League, Team, Stadium
from league.fixtures.YE_fixture_builder import generate_fixture_list


def test_generate_real_fixture_list():
    teams = []
    stadiums = []

    for i, team_id in enumerate(["A", "B", "C", "D", "E", "F"]):
        stadium_id = f"S{i + 1}"

        teams.append(
            Team(
                team_id=team_id,
                name=f"Team {team_id}",
                short_code=team_id,
                stadium_id=stadium_id,
            )
        )

        stadiums.append(
            Stadium(
                stadium_id=stadium_id,
                name=f"Stadium {team_id}",
                capacity=20000,
                tenant_ids=[team_id],
            )
        )

    league = League(
        name="Integration Test League",
        team_count=6,
        fmt="single",
        season_start=date(2027, 1, 1),
        season_end=date(2027, 5, 31),
        win_points=3,
        draw_points=1,
        loss_points=0,
        teams=teams,
        stadiums=stadiums,
    )

    success, messages = generate_fixture_list(
        league,
        date(2026, 12, 1),
    )

    assert success is True, messages
    assert len(league.matches) == 6
    assert len(league.generated_team_ids) == 4
    assert league.byes == []
