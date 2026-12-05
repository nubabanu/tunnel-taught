# Decisions

Each entry gives the choice, the reason, and the measurement behind it where there is one.
The numbers come from our own runs; the script that reproduces each one is named.

## 1. The judge is a flow solver, not a model

Every shape is scored by simulating the flow around it and measuring the drag.
A language model as judge can be argued with, flattered or gamed; a drag coefficient cannot.
It also makes the score a usable training reward: it is cheap, repeatable and has no labels written by hand.

## 2. Lattice Boltzmann, two relaxation times

The solver is D2Q9 lattice Boltzmann with two relaxation times and the "magic" parameter 3/16.

- One short update rule per cell, the same for every cell. The identical step runs on a graphics card,
  in a browser (WebGPU) and on a processor, so a visitor's browser and the referee compute the same thing.
- With a single relaxation time the effective position of a bounce-back wall moves when the viscosity changes.
  With two relaxation times and the parameter 3/16 a straight wall sits exactly halfway between cells for every viscosity,
  so a shape does not change size when the Reynolds number changes.

## 3. Checked against a published benchmark before any design was scored

Flow around a cylinder in a channel, Schaefer and Turek (1996), cases 2D-1 and 2D-2. The channel has solid walls
and a parabolic inlet, so the referee has a channel mode for this check; the exam tunnel is open.
Script: `python scripts/validate_referee.py e`. Numbers: `results/benchmark_channel.jsonl`.

Steady case, Re 20. Reference: drag 5.57 to 5.59, lift 0.0104 to 0.0110.

| Cells per diameter | Walls | Mean wind | Drag | Lift |
|---|---|---|---|---|
| 20 | staircase | 0.04 | 5.725 | 0.0108 |
| 20 | curved | 0.04 | 5.676 | 0.0101 |
| 40 | staircase | 0.04 | 5.697 | 0.0112 |
| 40 | curved | 0.04 | 5.660 | 0.0105 |
| 40 | curved | 0.02 | 5.607 | 0.0104 |
| 40 | curved | 0.01 | 5.594 | 0.0104 |

Shedding case, Re 100. Reference: peak drag 3.22 to 3.24, peak lift 0.99 to 1.01, Strouhal number 0.295 to 0.305.

| Cells per diameter | Walls | Mean wind | Peak drag | Peak lift | Strouhal |
|---|---|---|---|---|---|
| 20 | staircase | 0.04 | 3.398 | 1.094 | 0.299 |
| 20 | curved | 0.04 | 3.355 | 1.023 | 0.300 |
| 40 | curved | 0.04 | 3.276 | 1.008 | 0.302 |
| 40 | curved | 0.02 | 3.251 | 0.992 | 0.302 |

What the tables say:

- The shedding frequency is inside the reference band on every grid.
- Staircase walls leave the drag 2 to 2.6 % high and the peak lift 9 % high. Curved walls remove about a third
  of the drag error and most of the lift error (entry 8).
- The rest is compressibility. Lattice Boltzmann solves a slightly compressible fluid, and that error grows with
  the square of the wind speed. Halving the wind twice moves the drag from 5.660 to 5.607 to 5.594: the second
  halving removes a quarter of what the first removed, as the theory says. Continued to zero speed that gives
  5.589, the upper edge of the reference band.
- At the slowest wind the steady drag is 0.06 % above the band. In the shedding case at half speed the peak lift
  and the frequency are inside their bands and the peak drag is 0.3 % above its band.

In the benchmark this error is 1.3 % at a peak inlet speed of 0.06, which is the wind of the exam tunnel. There
it has not been measured separately. It acts on every shape, and a slower wind costs proportionally more
steps, so the exam keeps the speed and states the error.

## 4. The score is drag averaged over whole shedding periods

Behind a bluff body the wake sheds vortices and the drag oscillates. A plain time average depends on where
the averaging window happens to end. So the mean is taken over the second half of the run, and when the
lift swings by more than 0.01 the window is cut to whole periods between upward zero crossings of the lift.

## 5. The run starts from a fixed, divergence-free disturbance

A symmetric body in a symmetric start state can stay symmetric for a long time and never start shedding.
The start state therefore carries a side wind of 1 % of the wind speed that varies along the tunnel.
It is fixed, so the same shape always gets the same score. It is divergence-free on purpose: our first
disturbance was not, it sent sound waves through the tunnel and the lift signal of a streamlined body read
0.87 instead of 0.07. We stopped the trial that was running, fixed it and started again from zero.

## 6. A score from one grid is not trusted on its own

In the first trial six shapes were scored at 12 cells per cargo diameter and again at 24.
Each drag moved by 1 to 2.5 %, the top three kept their order, and places four and five swapped.
So a gap of a percent or two on the coarse grid is not a result. That observation started the study
in entry 8, and the single fine run was replaced by the official judge described there.

## 7. Single precision stores the distance from rest

On a graphics card the populations are stored as their difference from the rest state.
At low speed the populations differ from their rest values only in the fourth digit, and single precision
has seven; storing the difference keeps all seven for the part that carries the flow.
Measured: the WebGPU solver gives 1.5583 for the bare cargo where the double precision solver gives 1.558,
and 1.1582 against 1.1584 for a streamlined body.

## 8. Two judges: a quick practice run and an official score

One run of the tunnel depends on where the body happens to sit on the grid. Move a shape by a quarter of
a cell and its drag changes, although nothing physical has changed.

The study: the six shapes of the first trial (the bare cargo, four designs by language models, the best
of a random search), each at four positions on the grid, at 12, 16 and 24 cells per cargo diameter, with
both wall rules. The reference is a run at 48 cells with curved walls at two positions, which agree to
0.5 % or better. Script: `python scripts/judge_study.py`. Numbers: `results/judge_study.jsonl`.

| Cells per diameter | Walls | Spread between the four positions | Error of the four-position mean |
|---|---|---|---|
| 12 | staircase | 2.5 to 9.8 % | +1.5 to +3.2 % |
| 12 | curved | 1.2 to 11.1 % | -0.4 to +3.4 % |
| 16 | staircase | 1.5 to 8.8 % | +1.2 to +1.9 % |
| 16 | curved | 1.2 to 3.6 % | -0.2 to +1.6 % |
| 24 | staircase | 1.0 to 4.7 % | +0.6 to +1.1 % |
| 24 | curved | 0.4 to 1.4 % | +0.1 to +0.5 % |

Each range runs over the six shapes.

What the table says:

- At 12 cells one run does not measure the shape alone. The bare cargo reads between 1.446 and 1.593
  with staircase walls, depending only on its position. The five designs of the trial lay within 6 % of
  each other.
- For a ranking the error that all shapes share does not matter; the error that differs from shape to
  shape does. With 24 cells, curved walls and four positions the six errors lie within 0.4 points of each
  other. In single runs at 12 cells they lie 1.6 points apart with staircase walls and 8.7 points apart
  with curved walls.
- Curved walls do not rescue a coarse grid. At 12 cells and one position the jagged shape from the random
  search read 3.8 % too low with curved walls and would have won the trial. On the reference grid it is third.
- The position effect shrinks as the grid gets finer and shrinks faster with curved walls, which is what
  a resolution error does.

So there are two judges (`src/tunnel_taught/judge.py`):

- **Official.** 24 cells per diameter, curved walls, the mean over four grid positions. It reports the
  spread, the largest minus the smallest of the four runs, and two shapes that are closer than their spreads
  are reported as tied. It costs 32 practice runs: 8 for the grid and 4 for the positions.
- **Practice.** 12 cells, staircase walls, one position. This is exactly the tunnel of the web page, so a
  designer who searches and a visitor who draws see the same number. It is good enough to search with and
  is never used to rank.

The first trial under both judges (`python scripts/score_trial.py`, `results/trial_official.json`):

| Shape | Practice | Official | Spread | Reference, 48 cells |
|---|---|---|---|---|
| Bare cargo | 1.558 | 1.519 | 0.021 | 1.511 |
| Claude Fable | 1.126 | 1.103 | 0.006 | 1.098 |
| Claude Sonnet | 1.139 | 1.104 | 0.008 | 1.101 |
| Random search | 1.157 | 1.132 | 0.015 | 1.131 |
| Claude Opus | 1.190 | 1.151 | 0.008 | 1.146 |
| Claude Haiku | 1.183 | 1.161 | 0.005 | 1.156 |

The official order is the order on the reference grid. The first two are tied: 0.001 apart with spreads of
0.006 and 0.008. The practice board had Haiku ahead of Opus and Fable 1.2 % ahead of Sonnet, and neither
holds. Every designer had a single attempt, so this ranks six shapes and says nothing yet about the designers.

What this entry does not cover: the reference at 48 cells still carries the compressibility error of entry 3
and the effect of the neighbouring tunnels. Both act on every shape. Six shapes are also a small sample.

## 9. The exam: eight practice runs, the best one is scored officially

One attempt (`src/tunnel_taught/exam.py`): the designer reads the paper, answers with an outline, is told
the practice drag and answers again, until eight runs are used. Its outline with the lowest practice drag
is then scored by the official judge.

- Every kind of designer goes through the same function with the same paper: language models, optimisers,
  people. Nobody gets more runs or more information.
- An answer that cannot be read or that breaks a rule costs no run. The judge refuses such an outline
  before the tunnel starts, and a slip in the format should not count like a bad design. To keep an attempt
  finite there are at most twice as many answers as runs.
- The designer does not pick its final outline; the best practice run counts. The first trial worked that
  way, and it puts the weakness of the practice judge on the table: whatever a designer gains by fitting
  the coarse grid, the official score takes away again (entry 8).
- Language models answer in plain text and the exam reads the outline out of the reply. No tool-calling
  interface is needed, so any model behind a chat endpoint can sit the exam, including small ones.

Eight runs is a choice and not a measurement. It is what the first trial used, and it is few enough that a
designer has to think and cannot simply search. How the results change with the budget is still to be measured.
