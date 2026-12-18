# =====================================================================
# BGnetwork_STP_withoutDBS.py – Ahmadipour et al. (2026) eredeti szkriptje, minimális módosításokkal
# Forrás: https://github.com/MahboubehAhmadipour/BGNetwork_STP_DBS (commit 1725ddb)
# Egészséges (Dd = 0.166) és PD (Dd = 0.5) állapot DBS nélkül, a 130.00/0.02/<hálózat>/ mentett hálózatain.
# Futtatás a referencia-mappából (előtte a step1 0.02 futás kell):  python BGnetwork_STP_withoutDBS.py <Dd> <hálózat>
# A módosított sorok mellett "MÓDOSÍTVA", az eredeti sor kikommentelve fölötte.
# =====================================================================
import ANNarchy as ann
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

plt.rcParams.update({'font.size': 40})
plt.rc('axes', labelsize=30)
plt.rc('xtick', labelsize=20)
plt.rc('ytick', labelsize=20)
plt.rcParams["font.family"] = "serif"
plt.rcParams["mathtext.fontset"] = "dejavuserif"

t_d1 = 6000
dt_value = 0.04

# connectivity_directory_2perc = 'PATH TO THE DIRECTORY OF DATA OF BG WITH STP UNDER DBS/130.00/0.02/'
connectivity_directory_2perc = os.getcwd() + '/130.00/0.02/'  # MÓDOSÍTVA: helykitöltő helyett a futtatási mappa

Dd_all= [0.166, 0.500]
import sys  # MÓDOSÍTVA: Dd és hálózat a parancssorból (egy folyamat = egy hálózat)
if len(sys.argv) > 1:
    Dd_all = [float(sys.argv[1])]
trials_to_run = [int(sys.argv[2])] if len(sys.argv) > 2 else range(4)

for Dd in Dd_all:
    main_directory = "%0.3f"%Dd   
    # os.mkdir(main_directory)
    os.makedirs(main_directory, exist_ok=True)  # MÓDOSÍTVA: a mappa már létezhet
    
    #ann.clear()
    # for it in range(4):
    for it in trials_to_run:  # MÓDOSÍTVA
        print('it: %.2f ' % it)
        keep_vars = ['trials_to_run', 'connectivity_directory_2perc', 'main_directory', 't_d1', 'Dd', 'dt_value', 'ann', 'it', 'np', 'pd', 'plt']
        for var in list(globals().keys()):
            if var not in keep_vars and not var.startswith('__'):
                del globals()[var]            
        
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

        ann.setup(dt=dt_value, structural_plasticity= True, method='rk4') 

        it_directory = main_directory + '/' + str(it)
        os.mkdir(it_directory)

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
                C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e  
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
                C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + I_e  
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
                C_m * dv/dt = -G_l * (v - E_l) + G_l * delta_T * func_aux(v, V_th, delta_T, V_peak) - w + g_ex * (E_ex - v) + g_in * (E_in - v ) + g_rec * (E_in - v ) + I_e  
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
        P_ext_D2 = PoissonPopulation(6000, rates= 1.08 * (0.3*Dd+0.75) * 1e3)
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

        D1toD1 = Projection(pre=P_D1, post=P_D1, target='in')
        D1toD1.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/D1toD1.npz')

        D1toD2 = Projection(pre=P_D1, post=P_D2, target='in')
        D1toD2.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/D1toD2.npz')

        D2toD1 = Projection(pre=P_D2, post=P_D1, target='in')
        D2toD1.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/D2toD1.npz')

        D2toD2 = Projection(pre=P_D2, post=P_D2, target='in')
        D2toD2.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/D2toD2.npz')

        D2toGPe_TI = Projection(pre=P_D2, post=P_GPe_TI, target='in')
        D2toGPe_TI.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/D2toGPe_TI.npz')

        FSNtoD1 = Projection(pre=P_FSN, post=P_D1, target='in')
        FSNtoD1.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/FSNtoD1.npz')

        FSNtoFSN = Projection(pre=P_FSN, post=P_FSN, target='in')
        FSNtoFSN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/FSNtoFSN.npz')

        FSNtoD2 = Projection(pre=P_FSN, post=P_D2, target='in')
        FSNtoD2.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/FSNtoD2.npz')

        GPe_TItoGPe_TI = Projection(pre=P_GPe_TI, post=P_GPe_TI, target='rec')
        GPe_TItoGPe_TI.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TItoGPe_TI.npz')

        GPe_TItoGPe_TA = Projection(pre=P_GPe_TI, post=P_GPe_TA, target='in')
        GPe_TItoGPe_TA.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TItoGPe_TA.npz')

        GPe_TItoFSN = Projection(pre=P_GPe_TI, post=P_FSN, target='in')
        GPe_TItoFSN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TItoFSN.npz')

        GPe_TItoSTN = Projection(pre=P_GPe_TI, post=P_STN, target='in')
        GPe_TItoSTN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TItoSTN.npz')

        GPe_TAtoD1 = Projection(pre=P_GPe_TA, post=P_D1, target='in')
        GPe_TAtoD1.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TAtoD1.npz')

        GPe_TAtoD2 = Projection(pre=P_GPe_TA, post=P_D2, target='in')
        GPe_TAtoD2.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TAtoD2.npz')

        GPe_TAtoFSN = Projection(pre=P_GPe_TA, post=P_FSN, target='in')
        GPe_TAtoFSN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TAtoFSN.npz')

        GPe_TAtoGPe_TA = Projection(pre=P_GPe_TA, post=P_GPe_TA, target='in')
        GPe_TAtoGPe_TA.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TAtoGPe_TA.npz')

        GPe_TAtoGPe_TI = Projection(pre=P_GPe_TA, post=P_GPe_TI, target='in')
        GPe_TAtoGPe_TI.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/GPe_TAtoGPe_TI.npz')

        STNtoGPe_TA_F = Projection(pre=P_STN[0:136], post=P_GPe_TA, target='ex', synapse = STP_F)
        STNtoGPe_TA_F.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TA_F.npz')

        STNtoGPe_TA_D = Projection(pre=P_STN[136:272], post=P_GPe_TA, target='ex', synapse = STP_D)
        STNtoGPe_TA_D.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TA_D.npz')

        STNtoGPe_TA_P = Projection(pre=P_STN[272:408], post=P_GPe_TA, target='ex', synapse = STP_P)
        STNtoGPe_TA_P.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TA_P.npz')

        STNtoGPe_TI_F = Projection(pre=P_STN[0:136], post=P_GPe_TI, target='ex', synapse = STP_F)
        STNtoGPe_TI_F.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TI_F.npz')

        STNtoGPe_TI_D = Projection(pre=P_STN[136:272], post=P_GPe_TI, target='ex', synapse = STP_D)
        STNtoGPe_TI_D.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TI_D.npz')

        STNtoGPe_TI_P = Projection(pre=P_STN[272:408], post=P_GPe_TI, target='ex', synapse = STP_P)
        STNtoGPe_TI_P.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/STNtoGPe_TI_P.npz')

        exttoSTN = Projection(P_ext_STN, P_STN, 'ex')
        exttoSTN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoSTN.npz')


        exttoGPe_TA = Projection(P_ext_GPe_TA, P_GPe_TA, 'ex')
        exttoGPe_TA.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoGPe_TA.npz')


        exttoGPe_TI = Projection(P_ext_GPe_TI, P_GPe_TI, 'ex')
        exttoGPe_TI.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoGPe_TI.npz')

        exttoFSN = Projection(P_ext_FSN, P_FSN, 'ex')
        exttoFSN.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoFSN.npz')

        exttoD2 = Projection(P_ext_D2, P_D2, 'ex')
        exttoD2.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoD2.npz')

        exttoD1 = Projection(P_ext_D1, P_D1, 'ex')
        exttoD1.connect_from_file(filename=connectivity_directory_2perc + str(it) + '/Connectivity/exttoD1.npz')

        ann.compile()

        # m_STN = Monitor(P_STN, ['spike', 'v', 'g_ex', 'g_in'])
        m_STN = Monitor(P_STN, ['spike'])  # MÓDOSÍTVA: v és g rögzítése kikapcsolva (hálózatonként több GB, az elemzéshez nem kell)
        m_GPe_TA = Monitor(P_GPe_TA, ['spike'])
        # m_GPe_TI = Monitor(P_GPe_TI, ['spike', 'v', 'g_ex', 'g_in', 'g_rec'])
        m_GPe_TI = Monitor(P_GPe_TI, ['spike'])  # MÓDOSÍTVA: ugyanígy
        m_FSN = Monitor(P_FSN, ['spike'])
        m_D2 = Monitor(P_D2, ['spike'])
        m_D1 = Monitor(P_D1, ['spike'])
        #m_SNR = Monitor(P_SNR, ['spike'])

        ann.simulate(t_d1)
        enable_callbacks()    
        
        pd.DataFrame(m_STN.raster_plot(m_STN.get('spike'))).to_pickle(it_directory +'/data_STN.pickle')
        pd.DataFrame(m_GPe_TI.raster_plot(m_GPe_TI.get('spike'))).to_pickle(it_directory +'/data_GPe_TI.pickle')
        pd.DataFrame(m_GPe_TA.raster_plot(m_GPe_TA.get('spike'))).to_pickle(it_directory +'/data_GPe_TA.pickle')
        pd.DataFrame(m_FSN.raster_plot(m_FSN.get('spike'))).to_pickle(it_directory +'/data_FSN.pickle')
        pd.DataFrame(m_D2.raster_plot(m_D2.get('spike'))).to_pickle(it_directory +'/data_D2.pickle')
        pd.DataFrame(m_D1.raster_plot(m_D1.get('spike'))).to_pickle(it_directory +'/data_D1.pickle')
        
        # MÓDOSÍTVA: a v és g mentése kikapcsolva (nincs rögzítve)
        # pd.DataFrame(m_STN.get('v')).to_pickle(it_directory +'/v_STN.pickle')
        # pd.DataFrame(m_STN.get('g_ex')).to_pickle(it_directory +'/g_ex_STN.pickle')
        # pd.DataFrame(m_STN.get('g_in')).to_pickle(it_directory +'/g_in_STN.pickle')

        # pd.DataFrame(m_GPe_TI.get('v')).to_pickle(it_directory +'/v_GPe_TI.pickle')
        # pd.DataFrame(m_GPe_TI.get('g_ex')).to_pickle(it_directory +'/g_ex_GPe_TI.pickle')
        # pd.DataFrame(m_GPe_TI.get('g_in')).to_pickle(it_directory +'/g_in_GPe_TI.pickle')
        # pd.DataFrame(m_GPe_TI.get('g_rec')).to_pickle(it_directory +'/g_rec_GPe_TI.pickle')
        
        ann.clear()
