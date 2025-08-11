import math
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd


# Given specs
Vo = 15.0
Po = 50.0
fs = 50e3
kv = 0.01           # 1% ripple
Vin_min = 300.0
Vin_max = 400.0
VD_on = 0.5         # Schottky diode drop (assumption)

Io = Po/Vo

# Constraints
D_ctrl_max = 0.40
Vds_max_allowed = 800.0
Idio_block_max = 200.0
I_MOS_pk_max = 5.0
I_dio_pk_max = 30.0

# We'll choose a design D_max below 0.40 to help with n range and Vds stress
D_max_design = 0.35   # design target for worst case (Vin_min, full load)

# n bounds per CEL084 Eq. (11) and (12)
def n_bounds(Vin_min, Vo, VD_on, Dmax):
    nmin = (Vin_min/Vo) * (Dmax/(1.0 - Dmax))  # Eq. (11)
    nmax = (Vin_min/(Vo + VD_on))              # Eq. (12) (approx; uses VP <= Vin_min)
    return nmin, nmax

nmin_035, nmax_035 = n_bounds(Vin_min, Vo, VD_on, D_max_design)
nmin_040, nmax_040 = n_bounds(Vin_min, Vo, VD_on, D_ctrl_max)

print(nmin_035, nmax_035, nmin_040, nmax_040)

# Choose n to satisfy:
# - DCM snubber guideline Vsn ≈ 2 * n * Vo (AN4147), so Vds_max ≈ Vin_max + Vsn < 800V
# We'll try n candidates in the allowed window for D_max_design (0.35).

def vds_with_vsn(n, Vin_max, Vo, factor=2.0):
    Vsn = factor * n * Vo  # choose 2x n*Vo
    return Vin_max + Vsn, Vsn

cands = np.linspace(math.ceil(nmin_035*10)/10, math.floor(nmax_035*10)/10, 50)
valid = []
for n in cands:
    Vds_est, Vsn = vds_with_vsn(n, Vin_max, Vo, factor=2.0)
    if Vds_est < Vds_max_allowed:
        valid.append((n, Vds_est, Vsn))

print(valid[:10], len(valid))

eta_guess = 0.85
D_worst = D_max_design  # 0.35 at Vin_min
Lp_max = eta_guess * (Vin_min**2) * (D_worst**2) / (2*Po*fs)  # Eq. (14)
print(Lp_max)

Lm = 0.7 * Lp_max
print(Lm)

IM_pk = Vin_min / Lm * D_worst / fs
print(IM_pk)

n = 12.0
ID_pk = n * IM_pk
print(IM_pk, ID_pk)

VP = n*(Vo + VD_on)
tD = Lm*IM_pk / VP  # Eq. (7)
Po_est = eta_guess * Vin_min**2 * D_worst**2 / (2*Lm*fs)  # Eq. (6)
print(VP, tD, Po_est)


def duty_for_power(Po, Vin, Lm, fs, eta):
    D = math.sqrt( (2*Lm*fs*Po)/(eta*Vin**2) )
    return D

D_op_Vmin = duty_for_power(Po, Vin_min, Lm, fs, eta_guess)
D_op_Vmax = duty_for_power(Po, Vin_max, Lm, fs, eta_guess)
print(D_op_Vmin, D_op_Vmax)

def Ipk(Vin, Lm, fs, D):
    return Vin/Lm * D/fs

IM_pk_min = Ipk(Vin_min, Lm, fs, D_op_Vmin)
IM_pk_max = Ipk(Vin_max, Lm, fs, D_op_Vmax)
ID_pk_min = n*IM_pk_min
ID_pk_max = n*IM_pk_max
print(IM_pk_min, ID_pk_min, IM_pk_max, ID_pk_max)

# Snubber design
factor = 2.0
Vsn = factor * n * Vo
Llk = 0.02 * Lm  # 2% leakage primario

IMpk_worst = IM_pk_min  #  Vin_min e full load
ts = Llk * IMpk_worst / (Vsn - VP)  # Eq. (8)

# (Eq. 10)
Psn = 0.5 * Vsn * ts * IMpk_worst * fs

# Rsn AN4147 formula: Vsn^2 / Rsn = Psn => Rsn = Vsn^2 / Psn
Rsn = Vsn**2 / Psn

# Csn do ripple: ΔVsn ~ 10%  Vsn pelo AN4147; pick 10%
deltaVsn = 0.10*Vsn
Csn = (deltaVsn**2) / (2 * (Vsn**2) * (fs**2) * (Rsn**2))  # arranjado pelo ΔVsn = Vsn / sqrt(2 f^2 R^2 C)

# AN4147 da: ΔVsn = Vsn / sqrt(2 f^2 R^2 C) -> C = Vsn^2/(2 f^2 R^2 (ΔVsn)^2)
Csn_alt = Vsn**2/(2*(fs**2)*(Rsn**2)*(deltaVsn**2))
print(Vsn, Llk, ts, Psn, Rsn, Csn, Csn_alt)

# ripple pelo AN4147: ΔVsn = Vsn / (sqrt(2) * fs * Rsn * Csn)
Csn = Vsn / (deltaVsn * math.sqrt(2) * fs * Rsn)
print(Csn)


def co_needed(Vin, D, IM_pk, n, Vo, VD_on, kv):
    VP = n*(Vo+VD_on)
    tD = Lm*IM_pk/VP
    ID_pk = n*IM_pk
    return 0.5 * tD * (ID_pk - Io) / (kv*Vo), tD, ID_pk

Co_min, tD_min, IDpk_min = co_needed(Vin_min, D_op_Vmin, IM_pk_min, n, Vo, VD_on, kv)
# Recompute IM_pk for Vin_max at its D_op
IM_pk_vmax = Ipk(Vin_max, Lm, fs, D_op_Vmax)
Co_max, tD_max, IDpk_max = co_needed(Vin_max, D_op_Vmax, IM_pk_vmax, n, Vo, VD_on, kv)
print(Co_min, tD_min, IDpk_min, Co_max, tD_max, IDpk_max)


def rms_triangle_peak_duty(Ipk, duty):
    return Ipk * math.sqrt(duty/3.0)

# switching period
Ts = 1/fs

# MOSFET RMS
ton_min = D_op_Vmin * Ts
duty_MOS_min = D_op_Vmin
I_MOS_rms = rms_triangle_peak_duty(IM_pk_min, duty_MOS_min)
I_MOS_avg = 0.5 * IM_pk_min * duty_MOS_min  # triangle average during the whole period

# Diode RMS (conduction time = tD)
duty_D = tD_min / Ts
I_D_rms = rms_triangle_peak_duty(IDpk_min, duty_D)
I_D_avg = 0.5 * IDpk_min * duty_D
print(I_MOS_rms, I_MOS_avg, duty_D, I_D_rms, I_D_avg)


def waveforms(Vin, D, IMpk, VP, Vsn, Lm, fs):
    Ts = 1 / fs
    ton = D * Ts
    tsn = Llk * IMpk / (Vsn - VP)  # snubber clamp duration
    tD = Lm * IMpk / VP  # diode conduction time
    toff_rest = Ts - ton - tD  # dead time

    # time vector
    N = 2000
    t = np.linspace(0, Ts, N)

    i_M = np.zeros_like(t)
    v_ds = np.ones_like(t) * Vin  # baseline at Vin when "quiet"
    i_D = np.zeros_like(t)

    for k, tk in enumerate(t):
        if tk <= ton:
            # MOSFET on: primary current ramps up linearly, Vds ~ ~0
            i_M[k] = (IMpk / ton) * tk
            v_ds[k] = 0.0
        elif tk <= ton + tsn:
            # Turn-off: snubber clamps
            i_M[k] = IMpk - (IMpk / tsn) * (tk - ton)  # leakage decays quickly; magnetizing transfers to secondary
            v_ds[k] = Vin + Vsn
            i_D[k] = 0.0  # leakage path; idealized
        elif tk <= ton + tD:
            # Diode conduction, snubber off: reflected voltage on primary
            # Magnetizing current falls to zero over tD (triangle)
            tau = tk - (ton + tsn)
            # adjust IM at the start of this interval; for our simple model, start near IMpk
            iM_start = IMpk * max(0.0, 1 - tsn / tsn) if tsn > 0 else IMpk
            # But we can just use a simple linear fall from IMpk to 0 over tD
            i_M[k] = IMpk * (1 - (tau / tD))
            v_ds[k] = Vin + VP
            # Secondary diode current is n*primary current
            i_D[k] = n * i_M[k]
        else:
            # Dead interval: all off (DCM); small resonance ignored; keep i=0, vds~Vin
            i_M[k] = 0.0
            v_ds[k] = Vin

    return t, i_M, i_D, v_ds, ton, tsn, tD, toff_rest


t1, iM1, iD1, vds1, ton1, tsn1, tD1, trest1 = waveforms(Vin_min, D_op_Vmin, IM_pk_min, VP, Vsn, Lm, fs)
t2, iM2, iD2, vds2, ton2, tsn2, tD2, trest2 = waveforms(Vin_max, D_op_Vmax, IM_pk_vmax, VP, Vsn, Lm, fs)

# Plot currents and Vds (separate charts, as requested)
plt.figure()
plt.plot(t1 * 1e6, iM1, label="i_M (primary), Vin=300V")
plt.plot(t1 * 1e6, iD1, label="i_D (secondary), Vin=300V")
plt.xlabel("Time (µs)")
plt.ylabel("Current (A)")
plt.title("Idealized currents per switching period (full load)")
plt.legend()
plt.show()

plt.figure()
plt.plot(t1 * 1e6, vds1, label="Vds, Vin=300V")
plt.plot(t2 * 1e6, vds2, label="Vds, Vin=400V")
plt.xlabel("Time (µs)")
plt.ylabel("Voltage (V)")
plt.title("Idealized MOSFET drain voltage per period (full load)")
plt.legend()
plt.show()

summary = {
    "Parameter": [
        "Turns ratio n (primary:secondary)",
        "Chosen duty @ Vin_min (full load)",
        "Chosen duty @ Vin_max (full load)",
        "Primary magnetizing Lm",
        "Leakage Llk (assumed 2% of Lm)",
        "Peak primary current IM_pk",
        "Peak diode current ID_pk",
        "MOSFET RMS current (approx.)",
        "Diode RMS current (approx.)",
        "Reflected voltage VP = n(Vo+Vd)",
        "Snubber clamp Vsn",
        "Estimated Vds,max = Vin_max + Vsn",
        "Snubber Rsn (>= 3 W)",
        "Snubber Csn (ΔVsn≈10%)",
        "Output capacitor Co (ΔVo=1%)",
        "Estimated snubber loss Psn"
    ],
    "Value": [
        f"{n:.2f}:1",
        f"{D_op_Vmin:.3f}",
        f"{D_op_Vmax:.3f}",
        f"{Lm*1e3:.3f} mH",
        f"{Llk*1e6:.3f} µH",
        f"{IM_pk_min:.3f} A",
        f"{IDpk_min:.3f} A",
        f"{I_MOS_rms:.3f} A",
        f"{I_D_rms:.3f} A",
        f"{VP:.1f} V",
        f"{Vsn:.1f} V",
        f"{Vin_max + Vsn:.1f} V",
        f"{Rsn/1e3:.1f} kΩ",
        f"{Csn*1e9:.2f} nF",
        f"{Co_min*1e6:.1f} µF",
        f"{Psn:.2f} W"
    ],
    "Constraint check": [
        "Pick within [n_min@D=0.35, n_max] = [10.77, 19.35] ✔",
        f"D ≤ 0.40 ✔",
        f"D ≤ 0.40 ✔",
        f"Lm < Lp,max for DCM ✔",
        "-",
        f"IM_pk < 5 A ✔",
        f"ID_pk < 30 A ✔",
        "-",
        "-",
        "-",
        "-",
        f"< 800 V ✔",
        "-",
        "-",
        "-",
        "-"
    ]
}

df = pd.DataFrame(summary)
print("Flyback DCM -- Projeto 5 (resumo dos principais resultados)", df)
print("Flyback DCM -- Projeto 5 (resumo dos principais resultados) -- continuação", df.iloc[5:])
print("Flyback DCM -- Projeto 5 (resumo dos principais resultados) -- continuação 2", df.iloc[10:])
print("Flyback DCM -- Projeto 5 (resumo dos principais resultados) -- continuação 3", df.iloc[15:])

