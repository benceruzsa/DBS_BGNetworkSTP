# DBS_BGNetworkSTP – Current-based deep brain stimulation in a spiking basal ganglia model

Code and thesis of the BSc thesis **"Neuromodulation approaches and closed-loop system design in motor neurological disorders"**
(*Neuromodulációs eljárások vizsgálata és tervezése motoros neurológiai kórképekben*).

- **Author:** Bence Ruzsa – Biomechatronics Engineering BSc, Budapest University of Technology and Economics (BME GPK, MOGI)
- **Supervisor:** Alberto Antonietti (Politecnico di Milano)
- **Thesis supervisor:** Annamária Décsei-Paróczi (BME MOGI)
- **Year:** 2026
- **Thesis PDF:** [`thesis/Ruzsa_Bence_BSc_thesis_2026.pdf`](thesis/Ruzsa_Bence_BSc_thesis_2026.pdf)

---

## Quick start

On a Linux machine (or WSL2 on Windows) with `git`, `curl` and a C++ compiler:

```bash
git clone https://github.com/benceruzsa/DBS_BGNetworkSTP.git
cd DBS_BGNetworkSTP

bash steps/0_setup.sh            # Python 3.9 environment and packages        (~5 min, once)
bash steps/1_reference_runs.sh   # original model: networks, healthy, PD, axonal DBS
bash steps/2_current_dbs.sh      # current-based DBS, equal-power sweep
bash steps/3_analysis.sh         # beta power, firing rates, PSD, thresholds, figures
```

or everything at once: `bash run_all.sh`.

**No folder names have to be set.** All outputs go to `runs/` inside the repository. Every step checks that the previous one has finished, and every step can be restarted: finished simulations are skipped.

---

## Overview

Parkinson's disease (PD) is characterised by exaggerated beta (12–30 Hz) oscillations in the basal ganglia (BG), which are suppressed by deep brain stimulation (DBS) of the subthalamic nucleus (STN).

This repository builds on the spiking BG network model with short-term synaptic plasticity of
[Ahmadipour et al. (2026), *PLOS Computational Biology* 22(2): e1013280](https://doi.org/10.1371/journal.pcbi.1013280)
([original code](https://github.com/MahboubehAhmadipour/BGNetwork_STP_DBS)).

In the original model, DBS acts on the STN axons: a pulse source replaces the output of the stimulated STN cells. This thesis replaces that with a **current injected into the soma** of the same 40 % of STN cells (163 of 408), so that the **stimulus waveform** can be studied:

| Waveform | Current | Parameters |
|---|---|---|
| Continuous sinusoid (reference) | $I_\mathrm{DBS} = A\sin(2\pi f t)$ | 60 and 130 Hz |
| Symmetric biphasic pulse | $+A$ for $t_\mathrm{pw}$, then $-A$ for $t_\mathrm{pw}$, then 0 | $t_\mathrm{pw}$ = 0.2, 0.5, 2 ms; 60 and 130 Hz |

The amplitudes are scaled to **equal mean power** $P = A^2\langle s^2\rangle$: the sinusoid runs at 13 amplitudes (0.1–100 nA), and at every level the biphasic amplitude is $A_\mathrm{bi} = A_\mathrm{sin} / (2\sqrt{t_\mathrm{pw} f})$. Every condition is simulated on the same 4 network instances as the original model.

**Main findings** (details in Chapter 5 of the thesis):
- both waveforms can suppress the parkinsonian STN beta power;
- the sinusoid reached the therapeutic threshold with less power than the short biphasic pulse;
- stimulation at 60 Hz was more robust than at 130 Hz.

The model uses point neurons without an electrode, so the results describe how the waveforms act on the network dynamics, not which waveform would be optimal in patients.

---

## The steps in detail

### 0. Setup – `steps/0_setup.sh`
Installs [uv](https://docs.astral.sh/uv/) if needed, Python 3.9 and the pinned package versions into `.venv/`. The original code needs older versions:

| Component | Version | Reason |
|---|---|---|
| Python | 3.9 | version of the original notebook |
| ANNarchy | 4.7.3 | code written for ANNarchy 4.x |
| pandas | 1.5.3 | `DataFrame.append` removed in 2.0 |
| SciPy | 1.10.1 | `integrate.simps` removed in 1.14 |
| NumPy / Matplotlib | 1.24.4 / 3.7.5 | compatible with the above |

ANNarchy translates the network into C++ and compiles it, so a C++ compiler is needed (Ubuntu: `sudo apt install build-essential`). ANNarchy does not run natively on Windows; use WSL2 there.

### 1. Reference runs – `steps/1_reference_runs.sh`
Runs the original model (`simulation/original_model/`, minimally modified copies of the published scripts, every change marked with `MÓDOSÍTVA`):

1. axonal DBS with stimulated fraction 0.02 – builds the 4 networks and saves them;
2. healthy ($D_d = 0.166$) and PD ($D_d = 0.5$) states without DBS, on the same networks;
3. axonal DBS from 0.04 to 0.40 – each fraction adds new cells to the previous one, as in the original study; the list at 0.40 (163 STN cells) is the stimulated set of the current-based DBS as well.

Output: `runs/reference/` (`0.166/`, `0.500/`, `130.00/<fraction>/<network>/`). 88 simulations; the 4 networks run in parallel.

Note: the "130 Hz" axonal DBS of the original code uses a period of `int(1000/130)` = 7 ms, i.e. 142.9 Hz.

### 2. Current-based DBS – `steps/2_current_dbs.sh`
Runs `simulation/current_dbs/run_iso_energy.sh`: 4 waveforms (sinusoid, biphasic 0.2 / 0.5 / 2 ms) × 2 frequencies × 13 power levels × 4 networks = 416 simulations, as many in parallel as there are CPU cores. The table of equal-power amplitudes is written to `runs/final_results/analysis/nov25_iso/iso_energy_table.csv`.

Output: `runs/final_results/<sinusoidal|biphasic>/nov25_iso/<f>Hz/<run>/0.40/<network>/` with `data_<population>.pickle` (spike times and cell indices), `ne_dbs.csv` (stimulated cells) and `stim_config.csv` (all settings of the run).

### 3. Analysis – `steps/3_analysis.sh`
Runs `analysis/Analysis.ipynb` from top to bottom without a user interface:

- **Part A** computes the firing rates, the surrogate-corrected beta power (Welch PSD, 12–30 Hz) and the therapeutic threshold for every run;
- **Part B** draws the figures of the thesis;
- **Part C** selects the best stimulation mode.

Results: `runs/final_results/analysis/nov25_iso/` – the executed notebook (`Analysis_executed.ipynb`), the tables (`*.csv`) and the figures (`figures_ALL/`, PDF and PNG). As in the thesis, all STN measures use only the 245 non-stimulated STN cells.

The notebook can also be opened interactively:
```bash
source .venv/bin/activate
jupyter lab analysis/Analysis.ipynb      # pip install jupyterlab, if not installed
```

---

## Run time

One simulation (6.5 s of network activity, 13 818 neurons, RK4 with 0.04 ms step) takes about 2–3 minutes on one CPU core; the first run of each script also compiles the C++ code (~2.5 min).

| Step | Simulations | 4 cores | 16 cores |
|---|---|---|---|
| 1. Reference runs | 88 | ~1.5 h | ~1.5 h (4 networks in parallel) |
| 2. Current-based DBS | 416 | ~5 h | ~1.5 h |
| 3. Analysis | – | ~40 min | ~15 min |

The thesis used a 16-core Ubuntu 22.04 virtual machine. The output takes roughly 5 GB (each axonal DBS run also saves its network connectivity, ~20 MB).

---

## Options

All settings are in `config.sh` and can be overridden with environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `BGNET_RUNS` | `runs/` in the repository | where all outputs go |
| `TRIALS` | `0 1 2 3` | network instances (fewer, e.g. `TRIALS="0"`, for a faster test; must start at 0) |
| `N_LANES` | number of CPU cores | simulations in parallel |

Example – all outputs on another disk, 8 simulations in parallel:
```bash
BGNET_RUNS=/data/bgnet N_LANES=8 bash run_all.sh
```

A run with fewer networks gives the same figures, but the standard errors and the 3-of-4-networks rule of Part C need all 4 networks.

The random connectivity and the stimulated cells of the original scripts are not seeded, so a new run creates new network instances: the results agree with the thesis statistically, not to the last digit.

---

## Repository structure

```
DBS_BGNetworkSTP/
├── run_all.sh                     # all steps
├── config.sh                      # paths and settings shared by the steps
├── steps/
│   ├── 0_setup.sh
│   ├── 1_reference_runs.sh
│   ├── 2_current_dbs.sh
│   └── 3_analysis.sh
├── simulation/
│   ├── original_model/            # Ahmadipour et al. (2026), minimally modified
│   │   ├── BGnetwork_STP_withDBS_step1.py
│   │   └── BGnetwork_STP_withoutDBS.py
│   └── current_dbs/               # this thesis
│       ├── BGnetwork_STP_currentDBS_sin.py
│       ├── BGnetwork_STP_currentDBS_biph.py
│       ├── run_sweep.sh
│       └── run_iso_energy.sh
├── analysis/
│   └── Analysis.ipynb
├── thesis/
│   └── Ruzsa_Bence_BSc_thesis_2026.pdf
├── requirements.txt
└── LICENSE
```

The code comments are in Hungarian; the figures and this README are in English.

---

## Notes on the code

- Only the STN receives current. The DBS current term is also present in the GPe neuron models so that the target is selectable (`--target`), but in all thesis runs it is zero there (`stim = 0`).
- In the current-based scripts, the code of the original axonal DBS (pulse source, synapse rewiring, saving the connectivity) is kept as commented-out lines, so that the changes against the original script can be followed.
- The biphasic pulse phase is computed in microseconds (`ph_dbs`), because the `modulo` of ANNarchy rounds to integers.
- A single simulation can also be started by hand from `runs/reference/` (the folder that holds `130.00/`), e.g.
  `python ../../simulation/current_dbs/BGnetwork_STP_currentDBS_biph.py --amp 5883 --freq 130 --pw 0.5 --frac 0.40 --trial 0` (`--amp` in pA).

---

## Citation

If you use this code, please cite the thesis and the original model:

```
Ruzsa, B. (2026). Neuromodulation approaches and closed-loop system design in motor neurological
disorders. BSc thesis, Budapest University of Technology and Economics.

Ahmadipour, M., Fattorini, F., Meneghetti, N., & Mazzoni, A. (2026). In silico model of basal ganglia
deep brain stimulation in Parkinson's disease captures range of effective parameters for pathological
beta power suppression. PLOS Computational Biology, 22(2), e1013280.
https://doi.org/10.1371/journal.pcbi.1013280
```

## License

- The code is released under the [MIT License](LICENSE). The scripts in `simulation/original_model/` and the parts of the model taken from the original repository remain subject to the terms of the [original repository](https://github.com/MahboubehAhmadipour/BGNetwork_STP_DBS).
- The thesis PDF in `thesis/` is © 2026 Bence Ruzsa, BME GPK, all rights reserved (the author and the supervisors exercise copyright independently); it is shared here for reading only.
