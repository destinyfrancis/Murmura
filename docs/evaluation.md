# How well does it work?

Tested on 29 December 2026. Everything here is small, so read it as a first look. A repeat with more cases could change
the picture.

## 1. Advice compared with one direct answer

One fictional case of each kind (`examples/`) was played by separate agents (Gemini). Two agents (Claude Sonnet) then
wrote advice in the same format: one saw only the material, the other saw the material and the finished simulation. Four
judges (two Claude Sonnet, two Claude Haiku) compared them without knowing which was which. Each pair was judged in both
orders.

| Kind | Votes for the simulation | Label |
|---|---|---|
| Business | 3 of 4 | – |
| Story | 2 of 4 | Experimental |
| Work | 1 of 4 | Experimental |
| Public message | 1 of 4 | Experimental |
| Love | 0 of 4 | Experimental |
| Marriage | 0 of 4 | Experimental |
| **Total** | **7 of 24** | |

After this test the skill was changed: the host now writes direct advice first and uses the run only to add to it or
correct it. **That change has not been tested.**

## 2. Real conflicts with known outcomes

The cases come from Kesten Green's research, where people playing roles predicted real decisions better than experts did
([paper](https://ideas.repec.org/a/eee/intfor/v21y2005i3p463-472.html),
[thesis with outcomes](https://openaccess.wgtn.ac.nz/articles/thesis/Forecasting_Decisons_in_Conflicts_Analogy_Game_Theory_Unaided_Judgement_and_Simulation_Compared/16945543)).
Names are partly disguised, but a model may still recognise some of them.

| Conflict | Simulation (1 run) | Direct answer (3 tries) |
|---|---|---|
| Artists' protest | wrong | 3 of 3 |
| Supermarket plan | wrong | 3 of 3 |
| Nurses' pay | right | 3 of 3 |
| Personal grievance | wrong | 2 of 3 |
| 55% pay plan | wrong | 0 of 3 |
| Telco takeover | not finished | 0 of 3 |
| Water dispute | not finished | 3 of 3 |
| Zenith investment | not finished | 3 of 3 |
| **On the five finished** | **1 of 5** | **11 of 15** |

Three were not finished because the model quota ran out. The simulated people tended to end in deadlock where the real
ones settled. For two of the five, a Claude agent read the final record instead of Gemini.

## 3. Do runs pass their own checks?

| Kind | People from material | Answer each other (0.5 needed) | Material changes the reaction (0.5 needed) | Result |
|---|---|---|---|---|
| Story | pass | 0.62 | 1.30 | pass |
| Public message | pass | 0.62 | 0.75 | pass |
| Business | pass | 0.75 | 1.35 | pass |
| Marriage | pass | 0.71 | 0.45 | fail |
| Love | pass | 0.48 | 0.82 | fail |
| Work | pass | 0.50 | 0.45 | fail |

The limits were not moved, but two measurements were corrected after early runs failed, and these same runs were scored
again with the corrected version. They are therefore not an independent test. The public message example was also reworded
after its run, and the new wording has not been played:

- **Answering each other** now counts only turns where someone has already spoken in that scene. The question to the actor
  was also made clearer, and all six were played again from the start.
- **Material changes the reaction** now compares with anyone in that role. Before, the comparison person still saw facts
  that gave the personality away. In a check on 12 people, asking the same person twice moved the first reaction by 0.19
  on average and went over 0.5 once. Removing everything the user said moved it by 0.69 and went over 0.5 eight times.

## What to test next

1. The new "direct advice first" step, with several real cases of each kind.
2. The three unfinished conflicts, and several runs of each instead of one.
3. Whether people who rehearse feel better prepared. That is the use this project is best suited to.
