"""The official judge: several grid positions, one mean, one spread."""
import math

from tunnel_taught import judge
from tunnel_taught.tunnel import Task, simulate

SMALL = Task(length=8.0, height=4.0, inlet_distance=2.0, flow_throughs=0.4)
KITE = [[-1.0, 0.1], [0.1, 0.45], [2.0, 0.0], [0.1, -0.45]]
OUTSIDE = [[-1.0, 0.1], [0.1, 0.45], [20.0, 0.0], [0.1, -0.45]]


def test_official_score_is_the_mean_over_the_grid_positions():
    result = judge.official(SMALL, [KITE], device="cpu", cells=8)[0]
    single = [simulate(SMALL, [KITE], 8, device="cpu", offset=position)[0]["drag"] for position in judge.POSITIONS]
    assert result["ok"] and result["drag_by_position"] == single
    assert math.isclose(result["drag"], sum(single) / len(single))
    assert math.isclose(result["spread"], max(single) - min(single)) and result["spread"] > 0.0


def test_official_judge_refuses_what_a_single_run_refuses():
    refused, scored = judge.official(SMALL, [OUTSIDE, None], device="cpu", cells=8)
    assert not refused["ok"] and "error" in refused and scored["ok"]


def test_practice_judge_is_one_run_of_the_page_tunnel():
    result = judge.practice(SMALL, [KITE], device="cpu")[0]
    single = simulate(SMALL, [KITE], judge.PRACTICE_CELLS, judge.PRACTICE_WALLS, device="cpu")[0]
    assert result["ok"] and result == single and result["walls"] == "staircase"
