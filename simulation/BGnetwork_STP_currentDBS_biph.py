# =====================================================================
# BGnetwork_STP_currentDBS_biph.py
# Az eredeti BGnetwork_STP_withDBS_step1.py módosítása: az axonális DBS (impulzusforrás + szinapszis-átkötés)
# helyett szimmetrikus bifázisos négyszög-áramimpulzus a kiválasztott STN-sejtek szómájába.
#
# Futtatás a futási mappából (ahol a 130.00/ van); normál esetben a run_sweep.sh indítja:
#   python BGnetwork_STP_currentDBS_biph.py --amp 3000 --freq 130 --pw 0.5 --frac 0.40 --trial 0
#   (--amp pA-ben; a hálózatok a 130.00/0.02/<hálózat>/ mappából töltődnek be)
#
# Kimenet: current/STN/<futásnév>/<alfa>/<hálózat>/
#   data_<pop>.pickle (tüskék), ne_dbs.csv (stimulált sejtek), config.csv, stim_config.csv (beállítások)
#
# Mértékegységek: mV, ms, nF, µS, nA  ("* 1e-3": pF, nS, pA)
# =====================================================================

import ANNarchy as ann
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# ábrabeállítások (a szimulációra nincs hatásuk)
plt.rcParams.update({'font.size': 40})
plt.rc('axes', labelsize=30)
plt.rc('xtick', labelsize=20)
plt.rc('ytick', labelsize=20)
plt.rcParams["font.family"] = "serif"
plt.rcParams["mathtext.fontset"] = "dejavuserif"

t_d1 = 500  # DBS előtti szakasz [ms]
t_d2 = 6000  # a stimulus alatti szakasz [ms] (a --t_d2 felülírja)
Dd = 0.5  # dopaminhiány: 0.166 egészséges, 0.5 PD
dt_value = 0.04  # integrálási lépés [ms]

freq_dbs = 130.00  # az axonális DBS frekvenciája (itt nem használt)
T_dbs =int(1000/freq_dbs)

#Change dbs_frac from 0.02 to 0.60 in 0.02 steps
############
# kikapcsolva: helyette a --frac argumentum
# dbs_frac = 0.02


# parancssori argumentumok
import sys
import argparse
_p = argparse.ArgumentParser(description='Somatic current DBS (symmetric biphasic rectangular pulses) in the BG network')
_p.add_argument('--target', choices=['STN', 'GPe_TI', 'GPe_TA'], default='STN')
_p.add_argument('--amp', type=float, default=0.0, help='amplitude [pA]')
_p.add_argument('--freq', type=float, default=130.0, help='stimulation frequency [Hz]')
_p.add_argument('--pw', type=float, default=0.5, help='width of the depolarizing phase [ms]')
_p.add_argument('--frac', type=float, default=0.40, help='fraction of stimulated neurons')
_p.add_argument('--trial', type=int, default=0, help='network instance (0-3)')
_p.add_argument('--t_set', type=float, default=0.0, help='ms ON per cycle (0 = continuous)')
_p.add_argument('--t_unset', type=float, default=0.0, help='ms OFF per cycle')
_p.add_argument('--t_d2', type=float, default=6000.0, help='ms simulated after stimulation onset')
_p.add_argument('--build_dir', default='annarchy_current', help='ANNarchy build folder; use a different one for each parallel lane')
_args = _p.parse_args()


if 2 * _args.pw >= 1000.0 / _args.freq:  # mindkét fázisnak bele kell férnie egy periódusba
    sys.exit('the pulse must be shorter than the period 1000/freq')
dbs_frac = _args.frac  # stimulált hányad (alfa)
t_d2 = _args.t_d2

# a futás mappaneve, pl. biph_A3000pA_f130Hz_cont_pw0.5
run_name = 'biph_A%gpA_f%gHz_%s_pw%g' % (_args.amp, _args.freq, ('set%g_unset%g' % (_args.t_set, _args.t_unset)) if _args.t_set > 0 else 'cont', _args.pw) 


# kikapcsolva: a hálózat mindig a mentett 130.00/0.02/<hálózat>/-ból töltődik be
# dbs_frac_th = 0.03
dbs_frac_th = -1.0  # így a 'dbs_frac < dbs_frac_th' (építő ág) soha nem igaz

# kikapcsolva: új kimeneti mappa
# main_directory_base = "%0.2f"%freq_dbs
main_directory_base = 'current/' + _args.target + '/' + run_name

if dbs_frac < dbs_frac_th:
    # os.mkdir(main_directory_base)
    os.makedirs(main_directory_base, exist_ok=True)

main_directory = main_directory_base + "/%0.2f"%dbs_frac
# os.mkdir(main_directory)
os.makedirs(main_directory, exist_ok=True)

# kikapcsolva: helykitöltő útvonal
# connectivity_directory = 'PATH TO CURRENT DIRECTORY/130.00/0.02/'
connectivity_directory = os.getcwd() + '/130.00/0.02/'


# kikapcsolva: egy folyamat egy hálózatot futtat
# for it in range(4):

trials_to_run = [_args.trial]  # csak a --trial hálózat (az ANNarchy 4.7 egy folyamatban több hálózatnál összeomlik)
for it in trials_to_run:
    print('it: %.2f ' % it)
    if dbs_frac < dbs_frac_th:  # építő ág: itt soha nem fut
        keep_vars = ['main_directory', 't_d1', 't_d2', 'Dd', 'dt_value', 'T_dbs', 'freq_dbs', 'dbs_frac', 'dbs_frac_th', 'it', 'ann', 'np', 'pd', 'plt' ]
    else:
        dbs_frac_previous = dbs_frac - 0.02
        # previous_directory = 'PATH TO CURRENT DIRECTORY/130.00/' + "%0.2f/"%dbs_frac_previous
        previous_directory = os.getcwd() + '/130.00/' + "%0.2f/"%dbs_frac_previous

        keep_vars = ['connectivity_directory', 'previous_directory', 'main_directory', 't_d1', 't_d2', 'Dd', 'dt_value', 'T_dbs', 'freq_dbs', 'dbs_frac', 'dbs_frac_th', 'it', 'ann', 'np', 'pd', 'plt' ]
        keep_vars += ['_args', 'run_name']

    # a globális változók törlése, a keep_vars kivételével
    for var in list(globals().keys()):
        if var not in keep_vars and not var.startswith('__'):
            del globals()[var]


    # az eredeti importok (a scipy, fooof, neurodsp itt nincs használva, de telepítve kell legyen)
    from ANNarchy import *
    import os
    import json
    import math
    from scipy import signal
    from scipy.integrate import simps
    from scipy.signal import hilbert
    from fooof.bands import Bands
    from neurodsp.filt import filter_signal
    from neurodsp.utils import create_times
    import random
    import warnings
    warnings.filterwarnings("ignore")

    ann.clear()

    ann.setup(dt=dt_value, structural_plasticity= True, method='rk4')  # dt = 0.04 ms, RK4

    it_directory = main_directory + '/' + str(it)
    os.mkdir(it_directory)

    config = pd.DataFrame(columns = ['t_d1', 't_d2', 'Dd', 'dbs_frac', 'freq_dbs'])
    row = {'t_d1': t_d1, 't_d2': t_d2, 'Dd': Dd, 'dbs_frac':dbs_frac, 'freq_dbs': freq_dbs}
    config = config.append(row, ignore_index=True)  # pandas < 2.0 kell hozzá
    config.to_csv(it_directory +'/config.csv', index = False)

    # AdEx. DBS-áram: I_dbs = stim * A_dbs * gate * shape_dbs (shape_dbs: +1 a pw ms-ig, -1 a következő pw ms-ig, utána 0; ph_dbs µs-ban számolva, mert a modulo egészre kerekít)
    STN = Neuron(  
        parameters="""
            C_m = 60 * 1e-3         : population 
            G_l = 10.0 * 1e-3       : population        
            E_l = -80.2             : population
            delta_T = 16.2          : population
            V_th = -64.0            : population
            E_ex = 0.0              : population
            E_in = -84.0            : population
            I_e = 5.0 * 1e-3        : population
            stim = 0.0
            A_dbs = 0.0             : population
            f_dbs = 130.0           : population
            pw = 0.5                : population
            t_on = 500.0            : population
            T_set = 0.0             : population
            T_unset = 0.0           : population
            tau_ex = 4.0            : population
            tau_in = 8.0            : population
            tau_w = 333.0           : population
            a = 0.0 * 1e-3          : population
            b = 0.05 * 1e-3         : population
            V_peak = 15.0           : population
            V_reset = -70.0         : population
        """,
           equations="""
            prev_v = v
            prev_w = w
            gate = ite(t >= t_on, ite(T_set > 0.0, ite(modulo(t - t_on, T_set + T_unset) < T_set, 1.0, 0.0), 1.0), 0.0)
            ph_dbs = modulo(1000.0 * (t - t_on), 1000000.0 / f_dbs) / 1000.0
            shape_dbs = ite(ph_dbs < pw, 1.0, ite(ph_dbs < 2.0 * pw, -1.0, 0.0))
            I_dbs = stim * A_dbs * gate * shape_dbs
            C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e + I_dbs
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in
            tau_w * dw/dt = - w + a * (v - E_l)
        """,
        spike = "(v>V_peak) or (abs(v-prev_v)>150)",
        reset = """               
                   w = temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) + b
                   v = V_reset
        """,
        functions = """
            func_aux(v, V_th, delta_T, V_peak) = if v>1100: exp((1100 - V_th)/delta_T) else: exp((v - V_th)/delta_T)
            temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) = if (abs(v-prev_v)>150) : prev_w + (0.02/tau_w) * (a * (V_peak- E_l) - prev_w) else: w
        """,
        refractory = 0.0
    )


    # AdEx, ugyanazzal a DBS-áramtaggal (itt stim = 0)
    GPe_TA = Neuron(
           parameters="""
            C_m = 60 * 1e-3         : population 
            G_l = 1.0 * 1e-3        : population        
            E_l = -55.1             : population
            delta_T = 2.55          : population
            V_th = -54.7            : population
            E_ex = 0.0              : population
            E_in = -65.0            : population
            I_e = 1.0 * 1e-3        : population
            stim = 0.0
            A_dbs = 0.0             : population
            f_dbs = 130.0           : population
            pw = 0.5                : population
            t_on = 500.0            : population
            T_set = 0.0             : population
            T_unset = 0.0           : population
            tau_ex = 10.0           : population
            tau_in = 5.5            : population
            tau_w = 20.0            : population
            a = 2.5 * 1e-3          : population
            b = 105.0 * 1e-3        : population
            V_peak = 15.0           : population
            V_reset = -60.0         : population
        """,
           equations="""
            prev_v = v
            prev_w = w
            gate = ite(t >= t_on, ite(T_set > 0.0, ite(modulo(t - t_on, T_set + T_unset) < T_set, 1.0, 0.0), 1.0), 0.0)
            ph_dbs = modulo(1000.0 * (t - t_on), 1000000.0 / f_dbs) / 1000.0
            shape_dbs = ite(ph_dbs < pw, 1.0, ite(ph_dbs < 2.0 * pw, -1.0, 0.0))
            I_dbs = stim * A_dbs * gate * shape_dbs
            C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e + I_dbs
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in
            tau_w * dw/dt = - w + a * (v - E_l)
        """,
        spike = "(v>V_peak) or (abs(v-prev_v)>150)",
        reset = """               
                   w = temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) + b
                   v = V_reset
        """,
        functions = """
            func_aux(v, V_th, delta_T, V_peak) = if v>1100: exp((1100 - V_th)/delta_T) else: exp((v - V_th)/delta_T)
            temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) = if (abs(v-prev_v)>150) : prev_w + (0.02/tau_w) * (a * (V_peak- E_l) - prev_w) else: w
        """,
        refractory = 0.0
    )


    # AdEx, ugyanazzal a DBS-áramtaggal (itt stim = 0)
    GPe_TI = Neuron(
           parameters="""
            C_m = 40 * 1e-3         : population 
            G_l = 1.0 * 1e-3        : population        
            E_l = -55.1             : population
            delta_T = 1.7           : population
            V_th = -54.7            : population
            E_ex = 0.0              : population
            E_in = -65.0            : population
            I_e = 12.0 * 1e-3       : population
            stim = 0.0
            A_dbs = 0.0             : population
            f_dbs = 130.0           : population
            pw = 0.5                : population
            t_on = 500.0            : population
            T_set = 0.0             : population
            T_unset = 0.0           : population
            tau_ex = 10.0           : population
            tau_in = 5.5            : population
            tau_rec = 7            : population
            tau_w = 20.0            : population
            a = 2.5 * 1e-3          : population
            b = 70.0 * 1e-3         : population
            V_peak = 15.0           : population
            V_reset = -60.0         : population
        """,
           equations="""
            prev_v = v
            prev_w = w
            gate = ite(t >= t_on, ite(T_set > 0.0, ite(modulo(t - t_on, T_set + T_unset) < T_set, 1.0, 0.0), 1.0), 0.0)
            ph_dbs = modulo(1000.0 * (t - t_on), 1000000.0 / f_dbs) / 1000.0
            shape_dbs = ite(ph_dbs < pw, 1.0, ite(ph_dbs < 2.0 * pw, -1.0, 0.0))
            I_dbs = stim * A_dbs * gate * shape_dbs
            C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + g_rec * (E_in - v ) + I_e + I_dbs
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in
            tau_rec * dg_rec/dt = - g_rec
            tau_w * dw/dt = - w + a * (v - E_l)
        """,
        spike = "(v>V_peak) or (abs(v-prev_v)>150)",
        reset = """               
                   w = temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) + b
                   v = V_reset
        """,
        functions = """
            func_aux(v, V_th, delta_T, V_peak) = if v>1100: exp((1100 - V_th)/delta_T) else: exp((v - V_th)/delta_T)
            temp_w(w, v, prev_v, prev_w, tau_w, a, V_peak, E_l, b) = if (abs(v-prev_v)>150) : prev_w + (0.02/tau_w) * (a * (V_peak- E_l) - prev_w) else: w
        """,
        refractory = 0.0
    )


    # nincs DBS-áram
    FSN = Neuron(
       parameters="""
            C_m = 80.0 * 1e-3       : population       
            E_l = -80.0             : population
            V_th = -50.0            : population
            E_ex = 0.0              : population
            E_in = -74.0            : population
            I_e = 0.0 * 1e-3        : population
            tau_ex = 12.0           : population
            tau_in = 10.0           : population
            tau_w = 5.0             : population
            a = 0.025 * 1e-3        : population
            b = 0.0 * 1e-3          : population
            V_peak = 25.0           : population
            V_reset = -60.0         : population
            k = 1.0 * 1e-3          : population
            V_b = -55.0             : population  
        """,
       equations="""
            C_m * dv/dt = k * (v - E_l) * (v - V_th) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in         
            tau_w * dw/dt = - w + var_temp(v, V_b, a)      
        """,
        spike = "v > V_peak",
        reset = """v = V_reset
                   w += b 
        """,
        functions = """
            var_temp(v, s1, s2) = if s1 > v : s2 * pow((v - s1) , 3) else: 0
        """,
        refractory = 0.0
    )


    # nincs DBS-áram
    D2 = Neuron(
       parameters="""
            C_m = 15.2 * 1e-3       : population       
            E_l = -80.0             : population
            V_th = -29.7            : population
            E_ex = 0.0              : population
            E_in = -74.0            : population
            I_e = 0.0 * 1e-3        : population
            tau_ex = 12.0           : population
            tau_in = 10.0           : population
            tau_w = 100.0           : population
            a = -20.0 * 1e-3        : population
            b = 91.0 * 1e-3         : population
            V_peak = 40.0           : population
            V_reset = -60.0         : population
            k = 1.0 * 1e-3          : population
        """,
       equations="""
            C_m * dv/dt = k * (v - E_l) * (v - V_th) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in
            tau_w * dw/dt = - w + a * (v - E_l)
        """,
        spike = "v > V_peak",
        reset = """v = V_reset
                   w += b 
        """,
        refractory = 0.0
    )


    # nincs DBS-áram
    D1 = Neuron(
       parameters="""
            C_m = 15.2 * 1e-3       : population       
            E_l = -78.2             : population
            V_th = -29.7            : population
            E_ex = 0.0              : population
            E_in = -74.0            : population
            I_e = 0.0 * 1e-3        : population
            tau_ex = 12.0           : population
            tau_in = 10.0           : population
            tau_w = 100.0           : population
            a = -20.0 * 1e-3        : population
            b = 67.0 * 1e-3         : population
            V_peak = 40.0           : population
            V_reset = -60.0         : population
            k = 1.0 * 1e-3          : population
        """,
       equations="""        
            C_m * dv/dt = k * (v - E_l) * (v - V_th) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e
            tau_ex * dg_ex/dt = - g_ex
            tau_in * dg_in/dt = - g_in
            tau_w * dw/dt = - w + a * (v - E_l)
        """,
        spike = "v > V_peak",
        reset = """v = V_reset
                   w += b 
        """,
        refractory = 0.0
    )

    spike_times = [
      # kikapcsolva: az axonális impulzusforrás
      # list(np.arange(0, t_d1+t_d2, T_dbs)) for i in range(408)
      [t_d1 + t_d2 + 1000.0] for i in range(408)  # egyetlen impulzus a szimuláció vége után: a forrás néma
    ]

    P_dbs_STN  = ann.SpikeSourceArray(spike_times=spike_times)  # a betöltött hálózat hivatkozik rá, ezért marad

    P_STN = Population(geometry=408, neuron=STN)
    P_GPe_TA = Population(geometry=264, neuron=GPe_TA)
    P_GPe_TI = Population(geometry=780, neuron=GPe_TI)
    P_FSN = Population(geometry=420, neuron=FSN)
    P_D2 = Population(geometry=6000, neuron=D2)
    P_D1 = Population(geometry=6000, neuron=D1)

    P_ext_STN = PoissonPopulation(408, rates=0.5 * 1e3)
    P_ext_GPe_TA = PoissonPopulation(264, rates=0.1 * 1e3)
    P_ext_GPe_TI = PoissonPopulation(780, rates=0.82 * 1e3)
    P_ext_FSN = PoissonPopulation(420, rates=0.9444 * 1e3)
    P_ext_D2 = PoissonPopulation(6000, rates=1.08 * (0.3*Dd+0.75)* 1e3)  # itt hat a dopaminhiány
    P_ext_D1 = PoissonPopulation(6000, rates=1.12 * 1e3)

    P_STN.v = Normal(-80.2, 0)
    P_GPe_TA.v = Normal(-55.1, 0)
    P_GPe_TI.v = Normal(-55.1, 0)
    P_FSN.v = Normal(-80.0, 0)
    P_D2.v = Normal(-80.0, 0)
    P_D1.v = Normal(-78.2, 0)

    STP_F = ann.Synapse(
        parameters = """
        w = 0
        tau_f = 241
        tau_d = 491
        Inc_f = 1.4
        Inc_d = 0.9
        F_bound = 5
        """,
        equations = """
        dF/dt = (1 - F)/tau_f : init = 1.0, event-driven
        dD/dt = (1 - D)/tau_d : init = 1.0, event-driven   
        """,
        pre_spike="""
        g_target += w * F * D
        F *= (1 + (Inc_f - 1)*((F_bound - F)/(F_bound - 1)))
        D *= Inc_d
        """
    )

    STP_D= ann.Synapse(
        parameters = """
        w = 0
        tau_f = 148
        tau_d = 764
        Inc_f = 1.64
        Inc_d = 0.55
        F_bound = 5
        """,
        equations = """
        dF/dt = (1 - F)/tau_f : init = 1.0, event-driven
        dD/dt = (1 - D)/tau_d : init = 1.0, event-driven   
        """,
        pre_spike="""
        g_target += w * F * D
        F *= (1 + (Inc_f - 1)*((F_bound - F)/(F_bound - 1)))
        D *= Inc_d
        """
    )

    STP_P = ann.Synapse(
        parameters = """
        w = 0
        tau_f = 345
        tau_d = 700
        Inc_f = 1.34
        Inc_d = 0.86
        F_bound = 5
        """,
        equations = """
        dF/dt = (1 - F)/tau_f : init = 1.0, event-driven
        dD/dt = (1 - D)/tau_d : init = 1.0, event-driven   
        """,
        pre_spike="""
        g_target += w * F * D
        F *= (1 + (Inc_f - 1)*((F_bound - F)/(F_bound - 1)))
        D *= Inc_d
        """
    )


    if dbs_frac < dbs_frac_th:  # építő ág (új hálózat): itt soha nem fut
        D1toD1 = Projection(pre=P_D1, post=P_D1, target='in')
        D1toD1.connect_fixed_probability(weights=0.12 * 1e-3, probability=0.0607, delays=1.7)

        D1toD2 = Projection(pre=P_D1, post=P_D2, target='in')
        D1toD2.connect_fixed_probability(weights=0.30 * 1e-3, probability=0.0140, delays=1.7)

        D2toD1 = Projection(pre=P_D2, post=P_D1, target='in')
        D2toD1.connect_fixed_probability(weights=0.36 * 1e-3, probability=0.0653, delays=1.7)

        D2toD2 = Projection(pre=P_D2, post=P_D2, target='in')
        D2toD2.connect_fixed_probability(weights=0.20 * 1e-3, probability=0.0840, delays=1.7)

        D2toGPe_TI = Projection(pre=P_D2, post=P_GPe_TI, target='in')
        D2toGPe_TI.connect_fixed_probability(weights=1.28 * 1e-3, probability=0.0833, delays=7.0)

        FSNtoD1 = Projection(pre=P_FSN, post=P_D1, target='in')
        FSNtoD1.connect_fixed_probability(weights=6.6 * 1e-3, probability=0.0381, delays=1.7)

        FSNtoFSN = Projection(pre=P_FSN, post=P_FSN, target='in')
        FSNtoFSN.connect_fixed_probability(weights=0.5 * 1e-3, probability=0.0238, delays=1.0)

        FSNtoD2 = Projection(pre=P_FSN, post=P_D2, target='in')
        FSNtoD2.connect_fixed_probability(weights=4.8 * 1e-3, probability=0.0262, delays=1.7)

        GPe_TItoGPe_TI = Projection(pre=P_GPe_TI, post=P_GPe_TI, target='rec')
        GPe_TItoGPe_TI.connect_fixed_probability(weights=1.1 * 1e-3, probability=0.0321, delays=1.8)

        GPe_TItoGPe_TA = Projection(pre=P_GPe_TI, post=P_GPe_TA, target='in')
        GPe_TItoGPe_TA.connect_fixed_probability(weights=0.35 * 1e-3, probability=0.0321, delays=1.8)

        GPe_TItoFSN = Projection(pre=P_GPe_TI, post=P_FSN, target='in')
        GPe_TItoFSN.connect_fixed_probability(weights=1.6 * 1e-3, probability=0.0128, delays=7.0)

        GPe_TItoSTN = Projection(pre=P_GPe_TI, post=P_STN, target='in')
        GPe_TItoSTN.connect_fixed_probability(weights=0.08 * 1e-3, probability=0.0385, delays=1.8)

        GPe_TAtoD1 = Projection(pre=P_GPe_TA, post=P_D1, target='in')
        GPe_TAtoD1.connect_fixed_probability(weights=0.35 * 1e-3, probability=0.0379, delays=7.0)

        GPe_TAtoD2 = Projection(pre=P_GPe_TA, post=P_D2, target='in')
        GPe_TAtoD2.connect_fixed_probability(weights=0.61 * 1e-3, probability=0.0379, delays=7.0)

        GPe_TAtoFSN = Projection(pre=P_GPe_TA, post=P_FSN, target='in')
        GPe_TAtoFSN.connect_fixed_probability(weights=1.85 * 1e-3, probability=0.0379, delays=7.0)

        GPe_TAtoGPe_TA = Projection(pre=P_GPe_TA, post=P_GPe_TA, target='in')
        GPe_TAtoGPe_TA.connect_fixed_probability(weights=0.35 * 1e-3, probability=0.0189, delays=1.8)

        GPe_TAtoGPe_TI = Projection(pre=P_GPe_TA, post=P_GPe_TI, target='in')
        GPe_TAtoGPe_TI.connect_fixed_probability(weights=1.2 * 1e-3, probability=0.0189, delays=1.8)

        STNtoGPe_TA_F = Projection(pre=P_STN[0:136], post=P_GPe_TA, target='ex', synapse = STP_F)
        STNtoGPe_TA_F.connect_fixed_probability(weights=0.13 * 1e-3, probability=0.0735, delays=2)

        STNtoGPe_TA_D = Projection(pre=P_STN[136:272], post=P_GPe_TA, target='ex', synapse = STP_D)
        STNtoGPe_TA_D.connect_fixed_probability(weights=0.13 * 1e-3, probability=0.0735, delays=2)

        STNtoGPe_TA_P = Projection(pre=P_STN[272:408], post=P_GPe_TA, target='ex', synapse = STP_P)
        STNtoGPe_TA_P.connect_fixed_probability(weights=0.13 * 1e-3, probability=0.0735, delays=2)

        STNtoGPe_TI_F = Projection(pre=P_STN[0:136], post=P_GPe_TI, target='ex', synapse = STP_F)
        STNtoGPe_TI_F.connect_fixed_probability(weights=0.42* 1e-3, probability=0.0735, delays=2.0)

        STNtoGPe_TI_D = Projection(pre=P_STN[136:272], post=P_GPe_TI, target='ex', synapse = STP_D)
        STNtoGPe_TI_D.connect_fixed_probability(weights=0.42 * 1e-3, probability=0.0735, delays=2)

        STNtoGPe_TI_P = Projection(pre=P_STN[272:408], post=P_GPe_TI, target='ex', synapse = STP_P)
        STNtoGPe_TI_P.connect_fixed_probability(weights=0.42 * 1e-3, probability=0.0735, delays=2)

        exttoSTN = Projection(P_ext_STN, P_STN, 'ex')
        exttoSTN.connect_one_to_one(weights=Uniform(0.2 * 1e-3, 0.3 * 1e-3), delays = 0)

        exttoGPe_TA = Projection(P_ext_GPe_TA, P_GPe_TA, 'ex')
        exttoGPe_TA.connect_one_to_one(weights=Uniform(0.10 * 1e-3, 0.2 * 1e-3), delays = 0)

        exttoGPe_TI = Projection(P_ext_GPe_TI, P_GPe_TI, 'ex')
        exttoGPe_TI.connect_one_to_one(weights=Uniform(0.2 * 1e-3, 0.3 * 1e-3), delays = 0)

        exttoFSN = Projection(P_ext_FSN, P_FSN, 'ex')
        exttoFSN.connect_one_to_one(weights=Uniform(0.45 * 1e-3, 0.55 * 1e-3), delays = 0)

        exttoD2 = Projection(P_ext_D2, P_D2, 'ex')
        exttoD2.connect_one_to_one(weights=Uniform(0.4 * 1e-3, 0.5 * 1e-3), delays = 0)

        exttoD1 = Projection(P_ext_D1, P_D1, 'ex')
        exttoD1.connect_one_to_one(weights=Uniform(0.4 * 1e-3, 0.5 * 1e-3), delays = 0)

        dbstoGPe_TA_F = ann.Projection(P_dbs_STN[0:136], P_GPe_TA, 'ex', synapse = STP_F)
        dbstoGPe_TA_F.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TA_D = ann.Projection(P_dbs_STN[136:272], P_GPe_TA, 'ex', synapse = STP_D)
        dbstoGPe_TA_D.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TA_P = ann.Projection(P_dbs_STN[272:408], P_GPe_TA, 'ex', synapse = STP_P)
        dbstoGPe_TA_P.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_F = ann.Projection(P_dbs_STN[0:136], P_GPe_TI, 'ex', synapse = STP_F)
        dbstoGPe_TI_F.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_D = ann.Projection(P_dbs_STN[136:272], P_GPe_TI, 'ex', synapse = STP_D)
        dbstoGPe_TI_D.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_P = ann.Projection(P_dbs_STN[272:408], P_GPe_TI, 'ex', synapse = STP_P)
        dbstoGPe_TI_P.connect_all_to_all(weights=0, delays=2.0)
    else:  # a mentett hálózat betöltése a 130.00/0.02/<hálózat>/-ból
        D1toD1 = Projection(pre=P_D1, post=P_D1, target='in')
        D1toD1.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/D1toD1.npz')

        D1toD2 = Projection(pre=P_D1, post=P_D2, target='in')
        D1toD2.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/D1toD2.npz')

        D2toD1 = Projection(pre=P_D2, post=P_D1, target='in')
        D2toD1.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/D2toD1.npz')

        D2toD2 = Projection(pre=P_D2, post=P_D2, target='in')
        D2toD2.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/D2toD2.npz')

        D2toGPe_TI = Projection(pre=P_D2, post=P_GPe_TI, target='in')
        D2toGPe_TI.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/D2toGPe_TI.npz')

        FSNtoD1 = Projection(pre=P_FSN, post=P_D1, target='in')
        FSNtoD1.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/FSNtoD1.npz')

        FSNtoFSN = Projection(pre=P_FSN, post=P_FSN, target='in')
        FSNtoFSN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/FSNtoFSN.npz')

        FSNtoD2 = Projection(pre=P_FSN, post=P_D2, target='in')
        FSNtoD2.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/FSNtoD2.npz')

        GPe_TItoGPe_TI = Projection(pre=P_GPe_TI, post=P_GPe_TI, target='rec')
        GPe_TItoGPe_TI.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TItoGPe_TI.npz')

        GPe_TItoGPe_TA = Projection(pre=P_GPe_TI, post=P_GPe_TA, target='in')
        GPe_TItoGPe_TA.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TItoGPe_TA.npz')

        GPe_TItoFSN = Projection(pre=P_GPe_TI, post=P_FSN, target='in')
        GPe_TItoFSN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TItoFSN.npz')

        GPe_TItoSTN = Projection(pre=P_GPe_TI, post=P_STN, target='in')
        GPe_TItoSTN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TItoSTN.npz')

        GPe_TAtoD1 = Projection(pre=P_GPe_TA, post=P_D1, target='in')
        GPe_TAtoD1.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TAtoD1.npz')

        GPe_TAtoD2 = Projection(pre=P_GPe_TA, post=P_D2, target='in')
        GPe_TAtoD2.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TAtoD2.npz')

        GPe_TAtoFSN = Projection(pre=P_GPe_TA, post=P_FSN, target='in')
        GPe_TAtoFSN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TAtoFSN.npz')

        GPe_TAtoGPe_TA = Projection(pre=P_GPe_TA, post=P_GPe_TA, target='in')
        GPe_TAtoGPe_TA.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TAtoGPe_TA.npz')

        GPe_TAtoGPe_TI = Projection(pre=P_GPe_TA, post=P_GPe_TI, target='in')
        GPe_TAtoGPe_TI.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/GPe_TAtoGPe_TI.npz')

        STNtoGPe_TA_F = Projection(pre=P_STN[0:136], post=P_GPe_TA, target='ex', synapse = STP_F)
        STNtoGPe_TA_F.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TA_F.npz')

        STNtoGPe_TA_D = Projection(pre=P_STN[136:272], post=P_GPe_TA, target='ex', synapse = STP_D)
        STNtoGPe_TA_D.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TA_D.npz')

        STNtoGPe_TA_P = Projection(pre=P_STN[272:408], post=P_GPe_TA, target='ex', synapse = STP_P)
        STNtoGPe_TA_P.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TA_P.npz')

        STNtoGPe_TI_F = Projection(pre=P_STN[0:136], post=P_GPe_TI, target='ex', synapse = STP_F)
        STNtoGPe_TI_F.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TI_F.npz')

        STNtoGPe_TI_D = Projection(pre=P_STN[136:272], post=P_GPe_TI, target='ex', synapse = STP_D)
        STNtoGPe_TI_D.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TI_D.npz')

        STNtoGPe_TI_P = Projection(pre=P_STN[272:408], post=P_GPe_TI, target='ex', synapse = STP_P)
        STNtoGPe_TI_P.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/STNtoGPe_TI_P.npz')

        exttoSTN = Projection(P_ext_STN, P_STN, 'ex')
        exttoSTN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoSTN.npz')


        exttoGPe_TA = Projection(P_ext_GPe_TA, P_GPe_TA, 'ex')
        exttoGPe_TA.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoGPe_TA.npz')

        exttoGPe_TI = Projection(P_ext_GPe_TI, P_GPe_TI, 'ex')
        exttoGPe_TI.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoGPe_TI.npz')

        exttoFSN = Projection(P_ext_FSN, P_FSN, 'ex')
        exttoFSN.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoFSN.npz')

        exttoD2 = Projection(P_ext_D2, P_D2, 'ex')
        exttoD2.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoD2.npz')

        exttoD1 = Projection(P_ext_D1, P_D1, 'ex')
        exttoD1.connect_from_file(filename=connectivity_directory + str(it) + '/Connectivity/exttoD1.npz')

        dbstoGPe_TA_F = ann.Projection(P_dbs_STN[0:136], P_GPe_TA, 'ex', synapse = STP_F)
        dbstoGPe_TA_F.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TA_D = ann.Projection(P_dbs_STN[136:272], P_GPe_TA, 'ex', synapse = STP_D)
        dbstoGPe_TA_D.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TA_P = ann.Projection(P_dbs_STN[272:408], P_GPe_TA, 'ex', synapse = STP_P)
        dbstoGPe_TA_P.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_F = ann.Projection(P_dbs_STN[0:136], P_GPe_TI, 'ex', synapse = STP_F)
        dbstoGPe_TI_F.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_D = ann.Projection(P_dbs_STN[136:272], P_GPe_TI, 'ex', synapse = STP_D)
        dbstoGPe_TI_D.connect_all_to_all(weights=0, delays=2.0)

        dbstoGPe_TI_P = ann.Projection(P_dbs_STN[272:408], P_GPe_TI, 'ex', synapse = STP_P)
        dbstoGPe_TI_P.connect_all_to_all(weights=0, delays=2.0)

    # kikapcsolva: helyette saját build mappa (párhuzamos futások)
    # compile()
    compile(directory=_args.build_dir)

    # kikapcsolva: a hálózat azonos a betöltöttel, nem kell újra menteni
    # D1toD1.save_connectivity(filename=it_directory + '/Connectivity/D1toD1.npz')
    # D1toD2.save_connectivity(filename=it_directory +'/Connectivity/D1toD2.npz')
    # D2toD1.save_connectivity(filename=it_directory +'/Connectivity/D2toD1.npz')
    # D2toD2.save_connectivity(filename=it_directory +'/Connectivity/D2toD2.npz')
    # D2toGPe_TI.save_connectivity(filename=it_directory +'/Connectivity/D2toGPe_TI.npz')
    # FSNtoD1.save_connectivity(filename=it_directory +'/Connectivity/FSNtoD1.npz')
    # FSNtoFSN.save_connectivity(filename=it_directory +'/Connectivity/FSNtoFSN.npz')
    # FSNtoD2.save_connectivity(filename=it_directory +'/Connectivity/FSNtoD2.npz')
    # GPe_TItoGPe_TI.save_connectivity(filename=it_directory +'/Connectivity/GPe_TItoGPe_TI.npz')
    # GPe_TItoGPe_TA.save_connectivity(filename=it_directory +'/Connectivity/GPe_TItoGPe_TA.npz')
    # GPe_TItoFSN.save_connectivity(filename=it_directory +'/Connectivity/GPe_TItoFSN.npz')
    # GPe_TItoSTN.save_connectivity(filename=it_directory +'/Connectivity/GPe_TItoSTN.npz')
    # GPe_TAtoD1.save_connectivity(filename=it_directory +'/Connectivity/GPe_TAtoD1.npz')
    # GPe_TAtoD2.save_connectivity(filename=it_directory +'/Connectivity/GPe_TAtoD2.npz')
    # GPe_TAtoFSN.save_connectivity(filename=it_directory +'/Connectivity/GPe_TAtoFSN.npz')
    # GPe_TAtoGPe_TA.save_connectivity(filename=it_directory +'/Connectivity/GPe_TAtoGPe_TA.npz')
    # GPe_TAtoGPe_TI.save_connectivity(filename=it_directory +'/Connectivity/GPe_TAtoGPe_TI.npz')
    # STNtoGPe_TA_F.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_F.npz')
    # STNtoGPe_TA_D.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_D.npz')
    # STNtoGPe_TA_P.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_P.npz')
    # STNtoGPe_TI_F.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_F.npz')
    # STNtoGPe_TI_D.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_D.npz')
    # STNtoGPe_TI_P.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_P.npz')
    # exttoSTN.save_connectivity(filename=it_directory +'/Connectivity/exttoSTN.npz')
    # exttoGPe_TA.save_connectivity(filename=it_directory +'/Connectivity/exttoGPe_TA.npz')
    # exttoGPe_TI.save_connectivity(filename=it_directory +'/Connectivity/exttoGPe_TI.npz')
    # exttoFSN.save_connectivity(filename=it_directory +'/Connectivity/exttoFSN.npz')
    # exttoD2.save_connectivity(filename=it_directory +'/Connectivity/exttoD2.npz')
    # exttoD1.save_connectivity(filename=it_directory +'/Connectivity/exttoD1.npz')

    m_STN = Monitor(P_STN, ['spike'])
    m_GPe_TA = Monitor(P_GPe_TA, ['spike'])
    m_GPe_TI = Monitor(P_GPe_TI, ['spike'])
    m_FSN = Monitor(P_FSN, ['spike'])
    m_D2 = Monitor(P_D2, ['spike'])
    m_D1 = Monitor(P_D1, ['spike'])

    # az axonális DBS előkészítése (eredeti, itt nem hívjuk)
    def temp1():
        temp1_TA_F = np.load(it_directory +'/Connectivity/STNtoGPe_TA_F'+'.npz', allow_pickle=True)
        temp1_TA_D = np.load(it_directory +'/Connectivity/STNtoGPe_TA_D'+'.npz', allow_pickle=True)
        temp1_TA_P = np.load(it_directory +'/Connectivity/STNtoGPe_TA_P'+'.npz', allow_pickle=True)
        temp1_TI_F = np.load(it_directory +'/Connectivity/STNtoGPe_TI_F'+'.npz', allow_pickle=True)
        temp1_TI_D = np.load(it_directory +'/Connectivity/STNtoGPe_TI_D'+'.npz', allow_pickle=True)
        temp1_TI_P = np.load(it_directory +'/Connectivity/STNtoGPe_TI_P'+'.npz', allow_pickle=True)

        if dbs_frac<dbs_frac_th:
            ne_dbs = random.sample(range(P_STN.size),int(dbs_frac*P_STN.size))
        if dbs_frac>dbs_frac_th:
            ne_dbs_previous = pd.read_csv(previous_directory + str(it) + '/ne_dbs.csv')

            ne_dbs_additional = random.sample(list(set(range(P_STN.size))-set(ne_dbs_previous['0'])),int(dbs_frac*P_STN.size)-len(ne_dbs_previous))
            ne_dbs = set(ne_dbs_previous['0'])
            ne_dbs.update(ne_dbs_additional)

        for post in temp1_TA_F['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
            # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TA_F[int(post)].pre_ranks:
                    dbstoGPe_TA_F[int(post)].prune_synapse(pre)

        for post in temp1_TA_D['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
            # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TA_D[int(post)].pre_ranks:
                    dbstoGPe_TA_D[int(post)].prune_synapse(pre)

        for post in temp1_TA_P['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
            # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TA_P[int(post)].pre_ranks:
                    dbstoGPe_TA_P[int(post)].prune_synapse(pre)

        for post in temp1_TI_F['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
                # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TI_F[int(post)].pre_ranks:
                    dbstoGPe_TI_F[int(post)].prune_synapse(pre)

        for post in temp1_TI_D['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
            # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TI_D[int(post)].pre_ranks:
                    dbstoGPe_TI_D[int(post)].prune_synapse(pre)

        for post in temp1_TI_P['post_ranks']:
            # For pre-synaptic neurons close to electrode
            for pre in ne_dbs:
            # If the neurons are connected to the neurons close to dbs electrode
                if pre in STNtoGPe_TI_P[int(post)].pre_ranks:
                    dbstoGPe_TI_P[int(post)].prune_synapse(pre)

        # dbstoGPe_TA_F.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_F'+'.npz')
        temp1b_TA_F = np.load(it_directory +'/Connectivity/dbstoGPe_TA_F'+'.npz', allow_pickle=True)

        # dbstoGPe_TI_F.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_F'+'.npz')
        temp1b_TI_F = np.load(it_directory +'/Connectivity/dbstoGPe_TI_F'+'.npz', allow_pickle=True)

        # dbstoGPe_TA_D.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_D'+'.npz')
        temp1b_TA_D = np.load(it_directory +'/Connectivity/dbstoGPe_TA_D'+'.npz', allow_pickle=True)


        # dbstoGPe_TI_D.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_D'+'.npz')
        temp1b_TI_D = np.load(it_directory +'/Connectivity/dbstoGPe_TI_D'+'.npz', allow_pickle=True)

        # dbstoGPe_TA_P.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_P'+'.npz')
        temp1b_TA_P = np.load(it_directory +'/Connectivity/dbstoGPe_TA_P'+'.npz', allow_pickle=True)

        # dbstoGPe_TI_P.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_P'+'.npz')
        temp1b_TI_P = np.load(it_directory +'/Connectivity/dbstoGPe_TI_P'+'.npz', allow_pickle=True)

        return ne_dbs, temp1_TA_F, temp1_TA_D, temp1_TA_P, temp1_TI_F, temp1_TI_D, temp1_TI_P


    # kikapcsolva: nincs szinapszis-átkötés
    # ne_dbs, temp1_TA_F, temp1_TA_D, temp1_TA_P, temp1_TI_F, temp1_TI_D, temp1_TI_P = temp1()
    P_target = {'STN': P_STN, 'GPe_TI': P_GPe_TI, 'GPe_TA': P_GPe_TA}[_args.target]
    # ugyanazok a stimulált STN-sejtek, mint az axonális DBS-nél
    ne_file = os.getcwd() + '/130.00/' + "%0.2f/" % dbs_frac + str(it) + '/ne_dbs.csv'
    if _args.target == 'STN' and os.path.exists(ne_file):
        ne_dbs = sorted(int(x) for x in pd.read_csv(ne_file)['0'])
    else:
        ne_dbs = sorted(random.Random(1000 + it).sample(range(P_target.size), int(dbs_frac * P_target.size)))  # GPe-célpontnál: véletlen sejtek, rögzített maggal
    stim_vec = np.zeros(P_target.size)
    stim_vec[ne_dbs] = 1.0  # az I_dbs csak a stimulált sejtekben nem nulla
    P_target.stim = stim_vec
    P_target.A_dbs = _args.amp * 1e-3  # pA -> nA
    P_target.f_dbs = _args.freq
    P_target.pw = _args.pw
    P_target.t_on = float(t_d1)  # bekapcsolás 500 ms-kor, mint az axonális DBS-nél
    P_target.T_set = _args.t_set
    P_target.T_unset = _args.t_unset
    pd.DataFrame([dict(vars(_args), wave='biph', n_stimulated=len(ne_dbs), run_name=run_name)]).to_csv(it_directory + '/stim_config.csv', index=False)  # a futás beállításai -> stim_config.csv
    pd.DataFrame(ne_dbs).to_csv(it_directory +'/ne_dbs.csv', index = False)  # a stimulált sejtek listája

    simulate(t_d1)  # 500 ms stimulus nélkül
    enable_callbacks()
    print('dbs_on func')
    # kikapcsolva: az axonális DBS bekapcsolása (szinapszis-átkötés); itt a gate kapcsolja be az áramot
    # for pre in ne_dbs:
        # for post in temp1_TA_F['post_ranks']:
            # if pre in STNtoGPe_TA_F[int(post)].pre_ranks:
                # STNtoGPe_TA_F[int(post)].prune_synapse(pre)
                # dbstoGPe_TA_F[int(post)].create_synapse(pre, 0.13* 1e-3,delay=2)

        # for post in temp1_TA_D['post_ranks']:
            # if pre in STNtoGPe_TA_D[int(post)].pre_ranks:
                # STNtoGPe_TA_D[int(post)].prune_synapse(pre)
                # dbstoGPe_TA_D[int(post)].create_synapse(pre, 0.13* 1e-3,delay=2)

        # for post in temp1_TA_P['post_ranks']:
            # if pre in STNtoGPe_TA_P[int(post)].pre_ranks:
                # STNtoGPe_TA_P[int(post)].prune_synapse(pre)
                # dbstoGPe_TA_P[int(post)].create_synapse(pre, 0.13* 1e-3,delay=2)

        # for post in temp1_TI_F['post_ranks']:
            # if pre in STNtoGPe_TI_F[int(post)].pre_ranks:
                # STNtoGPe_TI_F[int(post)].prune_synapse(pre)
                # dbstoGPe_TI_F[int(post)].create_synapse(pre, 0.42* 1e-3,delay=2)

        # for post in temp1_TI_D['post_ranks']:
            # if pre in STNtoGPe_TI_D[int(post)].pre_ranks:
                # STNtoGPe_TI_D[int(post)].prune_synapse(pre)
                # dbstoGPe_TI_D[int(post)].create_synapse(pre, 0.42* 1e-3,delay=2)

        # for post in temp1_TI_P['post_ranks']:
            # if pre in STNtoGPe_TI_P[int(post)].pre_ranks:
                # STNtoGPe_TI_P[int(post)].prune_synapse(pre)
                # dbstoGPe_TI_P[int(post)].create_synapse(pre, 0.42* 1e-3,delay=2)
    # kikapcsolva: nincs átkötés, nincs mit menteni
    # print('save connectivity after dbs')
    # dbstoGPe_TA_F.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_F_afterdbs'+'.npz')
    # dbstoGPe_TA_D.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_D_afterdbs'+'.npz')
    # dbstoGPe_TA_P.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TA_P_afterdbs'+'.npz')
    # dbstoGPe_TI_F.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_F_afterdbs'+'.npz')
    # dbstoGPe_TI_D.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_D_afterdbs'+'.npz')
    # dbstoGPe_TI_P.save_connectivity(filename=it_directory +'/Connectivity/dbstoGPe_TI_P_afterdbs'+'.npz')
    # STNtoGPe_TA_F.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_F_afterdbs'+'.npz')
    # STNtoGPe_TA_D.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_D_afterdbs'+'.npz')
    # STNtoGPe_TA_P.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TA_P_afterdbs'+'.npz')
    # STNtoGPe_TI_F.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_F_afterdbs'+'.npz')
    # STNtoGPe_TI_D.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_D_afterdbs'+'.npz')
    # STNtoGPe_TI_P.save_connectivity(filename=it_directory +'/Connectivity/STNtoGPe_TI_P_afterdbs'+'.npz')

    simulate(t_d2)  # a stimulus alatti szakasz (a gate t_on-kor bekapcsol)
    enable_callbacks()

    # tüskeidők és sejtindexek -> data_<pop>.pickle
    pd.DataFrame(m_STN.raster_plot(m_STN.get('spike'))).to_pickle(it_directory +'/data_STN.pickle')
    pd.DataFrame(m_GPe_TI.raster_plot(m_GPe_TI.get('spike'))).to_pickle(it_directory +'/data_GPe_TI.pickle')
    pd.DataFrame(m_GPe_TA.raster_plot(m_GPe_TA.get('spike'))).to_pickle(it_directory +'/data_GPe_TA.pickle')
    pd.DataFrame(m_FSN.raster_plot(m_FSN.get('spike'))).to_pickle(it_directory +'/data_FSN.pickle')
    pd.DataFrame(m_D2.raster_plot(m_D2.get('spike'))).to_pickle(it_directory +'/data_D2.pickle')
    pd.DataFrame(m_D1.raster_plot(m_D1.get('spike'))).to_pickle(it_directory +'/data_D1.pickle')
