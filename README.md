<a name="lobby"></a>

# [![He Who Smelt It?](media/he-who-smelt-it.png)](https://mrmps.github.io/he-who-smelt-it/)

<p align="center">
  Six passengers. <strong>192 simulated elevator farts.</strong><br>
  An innocent rider smelled it first <strong>79 times.</strong>
</p>

<p align="center">
  <a href="https://mrmps.github.io/he-who-smelt-it/"><img src="media/play.png" width="100" alt="Open the simulator"></a>
  <a href="https://github.com/mrmps/he-who-smelt-it/releases/download/v1.0.0/He-Who-Smelt-It-wide.mp4"><img src="media/film.png" width="107" alt="Watch the 32-second film"></a>
  <a href="https://github.com/mrmps/he-who-smelt-it/releases/download/v1.0.0/Elevator-models.zip"><img src="media/lab.png" width="87" alt="Download the lab kit"></a>
</p>

<p align="center">
  <a href="#where-should-you-stand">Results</a> ·
  <a href="#would-you-blame-b">Case B</a> ·
  <a href="#what-does-a-fart-look-like">Physics</a> ·
  <a href="#run-it-locally">Quickstart</a>
</p>

## Where should you stand?

If you want plausible deniability, **avoid the back corners**. In 61 of 64 releases from A or C, the culprit was the first to smell it. One step over at B, that happened just 9 times in 32 rides.

<a href="output/rides.csv">
  <picture>
    <source media="(max-width: 650px)" srcset="media/positions-small.png">
    <img src="media/positions.png" alt="Elevator floor plan. Sole first detections by the culprit out of 32 rides per position. Back row A 30, B 9, C 31. Front row D 11, E 14, F 14.">
  </picture>
</a>

<sub>One dot per ride. Each position shows the same 32 cabin setups in the same order. The blue count is how often that passenger alone smelled their own fart first.</sub>

Across all 192 rides, the culprit was first **109 times**, someone else got there first **79 times**, and **4** were ties involving the culprit.

Every nose was a virtual sensor. “Smelled it” means the tracer reached 1 part per million (ppm) within 30 seconds. We chose that cutoff for the experiment. Human noses may disagree.

[All 192 rides](output/rides.csv) · [Who smelled whose fart](output/first-detector.png) · [Other thresholds](output/secondary.json) · [Counting code](conclusions.py)

## Would you blame B?

B smells it first, then A, then C. The other three smell nothing. Two separate OpenFOAM rides produced that exact story. We kept the same fan, passengers and 100 mL release. Only the culprit changed.

<a href="https://mrmps.github.io/he-who-smelt-it/#compare">
  <picture>
    <source media="(max-width: 650px)" srcset="media/timeline-small.png">
    <img src="media/timeline.png" alt="Two timelines. When A released the tracer, B detected it at 18.2 seconds, A at 18.4 and C at 27.0. When B released it, B detected it at 14.2, A at 20.0 and C at 20.6.">
  </picture>
</a>

The clue was the pause. When A did it, A’s sensor tripped **0.2 seconds** after B’s. When B did it, the gap was **5.8 seconds**. Ask only who smelled it in what order and you lose that clue.

[Replay both rides](https://mrmps.github.io/he-who-smelt-it/#compare) · [Try all six suspects](https://mrmps.github.io/he-who-smelt-it/#six) · [Raw detection times](output/independent.csv)

## What does a fart look like?

Here’s a side view through the middle of the elevator. **E** is facing the doors on the left. **B** is standing directly behind E. At zero seconds, E lets one go.

<a href="https://mrmps.github.io/he-who-smelt-it/">
  <picture>
    <source media="(max-width: 650px)" srcset="media/plume-small.png">
    <img src="media/plume.png" alt="OpenFOAM vertical slices 2, 10 and 26 seconds after E releases the tracer. It starts between E and B, curls around E, then spreads through the cabin. Black dots mark the two nose probes.">
  </picture>
</a>

<sub>Each square is a 5 cm cell in a vertical slice through the cabin. Black dots mark nose probes. Darker blue means more tracer on a logarithmic scale. The ceiling vent supplies 24 air changes per hour.</sub>

E’s sensor crossed the threshold at **8.8 seconds**. B’s took **24.4 seconds**, despite standing right behind the source. Change how the simulation handles turbulence and B wins the race in **2.2 seconds**.

<details>
<summary><b>How do you model a fart?</b></summary>

We solve the incompressible Navier–Stokes equations with buoyancy from temperature differences. In the reference cabin, each passenger gives off 45 W of heat. A ceiling vent blows air down and two low side grilles draw it out. The air carries a tracer with concentration $c$.

$\displaystyle \frac{\partial c}{\partial t} + \mathbf{u}\cdot\nabla c = \nabla\cdot(D_{\mathrm{eff}}\nabla c) + S_c$

The velocity $\mathbf{u}$ moves the tracer, $D_{\mathrm{eff}}$ controls how it spreads and $S_c$ adds 100 mL over the first second. The reference run starts the release 19.6 cm behind the center of the passenger, at 49% of their height.

The [C++ solver](solver.cpp) ran 32 randomized cabin setups with six possible sources each. We used [OpenFOAM](foam.py) for six separate reference runs and repeated E with a different turbulence model. The [model guide](MODEL.txt) documents the mesh, boundary conditions and limits. You can also inspect the [numerical checks](output/checks.json).

</details>

## Can you identify the culprit?

We gave a model just the order of reports, including ties. For each cabin setup, we hid all six answers and let it learn from the other 31 setups. Then we tried the same approach on six separate OpenFOAM rides.

| Guessing rule | 192 simulated rides | 6 OpenFOAM rides |
|---|---:|---:|
| Pick a passenger at random | 16.7% expected | 16.7% expected |
| Blame the first to smell it | 57.8% | 5/6 |
| Match the order against past rides | **84.9%** | 3/6 |

The model beat the playground rule in the simulator it learned from. In OpenFOAM it got only half right. Six rides are a small check, and we haven’t tested either rule in a real elevator.

<sub>The first-detector rule splits credit on ties. See the [held-out predictions](output/order-1.csv), [scoring code](inverse.py) and [OpenFOAM results](output/independent.csv).</sub>

## Run it locally

[![A tracer plume rises between six passengers as their virtual nose probes light up.](media/ride.gif)](https://mrmps.github.io/he-who-smelt-it/)

The [browser simulator](https://mrmps.github.io/he-who-smelt-it/) replays 43 precomputed 3D cases. Drag to orbit, open **Section** to see the airflow, or turn off the fan and watch passenger E.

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

<p align="center">
  <a href="#lobby"><img src="media/lobby.png" width="128" alt="Back to lobby"></a>
</p>
