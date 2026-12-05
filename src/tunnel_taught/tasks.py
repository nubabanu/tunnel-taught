"""Tasks: the rules of one tunnel, how a task is drawn at random, how it is put to a designer in words,
and how an answer is read.

A designer (a language model, an optimiser or a person) sees only the text from `describe`.
Keeping that text and the parser here means every designer gets exactly the same exam paper.
"""
import json
import math
from dataclasses import dataclass

import numpy as np

from . import geometry

ANSWER_FORMAT = '{"points": [[x, y], [x, y], ...]}'


@dataclass(frozen=True)
class Task:
    """One tunnel and its rules. The first cargo circle sits at the origin and its diameter is the unit of
    length; the Reynolds number is built on that unit and the wind speed."""

    length: float = 20.0
    height: float = 10.0
    inlet_distance: float = 5.0  # from the inlet to the origin
    cargos: tuple[tuple[float, float, float], ...] = ((0.0, 0.0, 1.0),)  # circles as (x, y, diameter)
    reynolds: float = 100.0
    wind_speed: float = 0.06  # lattice units; low, so the air stays nearly incompressible
    flow_throughs: float = 8.0
    x_min: float = -3.0  # build box: polygon points must stay inside
    x_max: float = 9.0
    y_max: float = 2.0
    max_vertices: int = 64
    max_length: float | None = None  # limit on the finished body along the wind
    max_area: float | None = None  # limit on the area of the finished body
    # Solid walls at top and bottom and a parabolic inlet with wind_speed as its mean. This is the set-up of
    # the published benchmark the solver is checked against; the tunnel of the exam is open (periodic).
    channel: bool = False


def sample(rng: np.random.Generator) -> Task:
    """Draw a task: cargo layout, Reynolds number and optional limits. The tunnel itself stays the same."""
    cargos = [(0.0, 0.0, 1.0)]  # the first cargo fixes the origin and the unit of length
    for _ in range(rng.choice([0, 1, 2], p=[0.5, 0.3, 0.2])):
        d = round(float(rng.uniform(0.4, 1.0)), 2)
        x, y = round(float(rng.uniform(-0.5, 3.0)), 2), round(float(rng.uniform(-0.7, 0.7)), 2)
        # A second cargo almost inside the first changes nothing; ask for visibly separate ones.
        if all(math.hypot(x - cx, y - cy) > 0.3 * (d + cd) for cx, cy, cd in cargos):
            cargos.append((x, y, d))
    bare = Task(cargos=tuple(cargos), reynolds=float(rng.choice([50, 75, 100, 150])))
    max_length = max_area = None
    if rng.random() < 0.5:  # a length limit rules out the long tail that otherwise always wins
        max_length = round(geometry.body_length(bare, None) + float(rng.uniform(0.5, 5.0)), 1)
    if rng.random() < 0.3:  # an area limit stands for a material budget
        max_area = round(float(rng.uniform(1.3, 2.5)) * geometry.body_area(bare, None), 2)
    return Task(cargos=bare.cargos, reynolds=bare.reynolds, max_length=max_length, max_area=max_area)


def describe(task: Task) -> str:
    """The exam paper: everything a designer needs, nothing about how others solved it."""
    circles = ", ".join(f"centre ({x:g}, {y:g}) diameter {d:g}" for x, y, d in task.cargos)
    limits = []
    if task.max_length is not None:
        limits.append(f"the finished body may be at most {task.max_length:g} long in x")
    if task.max_area is not None:
        limits.append(f"its area may be at most {task.max_area:g}")
    return "\n".join([
        "A wind tunnel, seen from the side. The wind blows in the +x direction.",
        f"Reynolds number {task.reynolds:g}, based on the wind speed and a length of 1.",
        f"Cargo that must travel through it, as circles: {circles}.",
        "You design one closed outline. The body is your outline together with the cargo.",
        f"Your outline must stay inside x from {task.x_min:g} to {task.x_max:g} and y from {-task.y_max:g} "
        f"to {task.y_max:g}, with 3 to {task.max_vertices} vertices.",
        ("Limits: " + "; ".join(limits) + ".") if limits else "There is no limit on length or area.",
        "Goal: the lowest time-averaged drag on the body.",
        f"Answer with JSON only, in this form: {ANSWER_FORMAT}",
    ])


def read_answer(text: str) -> list[list[float]] | None:
    """Pull the outline out of a designer's reply. None if there is no usable one.

    Models wrap answers in prose or code fences, so the last JSON object that has "points" is taken.
    """
    decoder = json.JSONDecoder()
    found = None
    for start in (i for i, ch in enumerate(text) if ch == "{"):
        try:
            value, _ = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and isinstance(value.get("points"), list):
            found = value["points"]
    if found is None:
        return None
    try:
        points = [[float(p[0]), float(p[1])] for p in found]
    except (TypeError, ValueError, IndexError):
        return None
    return points if all(math.isfinite(v) for p in points for v in p) else None
