# DBS_BGNetworkSTP – Current-based deep brain stimulation in a spiking basal ganglia model

Code and thesis of the BSc thesis **"Neuromodulation approaches and closed-loop system design in motor neurological disorders"**
(*Neuromodulációs eljárások vizsgálata és tervezése motoros neurológiai kórképekben*).

- **Author:** Bence Ruzsa – Biomechatronics Engineering BSc, Budapest University of Technology and Economics (BME GPK, MOGI)
- **Supervisors:** Alberto Antonietti (Politecnico di Milano), Annamária Décsei-Paróczi (BME MOGI)
- **Year:** 2026
- **Thesis PDF:** [`thesis/Ruzsa_Bence_BSc_thesis_2026.pdf`](thesis/Ruzsa_Bence_BSc_thesis_2026.pdf)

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

## Repository structure

```
DBS_BGNetworkSTP/
├── simulation/
│   ├── BGnetwork_STP_currentDBS_sin.py    # simulation with the continuous sinusoidal current
│   ├── BGnetwork_STP_currentDBS_biph.py   # simulation with the symmetric biphasic pulse
│   ├── run_sweep.sh                       # runs a sweep of amplitudes × frequencies × networks in parallel
│   └── run_iso_energy.sh                  # the equal-power sweep used in the thesis (calls run_sweep.sh)
├── analysis/
│   └── Analysis.ipynb                     # beta power, firing rates, PSD, therapeutic threshold, figures
├── thesis/
│   └── Ruzsa_Bence_BSc_thesis_2026.pdf
├── requirements.txt
└── LICENSE
```

The code comments are in Hungarian; the figures and this README are in English.

---

## Requirements

ANNarchy runs only on **Linux or macOS** (the thesis used Ubuntu 22.04 on a 16-core virtual machine).
The original code needs older package versions:

| Component | Version | Reason |
|---|---|---|
| Python | 3.9 | version of the original notebook |
| ANNarchy | 4.7.3 | code written for ANNarchy 4.x |
| pandas | 1.5.3 | `DataFrame.append` removed in 2.0 |
| SciPy | 1.10.1 | `integrate.simps` removed in 1.14 |
| NumPy / Matplotlib | 1.24.4 / 3.7.5 | compatible with the above |

```bash
python3.9 -m venv ~/venv_bgnet
source ~/venv_bgnet/bin/activate
pip install -r requirements.txt
export PYTHONHASHSEED=0     # otherwise ANNarchy recompiles the C++ code in every run
```

`run_sweep.sh` activates `~/venv_bgnet` itself.

---

## Reproducing the results

### 1. Reference runs with the original model
Clone the [original repository](https://github.com/MahboubehAhmadipour/BGNetwork_STP_DBS) and run its scripts in one run folder (here `~/bgnet_runs/STP_uj`):

- **without DBS** – healthy ($D_d = 0.166$) and PD ($D_d = 0.5$), 4 networks → `0.166/<network>/`, `0.500/<network>/`
- **axonal DBS** (`BGnetwork_STP_withDBS_step1.py`) with stimulated fractions 0.02 → 0.40 → `130.00/<fraction>/<network>/`

The first run (fraction 0.02) builds the 4 networks and saves them to `130.00/0.02/<network>/Connectivity/`. Every later run, including the current-based DBS of this repository, loads the same 4 networks from there. The list of stimulated STN cells is taken from `130.00/0.40/<network>/ne_dbs.csv`, so the current-based and the axonal DBS stimulate exactly the same cells.

Note: the "130 Hz" axonal DBS of the original code uses a period of `int(1000/130)` = 7 ms, i.e. 142.9 Hz.

### 2. Current-based DBS sweep
```bash
bash simulation/run_iso_energy.sh ~/bgnet_runs/STP_uj
```
This writes the table of equal-power amplitudes and runs 2 waveforms × 3 pulse widths × 2 frequencies × 13 levels × 4 networks (416 simulations, ~2–3 min each on one core, 12 in parallel). The results go to

```
~/bgnet_runs/final_results/<sinusoidal|biphasic>/nov25_iso/<f>Hz/<run name>/0.40/<network>/
    data_<population>.pickle   # spike times [ms] and cell indices
    ne_dbs.csv                 # stimulated STN cells
    stim_config.csv            # all settings of the run
```

The sweep can be restarted: finished runs are skipped. A single run can also be started by hand from the run folder:

```bash
cd ~/bgnet_runs/STP_uj
python /path/to/simulation/BGnetwork_STP_currentDBS_biph.py --amp 5883 --freq 130 --pw 0.5 --frac 0.40 --trial 0
```
(`--amp` in pA.)

### 3. Analysis
Open `analysis/Analysis.ipynb` with the same environment and run all cells. The paths are set in the first code cell (`RUN_DIR`, `RES_DIR`, `TAG`).

- **Part A** computes the firing rates, the surrogate-corrected beta power (Welch PSD, 12–30 Hz) and the therapeutic threshold for every run. The results are cached in `results_ALL.csv`; with `RECOMPUTE = False` the notebook only loads them.
- **Part B** draws the figures of the thesis.
- **Part C** selects the best stimulation mode.

As in the thesis, all STN measures use only the 245 non-stimulated STN cells (`STN_CELLS = 'non'`).

---

## Notes on the code

- Only the STN receives current. The DBS current term is also present in the GPe neuron models so that the target is selectable (`--target`), but in all thesis runs it is zero there (`stim = 0`).
- The code of the original axonal DBS (pulse source, synapse rewiring, saving the connectivity) is kept as commented-out lines, so that the changes against the original script can be followed.
- The biphasic pulse phase is computed in microseconds (`ph_dbs`), because the `modulo` of ANNarchy rounds to integers.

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

- The code in `simulation/` and `analysis/` is released under the [MIT License](LICENSE). The parts taken from the original model remain subject to the terms of the [original repository](https://github.com/MahboubehAhmadipour/BGNetwork_STP_DBS).
- The thesis PDF in `thesis/` is © 2026 Bence Ruzsa, BME GPK, all rights reserved; it is shared here for reading only.
