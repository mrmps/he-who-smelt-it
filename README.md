# He Who Smelt It

I simulated **192 farts in a six-person elevator** to fact-check a childhood accusation.

In **79 rides**, an innocent passenger smelled it first.

[**Try the simulator**](https://mrmps.github.io/he-who-smelt-it/) · [Watch the 32-second video](https://github.com/mrmps/he-who-smelt-it/releases/download/v1.0.0/He-Who-Smelt-It-wide.mp4) · [Download the lab](https://github.com/mrmps/he-who-smelt-it/releases/download/v1.0.0/Elevator-models.zip)

[![An elevator opens. A tracer plume rises between six passengers as their virtual nose probes light up.](media/ride.gif)](https://mrmps.github.io/he-who-smelt-it/)

## The case against passenger B

Six people get in. Someone farts. B smells it, then A, then C. The other three never smell a thing.

Who did it?

[**Run the two cases side by side**](https://mrmps.github.io/he-who-smelt-it/#six) or [ask the model](https://mrmps.github.io/he-who-smelt-it/#compare) before looking at the answer.

<details>
<summary><b>Reveal the culprit</b></summary>

Either A or B could have done it. Here are two separate OpenFOAM runs with the same people, same fan and same 100 mL release. Only the source changed.

| Actual source | B detected | A detected | C detected | D, E, F |
|---|---:|---:|---:|---|
| A | 18.2 s | 18.4 s | 27.0 s | No hits |
| B | 14.2 s | 20.0 s | 20.6 s | No hits |

The order was identical. The gap between the first two reports was **0.2 seconds** in one ride and **5.8 seconds** in the other. Throw away the timestamps and even a perfect detective has to give the same answer twice.

[Inspect the measurements and model scores](output/independent.csv)

</details>

## Where you stand matters

In this particular two-row layout, the back corners were a terrible place to fart discreetly. The person responsible was the sole first detector in **61 of 64** corner releases.

Move one spot over, to the back center, and that dropped to **9 of 32**. In 22 of those 32 rides, one of the neighbors smelled it first.

![First detector by source position. Rows show who released the gas and columns show who detected it first.](output/first-detector.png)

The 192 rides used a custom flow solver. Each of 32 randomized cabin setups got six runs, one per passenger. Every nose was a virtual probe. “Smelled it” means the tracer reached **1 ppm within 30 seconds**. That's an experimental cutoff, not a human odor threshold. Nobody had to get in an elevator.

[All 192 rides](output/rides.csv) · [Position and threshold analysis](output/secondary.json) · [How the count was made](conclusions.py)

## Can we predict who did it?

The estimator sees who reported, the order of reports, and ties. It never sees release time, concentrations or the answer. We held out all six rides from one cabin setup at a time.

| Rule | 192 simulated rides | 6 separate OpenFOAM cases |
|---|---:|---:|
| Guess randomly | 16.7% expected | 16.7% expected |
| Blame the first detector | 57.8% | 5/6 |
| Compare the report order with simulated rides | 84.9% | 3/6 |

That last column is the catch. The model learned patterns in one simulator that didn't reliably carry over to the other. Changing the turbulence model even switched who detected E's release first. Six cases are a small check, and no physical elevator has been used for validation.

The first-detector score splits credit on ties. In the 192 rides the source was alone in first place 109 times, tied for first four times, and beaten to it 79 times.

[Scoring code](inverse.py) · [Held-out predictions](output/order-1.csv) · [Solver checks](output/checks.json) · [Equations, assumptions and references](MODEL.txt)

## Run your own experiment

The [browser lab](https://mrmps.github.io/he-who-smelt-it/) replays 43 precomputed 3D cases. Drag to orbit, switch to **Section** to see airflow, or turn off the fan and watch what happens to passenger E.

To **solve a new case**, use Python 3.12, Node 22+, npm, Bash and a C++17 compiler.

```sh
git clone https://github.com/mrmps/he-who-smelt-it.git
cd he-who-smelt-it
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
bash run_custom.sh cabin.json
```

Open `output/Custom.html` in a WebGL 2 browser. Edit [cabin.json](cabin.json) and run the last command again. Try changing `source` from `"E"` to `"B"`, then set `ach` from `24` to `0` to cut the fan. Change one thing at a time.

| If you want to… | Start here |
|---|---|
| Read the flow solver | [solver.cpp](solver.cpp) · [simulation driver](simulate.py) |
| Regenerate the 192 rides | [inverse.py](inverse.py) · [scoring and analysis](conclusions.py) |
| Change the mesh or boundary conditions | [OpenFOAM case generator](foam.py) · [run instructions](MODEL.txt) |
| Study the effect of lying | [Reporting model](sensitivity.py) · [results](output/noise.json) |
| Inspect the 3D renderer | [WebGL viewer](lab/app.js) |
| Recut the launch video | [Film](launch/film.js) · [original score](launch/score.py) |

The [release kit](https://github.com/mrmps/he-who-smelt-it/releases/tag/v1.0.0) includes the offline viewer, seven OpenFOAM input cases, and raw sensor histories. The [model guide](MODEL.txt) covers the full rebuild.

Inspired by [Poseidon's Kiss](https://github.com/noclipepe/poseidons-kiss). Cabin dimensions and the high-flow comparison come from [Evaluation of airborne particle exposure for riding elevators](https://pmc.ncbi.nlm.nih.gov/articles/PMC8574099).
