"""The exam: a designer gets the paper, a fixed number of practice runs and one official score.

A designer is anything that answers the paper with an outline: a language model behind an API, an optimiser,
a person. All of them go through `sit`, so nobody gets more runs or more information than anybody else.
The rules are entry 9 of DECISIONS.md."""
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import cache

from . import judge, tasks
from .geometry import Polygon
from .tasks import Task

BUDGET = 8  # practice runs per attempt


@dataclass(frozen=True)
class Turn:
    """One exchange: what the designer answered and what the exam told it."""

    reply: str
    points: Polygon | None  # the outline read from the reply, None if there was none
    result: dict | None  # the practice judge's result for that outline
    feedback: str


# A designer sees the task, the paper and the turns so far, and answers in the paper's format.
# Language models read the paper; optimisers read the task, which holds the same facts as numbers.
Designer = Callable[[Task, str, list[Turn]], str]


def paper(task: Task, budget: int = BUDGET) -> str:
    """The task and the rules of the exam, as every designer reads them."""
    return "\n".join([
        tasks.describe(task),
        f"You have {budget} tunnel runs. After each answer you are told the drag of that outline.",
        "An answer that breaks a rule is refused and costs no run.",
        "Your outline with the lowest drag counts. A finer tunnel measures it again for the final score.",
    ])


def feedback(result: dict | None, runs_left: int) -> str:
    """What a designer is told after an answer."""
    if result is None:
        return f"No outline found. Answer with JSON only, in this form: {tasks.ANSWER_FORMAT}. Runs left: {runs_left}."
    if not result["ok"]:
        return f"Refused: {result['error']} That cost no run. Runs left: {runs_left}."
    return (f"Drag {result['drag']:.4f}, area {result['area']:.3f}, length {result['length']:.2f}. "
            f"Runs left: {runs_left}.")


@cache
def bare_cargo(task: Task, device: str | None, cells: int) -> float:
    """Official drag of the cargo alone: the number every design of this task is compared with."""
    return judge.official(task, [None], device, cells)[0]["drag"]


def sit(
    task: Task,
    designer: Designer,
    budget: int = BUDGET,
    device: str | None = None,
    official_cells: int = judge.OFFICIAL_CELLS,
) -> dict:
    """One attempt. The designer answers until its runs are used up; refused answers are free, but there
    are at most twice as many answers as runs. The best practice run is then scored by the official judge."""
    text = paper(task, budget)
    turns: list[Turn] = []
    runs = 0
    while runs < budget and len(turns) < 2 * budget:
        reply = designer(task, text, turns)
        points = tasks.read_answer(reply)
        result = judge.practice(task, [points], device)[0] if points is not None else None
        runs += bool(result and result["ok"])
        turns.append(Turn(reply, points, result, feedback(result, budget - runs)))

    record = {"runs": runs, "answers": len(turns), "turns": [asdict(turn) for turn in turns]}
    counted = [turn for turn in turns if turn.result and turn.result["ok"]]
    if not counted:
        return {"ok": False, "error": "no valid outline", **record}
    best = min(counted, key=lambda turn: turn.result["drag"])
    official = judge.official(task, [best.points], device, official_cells)[0]
    return {"ok": True, "points": best.points, "practice_drag": best.result["drag"], "drag": official["drag"],
            "spread": official["spread"], "bare_drag": bare_cargo(task, device, official_cells), **record}
