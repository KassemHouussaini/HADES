"""
Techno-economic layer (Paper 2): cost per functional unit from sweep rows.

Post-processing only, in the style of displaced_heat_correction.py: reads the
stored sweep quantities (per FU = 1 t dry matter, after fu_factor) and returns
costs. It does not change ADM1, the mass and energy balances or the LCA.

Every equation is set out in docs/tea_design_note.md (equation numbers below
refer to it); every cost line is in docs/tea_cost_data.csv; decisions in
docs/paper2_decision_log.md (F40 to F46).

Money: 2025 CAD unless stated. Sizes: SI unless stated.

References
[T08]  Towler G., Sinnott R. (2008) Chemical Engineering Design, 1st ed.,
       Butterworth-Heinemann. Table 6.4 (factors), 6.5 (materials), 6.6
       (purchased costs, Jan 2006 USGC, CEPCI 478.6), 6.7 (location),
       eqs. 6.13, 6.14, 6.16, 6.17; Sec. 5.6, 6.2.4, 6.4.7; Example 6.2;
       eq. 13.41; Sec. 13.4.8; Table 12.1.
[LF17] Lucian M., Fiori L. (2017) Energies 10:211, doi:10.3390/en10020211.
[MM20] Medina-Martos E. et al. (2020) J. Clean. Prod. 277:122930,
       doi:10.1016/j.jclepro.2020.122930 (Supplementary Material, Table S2).
[KH26] Khoury O., Spatari S., Posmanik R. (2026) Waste Manag. 225:115780,
       doi:10.1016/j.wasman.2026.115780 (Supporting Information, Table S6).
[BW23] Bagheri M., Wetterlund E. (2023) Waste Manag. 170:131-143,
       doi:10.1016/j.wasman.2023.08.006 (Table 3).
[BA19] Barbera E. et al. (2019) Renew. Energy 135:663-673,
       doi:10.1016/j.renene.2018.12.052 (Table 5).
[SMB12] Sanscartier D., MacLean H.L., Saville B. (2012) Environ. Sci.
       Technol. 46:1233-1242, doi:10.1021/es2016268 (SI eq. SI-9).
[IF97] IAPWS R7-97(2012), Revised Release on the IAPWS Industrial Formulation
       1997 for the Thermodynamic Properties of Water and Steam, Sec. 8,
       eqs. 29-30, Table 34 (coefficients), Table 35 (check values).
[BOC]  Bank of Canada, annual average exchange rates, 2025 column (read
       2026-12-10).
[CE]   Chemical Engineering: 2023 CEPCI annual average 797.9; 2025 average
       1.6 % above 2024 (2026-04-02). 2025 value accepted as 797.9 x 1.016
       (log F42, F44).
[HQ25] Hydro-Quebec (2025) Comparison of Electricity Prices in Major North
       American Cities, rates in effect April 1, 2025, PDF p. 19.
[JB]   Job Bank, NOC 92101 wages, reference period 2024-2025 (updated
       2026-11-18).
[YEC]  Yukon Base Rates with Riders R and J, effective April 1, 2026, rate 2160.
"""

import math

# =============================================================================
# 1. BASIS (design note Sec. 1)
# =============================================================================
# CEPCI 2025 = 797.9 x 1.016 [CE]; log F44. Dimensionless index.
CEPCI_2025 = 810.7
# Base indices of the cost lines (dimensionless).
CEPCI_TOWLER = 478.6        # Jan 2006, USGC [T08, Table 6.6 note 8]
CEPCI_MM20 = 617.0          # Feb 2019 [MM20, Table S2], as used by [KH26]
CEPCI_KH26 = 799.1          # value used by [KH26, SI eq. S1]; validation only
# Bagheri and Wetterlund 2023 give no index (2022 prices). Chemical Engineering
# 2022 average is > 797.9 + 18 (free 2023 article), so 810.7 / CEPCI_2022 is
# within 1 % of 1: assumption, factor 1.0 (design note Sec. 6).
ESCALATION_BW23 = 1.0
# Barbera et al. 2019 state no index; their installation costs (from Mezzadri
# et al., not in the library) are taken as 2018 prices (assumption: paper
# received April 2018, Italian decree of March 2018). CEPCI 2018 annual average
# 603.1 (Chemical Engineering, "2018 CEPCI annual average", chemengonline.com;
# read 2026-12-11).
CEPCI_BA19 = 603.1
# Sanscartier 2012: CAD 2009 converted with Canadian price indices by the
# authors; CEPCI 2009 not in the library: pending (cross-check only).

# Exchange rates 2025, CAD per unit [BOC].
FX = {"CAD": 1.0, "USD": 1.3978, "EUR": 1.5782}

# Location factors relative to US Gulf Coast [T08, Table 6.7, 2003 basis].
LOCATION_FACTOR = {"USGC": 1.00, "Canada": 1.00, "France": 1.13, "Germany": 1.11,
                   "Italy": 1.14, "Netherlands": 1.19, "UK": 1.02,
                   # Spain: not in Table 6.7; 1.14 as used by [MM20, Table 3]
                   # (assumption: secondary source).
                   "Spain": 1.14,
                   # Sweden: not in Table 6.7 and not stated by [BW23]:
                   # assumption 1.00 (design note Sec. 6).
                   "Sweden": 1.00}

# Annualisation: i = 7 %, n = 25 yr (Kassem, log F41; source ranges 5-10 %,
# 20-30 yr in tea_cost_data.csv).
DISCOUNT_RATE = 0.07
LIFETIME_YR = 25

# Operating hours per year: [T08, Sec. 5.6] "take the operating hours per year
# as 8000"; [LF17, Sec. 2] 8000 h/y. Unit: h/yr.
H_OP = 8000.0
HOURS_PER_YEAR = 8760.0


def escalate(cost, cepci_src, currency, location_src="USGC"):
    """Design note eq. 1: cost in 2025 CAD in Canada.
    cost x (CEPCI_2025 / cepci_src) x FX[currency] x (LF_Canada / LF_src)."""
    if cepci_src is None:
        raise ValueError("cost index of the source is pending")
    return (cost * (CEPCI_2025 / cepci_src) * FX[currency]
            * LOCATION_FACTOR["Canada"] / LOCATION_FACTOR[location_src])


def crf(i=DISCOUNT_RATE, n=LIFETIME_YR):
    """Design note eq. 2: capital recovery factor (1/yr)."""
    return i * (1.0 + i) ** n / ((1.0 + i) ** n - 1.0)


def fu_per_hour(cap_t_dm_per_day):
    """Design note eq. 4: FU processed per operating hour on the HTC line,
    cap x 365 / H_OP (FU/h). The plant receives cap x 365 t DM/yr."""
    return cap_t_dm_per_day * 365.0 / H_OP


# Plant capacity scenarios, t DM/day (tea_phase1.md Sec. 4; log F41-F46).
CAPACITY = {
    "sewage_sludge": {"small": 8.8, "medium": 25.0, "large": 260.0},
    "food_waste": {"small": 3.3, "medium": 21.9, "large": 63.0},
    "ofmsw": {"small": 4.4, "medium": 29.6, "large": 85.0},
    "dairy_manure": {"small": 3.8, "medium": 10.2, "large": 25.4},
}

# =============================================================================
# 2. CAPITAL ROLL-UP (design note Sec. 2) [T08, Sec. 6.3]
# =============================================================================
# Table 6.4 [T08], installation factors (fraction of purchased cost Ce).
FACTORS = {
    "fluids":        dict(fer=0.3, fp=0.8, fi=0.3, fel=0.2, fc=0.3, fs=0.2, fl=0.1, OS=0.3, DE=0.3, X=0.1),
    "fluids_solids": dict(fer=0.5, fp=0.6, fi=0.3, fel=0.2, fc=0.3, fs=0.2, fl=0.1, OS=0.4, DE=0.25, X=0.1),
    "solids":        dict(fer=0.6, fp=0.2, fi=0.2, fel=0.15, fc=0.2, fs=0.1, fl=0.05, OS=0.4, DE=0.2, X=0.1),
}
DEFAULT_COLUMN = "fluids_solids"   # accepted, log F41 (assumption 4)
# Materials factor 304 stainless [T08, Table 6.5].
FM_SS304 = 1.3


def isbl_factor(fm=1.0, priced_in_alloy=False, column=DEFAULT_COLUMN):
    """ISBL / Ce. Carbon steel price: eq. 6.13 [T08], (1 + fp) fm + sum(others).
    Price already in the alloy: eq. 6.14 [T08], (1 + fp) + sum(others) / fm."""
    f = FACTORS[column]
    others = f["fer"] + f["fel"] + f["fi"] + f["fc"] + f["fs"] + f["fl"]
    if priced_in_alloy:
        return (1.0 + f["fp"]) + others / fm
    return (1.0 + f["fp"]) * fm + others


def fci_factor(column=DEFAULT_COLUMN):
    """FCI / ISBL = (1 + OS)(1 + DE + X) [T08, Table 6.4]; design note eq. 7."""
    f = FACTORS[column]
    return (1.0 + f["OS"]) * (1.0 + f["DE"] + f["X"])


# =============================================================================
# 3. HTC REACTOR: 304 stainless vertical pressure vessel (design note Sec. 3)
# =============================================================================
# IAPWS-IF97 Region 4, Table 34 [IF97]: coefficients n1..n10 (dimensionless).
_IF97_N = (0.11670521452767e4, -0.72421316703206e6, -0.17073846940092e2,
           0.12020824702470e5, -0.32325550322333e7, 0.14915108613530e2,
           -0.48232657361591e4, 0.40511340542057e6, -0.23855557567849,
           0.65017534844798e3)


def p_sat_MPa(T_C):
    """Saturation pressure of water, MPa, IAPWS-IF97 eqs. 29b and 30 [IF97].
    Valid 273.15 K <= T <= 647.096 K. Check (Table 35): 500 K -> 2.63889776 MPa."""
    n = _IF97_N
    T = T_C + 273.15
    if not 273.15 <= T <= 647.096:
        raise ValueError(f"T={T_C} C outside the IF97 saturation range")
    th = T + n[8] / (T - n[9])                      # eq. 29b, T* = 1 K
    A = th * th + n[0] * th + n[1]
    B = n[2] * th * th + n[3] * th + n[4]
    C = n[5] * th * th + n[6] * th + n[7]
    return (2.0 * C / (-B + math.sqrt(B * B - 4.0 * A * C))) ** 4   # p* = 1 MPa


# Slurry density 920 kg/m3 and fill 0.75 [LF17, Sec. 3.6]; accepted, log F41.
RHO_SLURRY = 920.0
FILL = 0.75
# Design pressure rule (p_sat + 10 bar) x 1.5 [LF17, Sec. 3.6: (23 + 10) x 1.5
# bar at 220 C]. Gas margin in MPa, safety factor dimensionless.
P_GAS_MARGIN_MPA = 1.0
P_SAFETY = 1.5
# Maximum allowable stress 304 stainless at 260 C: 89 N/mm2 [T08, Example 6.2,
# from Table 13.2]; weld efficiency 1.0 (fully radiographed) [T08, Example 6.2].
S_SS304_MPA = 89.0
WELD_E = 1.0
# Corrosion allowance 2 mm, included in the minimum thickness values of
# [T08, Sec. 13.4.8]. Unit: m.
CORROSION_ALLOWANCE_M = 0.002
# Density of 304 stainless 8,000 kg/m3 [T08, Example 6.2, from Table 7.2].
RHO_SS = 8000.0
# Geometry L = 2 D [T08, Example 6.2]; accepted, log F46 (assumption).
L_OVER_D = 2.0
# Purchased cost of a 304 stainless pressure vessel by shell mass, USD Jan 2006
# [T08, Table 6.6, p. 320]: Ce = a + b M^0.6; vertical 304 ss valid 90 to
# 124,200 kg; horizontal 304 ss 170 to 114,000 kg (used by Example 6.2, for
# validation).
VESSEL_304 = {"vertical": (-10000.0, 600.0, 0.6, 90.0, 124200.0),
              "horizontal": (-15000.0, 560.0, 0.6, 170.0, 114000.0)}
# Above D = 4 m the thin-wall rule stops being reliable (Turton et al. 2018,
# Sec. A.2.1, D 0.3 to 4.0 m); the reactor is split into identical vessels
# (log F46). Unit: m.
D_MAX_M = 4.0


def min_thickness_m(D_m):
    """Minimum practical wall thickness incl. 2 mm corrosion allowance
    [T08, Sec. 13.4.8]: D <= 1 m: 5 mm; 1-2: 7; 2-2.5: 9; 2.5-3: 10; 3-3.5: 12.
    Above 3.5 m the table stops: 12 mm kept (assumption)."""
    for d_max, t in ((1.0, 5.0), (2.0, 7.0), (2.5, 9.0), (3.0, 10.0)):
        if D_m <= d_max:
            return t / 1000.0
    return 12.0 / 1000.0


def wall_thickness_m(P_MPa, D_m, S_MPa=S_SS304_MPA, E=WELD_E, c_a=CORROSION_ALLOWANCE_M):
    """Design note eq. 11: ASME VIII Div. 1 UG-27 [T08, eq. 13.41],
    t = P D / (2 S E - 1.2 P) + c_a, not below the minimum practical thickness."""
    t = P_MPa * D_m / (2.0 * S_MPa * E - 1.2 * P_MPa)
    return max(t + c_a, min_thickness_m(D_m))


def shell_mass_kg(D_m, L_m, t_m, rho=RHO_SS):
    """Design note eq. 12 [T08, Example 6.2]: pi D L t rho (shell only)."""
    return math.pi * D_m * L_m * t_m * rho


def vessel_cost_usd2006(M_kg, orientation="vertical"):
    """Design note eq. 13 [T08, Table 6.6]: 304 stainless pressure vessel,
    USD Jan 2006 USGC. Returns (cost, in_range)."""
    a, b, n, lo, hi = VESSEL_304[orientation]
    return a + b * M_kg ** n, lo <= M_kg <= hi


def design_pressure_MPa(T_C):
    """Design note eq. 10 [LF17]: 1.5 x (p_sat(T) + 10 bar), MPa (gauge, as
    in the source)."""
    return P_SAFETY * (p_sat_MPa(T_C) + P_GAS_MARGIN_MPA)


def htc_reactor(m_slurry_kg_per_FU, fu_h, RT_min, T_C, l_over_d=L_OVER_D):
    """Design note eqs. 8 to 13 and 6. Returns sizes, purchased cost (USD 2006)
    and ISBL (2025 CAD). m_slurry per FU (kg), fu_h FU/h, RT min, T in C."""
    V_tot = m_slurry_kg_per_FU * fu_h * (RT_min / 60.0) / (RHO_SLURRY * FILL)   # m3
    P = design_pressure_MPa(T_C)
    n = 1
    while True:
        V = V_tot / n
        D = (4.0 * V / (math.pi * l_over_d)) ** (1.0 / 3.0)                      # eq. 9
        t = wall_thickness_m(P, D)
        M = shell_mass_kg(D, l_over_d * D, t)
        hi = VESSEL_304["vertical"][4]
        if (M <= hi and D <= D_MAX_M) or n > 200:
            break
        n += 1
    ce, in_range = vessel_cost_usd2006(M, "vertical")
    ce_total = n * ce
    isbl = escalate(ce_total, CEPCI_TOWLER, "USD") * isbl_factor(FM_SS304, priced_in_alloy=True)
    return dict(V_R_m3=V_tot, n_vessels=n, D_m=D, t_w_m=t, M_shell_kg=M, P_design_MPa=P,
                Ce_usd2006=ce_total, in_range=in_range, isbl_cad=isbl)


# =============================================================================
# 4. HTC HEAT EXCHANGERS (design note Sec. 4)
# =============================================================================
# cp of the slurry 4.18 kJ/kg/K (heat_integration.CP_KJ_PER_KG_K).
CP_KJ = 4.18
# U for slurry exchangers 800 W/m2/K: lower end of water-water shell and tube
# 800-1500 [T08, Table 12.1]; assumption accepted (log F46), range 300-1500.
U_HX = 800.0
# Cooling water 15 -> 25 C for the product cooler E2: assumption (log F46).
CW_IN_C, CW_OUT_C = 15.0, 25.0
# U-tube shell and tube, carbon steel, USD Jan 2006 [T08, Table 6.6]:
# Ce = 10,000 + 88 A, A in m2, valid 10 to 1,000 m2.
HX_A, HX_B, HX_N, HX_AMIN, HX_AMAX = 10000.0, 88.0, 1.0, 10.0, 1000.0


def recuperator_area_m2(eps, m_dot_kg_s, U=U_HX):
    """Design note eqs. 14-15: balanced counter-current exchanger,
    NTU = eps / (1 - eps); A = NTU m cp / U."""
    ntu = eps / (1.0 - eps)
    return ntu * m_dot_kg_s * CP_KJ * 1000.0 / U


def cooler_area_m2(Q_kW, T_hot_in, T_hot_out, U=U_HX, t_cw_in=CW_IN_C, t_cw_out=CW_OUT_C):
    """Design note eq. 16: A = Q / (U dT_lm), counter-current against
    cooling water. Zero duty -> zero area."""
    if Q_kW <= 0:
        return 0.0
    d1, d2 = T_hot_in - t_cw_out, T_hot_out - t_cw_in
    dtlm = d1 if abs(d1 - d2) < 1e-9 else (d1 - d2) / math.log(d1 / d2)
    return Q_kW * 1000.0 / (U * dtlm)


def hx_isbl_cad(A_m2):
    """Design note eq. 17 and eq. 5 (304 on the slurry side, fm 1.3).
    Below 10 m2 the correlation is extrapolated (flag returned)."""
    if A_m2 <= 0:
        return 0.0, True
    ce = HX_A + HX_B * A_m2 ** HX_N
    return (escalate(ce, CEPCI_TOWLER, "USD") * isbl_factor(FM_SS304, priced_in_alloy=False),
            HX_AMIN <= A_m2 <= HX_AMAX)


# =============================================================================
# 5-7. FILTER PRESS, DRYER, BOILER (design note Sec. 5-7)
# =============================================================================
# Filter press: 183,161 EUR at 1,301.73 t dry solids/yr, EUR 2019 (CEPCI 617.0),
# Spain [MM20, Table S2]; exponent 0.6 as [KH26, Table S6].
FP_C0, FP_S0, FP_N = 183161.0, 1301.73, 0.6


def filter_press_isbl_cad(solids_t_per_yr):
    """Design note eqs. 18-19, installed by eq. 5 with fm = 1."""
    ce = FP_C0 * (solids_t_per_yr / FP_S0) ** FP_N
    return escalate(ce, CEPCI_MM20, "EUR", "Spain") * isbl_factor(1.0)


# Belt dryer module 3.0 M EUR per 2.9 t/h dewatered sludge, 2022, installed
# vendor price [BW23, Table 3]; below one module Williams 0.6 (log F46).
DRYER_C0, DRYER_Q0 = 3.0e6, 2.9


def belt_dryer_isbl_cad(feed_t_per_h):
    """Design note eq. 21. Installed price: not multiplied by eq. 5."""
    if feed_t_per_h <= 0:
        return 0.0
    if feed_t_per_h < DRYER_Q0:
        c = DRYER_C0 * (feed_t_per_h / DRYER_Q0) ** 0.6
    else:
        c = DRYER_C0 * feed_t_per_h / DRYER_Q0
    return c * ESCALATION_BW23 * FX["EUR"] * LOCATION_FACTOR["Canada"] / LOCATION_FACTOR["Sweden"]


# Hydrochar boiler: proxy [T08, Table 6.6] cylindrical fired heater,
# Ce = 53,000 + 69,000 Q^0.8, Q in MW duty (valid 0.2 to 60 MW), carbon
# steel, USD Jan 2006 (design note Sec. 7.1; Khoury/Kubis line pending its
# currency).
FURN_A, FURN_B, FURN_N = 53000.0, 69000.0, 0.8


def boiler_isbl_cad(duty_kW):
    """Fired-heater proxy for the hydrochar boiler, eq. 5 with fm = 1."""
    if duty_kW <= 0:
        return 0.0
    ce = FURN_A + FURN_B * (duty_kW / 1000.0) ** FURN_N
    return escalate(ce, CEPCI_TOWLER, "USD") * isbl_factor(1.0)


# --- Hydrochar boiler efficiency (log F50) ----------------------------------
# MJ_hydrochar is heat DELIVERED (hydrochar_enduse): the LCA boiler is the
# ecoinvent "heat production, at hard coal industrial furnace 1-10MW", 0.04325
# kg coal per MJ heat, HHV 30.42 MJ/kg, so 1 / (0.04325 x 30.42) = 0.760 on a
# gross basis (hydrochar_enduse.py, header). Fuel input = MJ_hydrochar / 0.760.
ETA_HC_BOILER = 1.0 / (0.04325 * (28.9 / 0.95))


def hydrochar_fuel_MJ(row):
    """Hydrochar fuel input per FU (MJ, gross)."""
    return float(row["MJ_hydrochar"]) / ETA_HC_BOILER


# --- 7.2 Flue gas treatment (log F49) ----------------------------------------
# Removed masses per FU are those of the LCA (hydrochar_enduse: uncontrolled
# minus emitted at the limit values): enduse_NOx_removed_kg,
# enduse_SO2_removed_kg, enduse_PM_removed_kg.
#
# NOx: SNCR (urea), US EPA Air Pollution Control Cost Manual, 7th ed., Sec. 4
# Ch. 1 (rev. 2019-04-25), industrial coal-fired boilers, eqs. 1.31-1.34, 2016
# USD, valid >= 250 MMBtu/h. No small-boiler source found (search 2026-12-11):
# extended down to 0.3-35 MMBtu/h as Kassem decided (log F49), flagged.
#   TCI = 1.3 (SNCR + APH + BOP)
#   SNCR = 220,000 (0.1 Q_B HRF)^0.42 CoalF BTF ELEVF RF
#   APH  = 0 (AHF = 0: only bituminous coal with SO2 >= 3 lb/MMBtu)
#   BOP  = 320,000 (0.1 Q_B)^0.33 (NOx removed, lb/h)^0.12 BTF RF
# Q_B in MMBtu/h. HRF = 1 (industrial boiler, NPHR 10), CoalF = 1, BTF = 1,
# ELEVF = 1, RF = 0.84 (new construction) [EPA SNCR, eqs. 1.6, 1.22-1.23, p. 1-41].
# TCI is a total capital investment: used as FCI, not multiplied by eq. 5-7.
CEPCI_2016 = 541.7          # 2016 annual average (as tabulated by Saba et al. 2019, Table 3)
EPA_RF_NEW = 0.84
MJ_PER_MMBTU = 1055.056
LB_PER_KG = 2.204623
# Urea use, EPA SNCR eq. 1.17 (valid 0-50 % NOx reduction):
#   NSR = [(2 NOx_in + 0.7) / NOx_in] eta, NOx_in in lb/MMBtu;
# eq. 1.18: m_urea = NOx_in Q_B NSR M_urea / (M_NO2 SR_T), M 60.06 / 46.01, SR_T 2.
# Urea price: 50 % solution 1.66 USD/gal (2016, the chapter's worked example; page
# not recorded); density 71.0
# lb/ft3 (eq. 1.20) -> 9.49 lb solution/gal -> 0.350 USD/lb urea = 0.771 USD/kg
# urea (2016; not escalated). Maintenance 1.5 % of TCI (eq. 1.39).
UREA_USD_PER_KG_2016 = 1.66 / (71.0 / 7.4805 * 0.5 / LB_PER_KG)
EPA_SNCR_MAINT = 0.015


def sncr_tci_cad(Q_B_mmbtu_h, nox_removed_lb_h):
    """SNCR total capital investment, 2025 CAD (EPA eqs. 1.31-1.34, extended)."""
    if Q_B_mmbtu_h <= 0 or nox_removed_lb_h <= 0:
        return 0.0
    sncr = 220000.0 * (0.1 * Q_B_mmbtu_h) ** 0.42 * EPA_RF_NEW
    bop = 320000.0 * (0.1 * Q_B_mmbtu_h) ** 0.33 * nox_removed_lb_h ** 0.12 * EPA_RF_NEW
    return escalate(1.3 * (sncr + bop), CEPCI_2016, "USD")


def urea_kg_per_FU(nox_uncontrolled_kg, nox_removed_kg, fuel_MJ):
    """Urea per FU (kg), EPA SNCR eqs. 1.17-1.18; returns (kg, eta_in_range)."""
    if nox_removed_kg <= 0 or fuel_MJ <= 0:
        return 0.0, True
    eta = nox_removed_kg / nox_uncontrolled_kg
    nox_in = nox_uncontrolled_kg * LB_PER_KG / (fuel_MJ / MJ_PER_MMBTU)    # lb/MMBtu
    nsr = (2.0 * nox_in + 0.7) / nox_in * eta
    return nox_uncontrolled_kg * nsr * 60.06 / (46.01 * 2.0), eta <= 0.5


# PM: fabric filter, IIASA RAINS-PM cost table (Klimont Z. et al. 2002,
# Modellierung von Feinstaubemissionen in Europa, UBA-FB 299 43 249, Table 4.1,
# eq. 4.1), 1995 EUR: I = (ci_f + ci_v / bs) v (1 + r), ci_f EUR/kWth, ci_v kEUR,
# bs boiler size MWth. 0-5 MWth: 21.5 / 0; 5-50 MWth: 11.0 / 52.3; > 50:
# 7.9 / 212.1. Fixed O&M 1 % of investment; electricity 0.20 kWh/GJ fuel.
# v = 1 (flue gas volume equal to hard coal; assumption), r = 0 (new plant).
# CEPCI 1995 = 381.1 (Chemical Engineering, CEPCI table 2002). Location:
# Germany 1.11 (data of Rentz et al. 1996 for Germany; assumption).
CEPCI_1995 = 381.1
FF_COEF = ((5.0, 21.5, 0.0), (50.0, 11.0, 52.3), (float("inf"), 7.9, 212.1))
FF_OM = 0.01
FF_KWH_PER_GJ = 0.20


def fabric_filter_cad(fuel_kWth):
    """Fabric filter investment, 2025 CAD (RAINS eq. 4.1), used as FCI."""
    if fuel_kWth <= 0:
        return 0.0
    bs = fuel_kWth / 1000.0
    for bs_max, ci_f, ci_v in FF_COEF:
        if bs <= bs_max:
            return escalate((ci_f + ci_v / bs) * fuel_kWth, CEPCI_1995, "EUR", "Germany")
    return 0.0


# SO2: no capital source for small dry sorbent injection (EPA does not cover
# DSI; log F49); the sorbent shares the fabric filter. Reagent only: Ca(OH)2 at
# Ca/S = 1.03 (EPA Scrubbers chapter, wet FGD basis, eq. 1.9; lower bound for
# dry injection, assumption) and 140 EUR/t (Bagheri and Wetterlund 2023,
# Table 3, 2022).
CA_S_RATIO = 1.03
LIME_EUR_PER_T = 140.0


def lime_kg_per_FU(so2_removed_kg):
    """Ca(OH)2 per FU (kg) = SO2 removed x 74.09/64.07 x Ca/S."""
    return max(0.0, so2_removed_kg) * 74.09 / 64.07 * CA_S_RATIO


def flue_gas_treatment(row, cap_t_dm_per_day):
    """FCI (2025 CAD) and reagent cost per FU (2025 CAD) of SNCR, fabric filter
    and sorbent. Fuel input = MJ_hydrochar / ETA_HC_BOILER (log F50)."""
    fu_h = fu_per_hour(cap_t_dm_per_day)
    fuel_MJ = hydrochar_fuel_MJ(row)
    Q_B = fuel_MJ * fu_h / MJ_PER_MMBTU
    nox_rem = float(row.get("enduse_NOx_removed_kg") or 0.0)
    nox_unc = nox_rem + float(row.get("enduse_NOx_comb_kg") or 0.0)
    so2_rem = float(row.get("enduse_SO2_removed_kg") or 0.0)
    sncr = sncr_tci_cad(Q_B, nox_rem * fu_h * LB_PER_KG)
    ff = fabric_filter_cad(fuel_MJ * fu_h / 3.6)
    urea, ok = urea_kg_per_FU(nox_unc, nox_rem, fuel_MJ)
    reagent = (urea * UREA_USD_PER_KG_2016 * FX["USD"]
               + lime_kg_per_FU(so2_rem) / 1000.0 * LIME_EUR_PER_T * FX["EUR"])
    fixed_om = EPA_SNCR_MAINT * sncr + FF_OM * ff
    elec_kWh = FF_KWH_PER_GJ * fuel_MJ / 1000.0
    return dict(FCI_sncr=sncr, FCI_fabric_filter=ff, reagent_cad_per_FU=reagent,
                fixed_om_cad_per_yr=fixed_om, elec_kWh_per_FU=elec_kWh,
                urea_kg=urea, Q_B_MMBtu_h=Q_B,
                flags=("" if ok else "SNCR reduction > 50 % (eq. 1.17 range); ")
                + ("SNCR below EPA range (250 MMBtu/h); " if 0 < Q_B < 250 else ""))


# =============================================================================
# 8. ANAEROBIC DIGESTION (design note Sec. 8)
# =============================================================================
# Slurry density in the digester 1,020 kg/m3 (ADM1.translate_feedstock_to_adm1,
# V_feed = m_slurry / (1.02 x 1000)).
RHO_AD = 1020.0
# Digester tank: 241,283 EUR at 2,446.7 m3, EUR 2019 (CEPCI 617.0), Spain,
# vendor (Assentoft Silo) [MM20, Table S2]; exponent 0.6, range 0.5-0.85
# (log F41, F42).
AD_C0, AD_V0, AD_N = 241283.0, 2446.7, 0.6


def digester_volume_m3(cap_t_dm_per_day, v_in_m3_per_FU, HRT_d):
    """Design note eqs. 25-26: working volume = cap x v_in x HRT."""
    return cap_t_dm_per_day * v_in_m3_per_FU * HRT_d


def digester_isbl_cad(V_m3, n=AD_N):
    """Design note eq. 27, installed by eq. 5 with fm = 1."""
    ce = AD_C0 * (V_m3 / AD_V0) ** n
    return escalate(ce, CEPCI_MM20, "EUR", "Spain") * isbl_factor(1.0)


def sanscartier_plant_cad2009(slurry_m3_per_day):
    """Design note eq. 28 [SMB12, SI eq. SI-9]: whole AD plant with
    pretreatment, CHP and grid connection, CAD 2009. Cross-check only."""
    return 706000.0 * slurry_m3_per_day ** 0.6


# Digestate dewatering (B): continuous scroll solid-bowl (decanter) centrifuge,
# Cp = 68,040 S^0.50, S = solids (US short tons/h), 2 to 40, f.o.b., 304
# stainless, CE 567 [Seider W.D. et al. (2017) Product and Process Design
# Principles, 4th ed., Wiley, Table 16.32, p. 484]. Below 2 ton/h the cost of
# the smallest machine in the range (S = 2) is kept (assumption, log F49): the
# US EPA (2000) fact sheet EPA 832-F-00-053 prices a 42.5 kg DS/h unit at about
# 215,000 USD, far above the extrapolated correlation, so small units do not
# get cheaper as S^0.5.
CEPCI_SEIDER = 567.0
CF_A, CF_N, CF_SMIN, CF_SMAX = 68040.0, 0.5, 2.0, 40.0
SHORT_TON_KG = 907.18474


def centrifuge_isbl_cad(dry_solids_kg_per_h):
    """Decanter for B's digestate; priced in 304 stainless, installed by eq. 6.14
    (fm 1.3). Returns (ISBL 2025 CAD, in_range)."""
    if dry_solids_kg_per_h <= 0:
        return 0.0, True
    S = dry_solids_kg_per_h / SHORT_TON_KG
    ce = CF_A * max(S, CF_SMIN) ** CF_N
    return (escalate(ce, CEPCI_SEIDER, "USD") * isbl_factor(FM_SS304, priced_in_alloy=True),
            CF_SMIN <= S <= CF_SMAX)


# Upgrading: PSA installation cost 723,517 EUR at 500 Nm3/h raw biogas, 2018,
# Italy [BA19, Table 5]; exponent 0.6 generic; treated as ISBL (log F46).
# [BA19] Sec. 3.1: IC = construction and installation costs; FCI = 2.36 IC /
# 1.30 = 1.82 IC (Douglas), close to FCI = 1.89 ISBL here, so IC ~ ISBL.
UP_C0, UP_G0, UP_N = 723517.0, 500.0, 0.6


def upgrading_isbl_cad(G_nm3_per_h):
    """Design note eqs. 29-30 (2025 CAD, ISBL)."""
    ce = UP_C0 * (G_nm3_per_h / UP_G0) ** UP_N
    return escalate(ce, CEPCI_BA19, "EUR", "Italy")


# =============================================================================
# 9. OPERATING COSTS (design note Sec. 9)
# =============================================================================
# Maintenance 5 % of FCI per yr (Kassem, log F41).
MAINT_FRAC_FCI = 0.05
# Property taxes and insurance 1.5 % of ISBL per yr: middle of 1-2 % [T08,
# Sec. 6.2.4]; log F46.
TAX_INS_FRAC_ISBL = 0.015
# Supervision 25 % of labour; direct salary overhead 40-60 % of labour plus
# supervision, 50 % used [T08, Sec. 6.2.4]; plant overhead 65 % of total labour
# plus maintenance [T08, Sec. 6.2.4]; log F46.
SUPERVISION = 0.25
DIRECT_OVERHEAD = 0.50
PLANT_OVERHEAD = 0.65
# Shift positions: 3 for A and B [T08, Sec. 6.4.7 "at least three"]; one
# position = 4.8 operators = 8,760 h/yr of wages [T08, Sec. 6.4.7]; log F46.
N_SHIFT_POSITIONS = 3
# Median hourly wage, CAD/h, NOC 92101 [JB].
WAGE_CAD_H = {"CA": 38.25, "NL": 35.71, "PE": 33.16, "NS": 32.23, "NB": 31.55,
              "QC": 35.04, "ON": 39.60, "MB": 31.55, "SK": 31.67, "AB": 41.00,
              "BC": 36.80, "YT": 37.47}
# Electricity, CAD/kWh excl. taxes: 2,500 kW, 65 % load factor [HQ25, PDF
# p. 19]; YT: rate 2160 incl. riders at 65 % load factor (2026 basis) [YEC].
ELEC_CAD_KWH = {"QC": 0.0825, "ON": 0.1620, "AB": 0.0882, "MB": 0.0668,
                "SK": 0.1110, "BC": 0.0906, "NS": 0.1551, "NB": 0.1539,
                "PE": 0.1677, "NL": 0.1159, "YT": 0.3094}
# Natural gas, all-in 2025 price for ~1,000,000 m3/yr, CAD/GJ, computed from
# each utility's printed rates (tea_cost_data.csv, log F45, F48): ON Enbridge
# Rate 6; QC Energir D1 incl. cap-and-trade charge; BC FortisBC Rate 3; AB ATCO
# High Use + default supply price (proxy); SK SaskEnergy Small Industrial; MB
# Centra High Volume Firm; NB Liberty Contract General Service; NS Eastward
# General Service without the federal charge (zero from April 2025). Federal
# fuel charge Jan-Mar 2025 and sales taxes excluded.
GAS_CAD_GJ = {"ON": 6.32, "QC": 11.86, "BC": 8.52, "AB": 2.46, "SK": 4.47,
              "MB": 3.61, "NB": 15.52, "NS": 17.01}
# NL, PE, YT have no gas network. The LCA still burns natural gas there (NG
# boiler, and natural gas in the ATL and BC_TER heat mixes), so the cost uses
# the gas price of the same NRCan region as the heat mix (hydrochar_enduse.
# PROVINCE_TO_HEAT_MIX_REGION): NL, PE = mean of NS and NB (ATL); YT = BC
# (BC_TER). Assumption, flagged (log F54): a plant there would burn oil or
# propane, dearer per GJ (EIA proxies 22.4 and 11.4 CAD/GJ, F52).
GAS_BORROWED = {"NL": ("NS", "NB"), "PE": ("NS", "NB"), "YT": ("BC",)}
for _p, _src in GAS_BORROWED.items():
    GAS_CAD_GJ[_p] = sum(GAS_CAD_GJ[k] for k in _src) / len(_src)
# Biomethane: LHV 35.8 MJ/Nm3 (system_builder.LHV_biomethane); RNG price
# 36.34 CAD/GJ = BC regulated maximum FY 2025/26 (upper bound; tea_cost_data).
LHV_CH4_GJ_PER_M3 = 0.0358
RNG_CAD_PER_GJ = 36.34


def labour_cad_per_yr(province, n_pos=N_SHIFT_POSITIONS):
    """Design note eq. 33."""
    return n_pos * HOURS_PER_YEAR * WAGE_CAD_H[province] * (1 + SUPERVISION) * (1 + DIRECT_OVERHEAD)


def fixed_costs_cad_per_yr(isbl, province, n_pos=N_SHIFT_POSITIONS, overhead=True):
    """Design note eqs. 33 to 36. Returns dict of annual fixed costs (CAD/yr)."""
    fci = isbl * fci_factor()
    lab = labour_cad_per_yr(province, n_pos)
    maint = MAINT_FRAC_FCI * fci
    tax = TAX_INS_FRAC_ISBL * isbl
    ovh = PLANT_OVERHEAD * (lab + maint) if overhead else 0.0
    return dict(FCI=fci, capital_charge=crf() * fci, labour=lab, maintenance=maint,
                tax_insurance=tax, overhead=ovh)


def annual_capital_per_FU(isbl, cap_t_dm_per_day):
    """Capital charge + maintenance + taxes/insurance + the maintenance part of
    plant overhead, per FU (CAD/t DM). Labour is per plant and identical for A
    and B (log F46), so it is reported separately."""
    fci = isbl * fci_factor()
    per_yr = (crf() * fci + MAINT_FRAC_FCI * fci * (1 + PLANT_OVERHEAD)
              + TAX_INS_FRAC_ISBL * isbl)
    return per_yr / (cap_t_dm_per_day * 365.0)


# =============================================================================
# ROW-LEVEL SIZING (main_v5 rows and next runs)
# =============================================================================
def htc_slurry_kg_per_FU(row):
    """Slurry entering the HTC reactor per FU (kg). Next runs: stored
    `m_feedstock_effective`. main_v5: A, m_wet x max(1, (1-WC)/(1-W))
    (system_builder step 2); B, HC_dry_mass_kg / (Y_char/100) / (1 - W)
    (digestate dewatered or diluted to W). tea_phase1.md Sec. 3."""
    v = row.get("m_feedstock_effective")
    if v not in (None, "") and not (isinstance(v, float) and math.isnan(v)):
        return float(v)
    W = float(row["W"])
    if row["pathway"] == "A":
        m_wet = float(row["m_wet_per_FU"])
        WC = 1.0 - float(row["m_dry_per_FU"]) / m_wet
        return m_wet * max(1.0, (1.0 - WC) / (1.0 - W))
    m_dry_htc = float(row["HC_dry_mass_kg"]) / (float(row["Y_char"]) / 100.0)
    return m_dry_htc / (1.0 - W)


def htc_side_isbl(row, cap_t_dm_per_day, U=U_HX):
    """ISBL (2025 CAD) of the HTC side: reactor, recuperator E1, product cooler
    E2, filter press, belt dryer, boiler (fired-heater proxy). Flue gas
    treatment and ash: pending (design note Sec. 7.2-7.3), not included."""
    fu_h = fu_per_hour(cap_t_dm_per_day)
    m_s = htc_slurry_kg_per_FU(row)
    T = float(row["T"])
    R = htc_reactor(m_s, fu_h, float(row["RT"]), T)
    eps = float(row.get("x_eps_HR") or 0.55)
    m_dot = m_s * fu_h / 3600.0
    A1 = recuperator_area_m2(eps, m_dot, U)
    # E2: product (~ feed mass) from T_prod1 to T_SEP_C.
    t_feed = float(row["T_feed_HTC_C"]) if row.get("T_feed_HTC_C") not in (None, "") else 10.0
    t_prod1 = T - eps * (T - t_feed)
    t_sep = float(row.get("x_T_SEP_C") or 70.0)
    Q2_kW = m_dot * CP_KJ * max(0.0, t_prod1 - t_sep)
    A2 = cooler_area_m2(Q2_kW, t_prod1, min(t_prod1, t_sep), U)
    hx1, ok1 = hx_isbl_cad(A1)
    hx2, ok2 = hx_isbl_cad(A2)
    solids_t_yr = float(row["HC_dry_mass_kg"]) * cap_t_dm_per_day * 365.0 / 1000.0
    fp = filter_press_isbl_cad(solids_t_yr)
    # Dryer feed: dry hydrochar + water evaporated (heat / specific heat).
    sec = float(row.get("x_DRYER_SEC_TH_MJ_PER_KG") or 3.6)
    water = float(row.get("heat_demand_dryer_MJ") or 0.0) / sec
    wet = float(row.get("HC_wet_yield") or (float(row["HC_dry_mass_kg"]) + water))
    dryer = belt_dryer_isbl_cad(wet * fu_h / 1000.0)
    boiler = boiler_isbl_cad(float(row["MJ_hydrochar"]) * fu_h / 3.6)
    return dict(reactor=R["isbl_cad"], E1=hx1, E2=hx2, filter_press=fp, dryer=dryer,
                boiler=boiler, V_R_m3=R["V_R_m3"], t_w_mm=R["t_w_m"] * 1000.0,
                n_vessels=R["n_vessels"], A_E1_m2=A1, A_E2_m2=A2,
                flags=("" if ok1 else "E1 area outside 10-1000 m2; ")
                + ("" if ok2 or A2 == 0 else "E2 area outside 10-1000 m2; ")
                + ("" if R["in_range"] else "vessel mass outside range; "))


def digester_B_isbl(row, cap_t_dm_per_day, n=AD_N):
    """ISBL of B's digester. v_in from `adm1_V_feed_m3` (next runs) or
    max(m_wet, m_dry / 0.10) / 1,020 (main_v5, design note eq. 25)."""
    v = row.get("adm1_V_feed_m3")
    if v not in (None, ""):
        v_in = float(v)
    else:
        v_in = max(float(row["m_wet_per_FU"]), float(row["m_dry_per_FU"]) / 0.10) / RHO_AD
    V = digester_volume_m3(cap_t_dm_per_day, v_in, float(row["HRT"]))
    return dict(V_AD_m3=V, digester=digester_isbl_cad(V, n))


def dewatering_B_isbl(row, cap_t_dm_per_day):
    """ISBL of B's digestate centrifuge. Dry solids into the centrifuge per FU =
    digestate dry matter fed to HTC = HC_dry_mass_kg / (Y_char/100); runs on
    the HTC line hours (FU_h)."""
    dm = float(row["HC_dry_mass_kg"]) / (float(row["Y_char"]) / 100.0)
    c, ok = centrifuge_isbl_cad(dm * fu_per_hour(cap_t_dm_per_day))
    return dict(centrifuge=c, centrifuge_in_range=ok)


# =============================================================================
# ENERGY, WATER AND REVENUES PER FU (design note Sec. 9.1; log F50)
# =============================================================================
# Natural gas boiler of the LCA (sweep_engine.NG_BOILER, "heat production,
# natural gas, at boiler condensing modulating >100kW", CA-QC, ecoinvent 3.12):
# 0.0272331 m3 natural gas per MJ heat; ecoinvent natural gas (CA) gross heating
# value 40.0 MJ/m3 (net 36.0; Meili et al. 2022). Gas billed on gross GJ, so
# gas per MJ of heat = 0.0272331 x 40.0 / 1000 GJ = 1.0893e-3 GJ.
NG_M3_PER_MJ_HEAT = 0.0272331154684096
NG_HHV_MJ_PER_M3 = 40.0
GJ_GAS_PER_MJ_HEAT = NG_M3_PER_MJ_HEAT * NG_HHV_MJ_PER_M3 / 1000.0

# -----------------------------------------------------------------------------
# Hydrochar heat valued at the province's industrial heat mix (Kassem, log F52):
# the same groups, datasets and shares as the LCA credit
# (hydrochar_enduse.regional_heat_mix_datasets, NRCan 2023 PJ as weights), so
#   p_heat (CAD/MJ heat) = sum_d w_d x fuel_d (GJ gross per MJ heat) x price_d (CAD/GJ gross)
# Fuel per MJ heat: ecoinvent 3.12 cut-off, CA-QC datasets of the heat mix, fuel
# input x the exchange's "heating value, net" property (queried with bw2data,
# 2026-12-11):
#   heavy fuel oil furnace 1MW: 0.025926 kg x 41.2 MJ/kg = 1.0682 MJ net
#   light fuel oil furnace 1MW: 0.024653 kg x 42.6 MJ/kg = 1.0502 MJ net
#   propane furnace >100kW: 0.022657 kg x 50.38 MJ/kg (ecoinvent gross value) = 1.1415 MJ gross
#   hard coal furnace 1-10MW: 0.04325 kg x 28.9 MJ/kg = 1.2499 MJ net
#   coal coke furnace 1-10MW: 1.249925 MJ coke (net)
#   wood chips CHP 6667 kW (the LCA bioenergy dataset), heat output: 0.039662
#     kg dry wood per MJ heat, as allocated by ecoinvent between heat and power;
#     x 19.1 MJ/kg (LHV, oven-dry, stated in the comment of ecoinvent "heat
#     production, softwood chips from forest, at furnace 5000kW, state-of-the-art
#     2014", CH; the CHP dataset gives no oven-dry value) = 0.7575 MJ net.
#     Assumption: wood priced on the LCA's allocated input (matches the credit);
#     a heat-only furnace would need 0.065445 kg dry/MJ (same furnace dataset).
# Net to gross: x 1/0.95, the IEA/OECD/Eurostat (2005) Energy Statistics Manual
# ratio already used for coal in hydrochar_enduse; applied to oil, coke and wood
# by extension (assumption). Natural gas entries use GJ_GAS_PER_MJ_HEAT (the
# condensing boiler of the LCA; the four ecoinvent NG technologies are not
# priced separately, assumption).
NET_TO_GROSS_SOLID_LIQUID = 0.95
_HFO = "heat production, heavy fuel oil, at industrial furnace 1MW"
_LFO = "heat production, light fuel oil, at industrial furnace 1MW"
_PROPANE = "heat production, propane, at industrial furnace >100kW"
_COAL = "heat production, at hard coal industrial furnace 1-10MW"
_COKE = "heat production, at coal coke industrial furnace 1-10MW"
_WOOD = "heat and power co-generation, wood chips, 6667 kW, state-of-the-art 2014"
FUEL_GJ_PER_MJ_HEAT = {
    _HFO: 0.025926 * 41.2 / NET_TO_GROSS_SOLID_LIQUID / 1000.0,
    _LFO: 0.024653 * 42.6 / NET_TO_GROSS_SOLID_LIQUID / 1000.0,
    _PROPANE: 0.022657 * 50.38 / 1000.0,
    _COAL: 0.04325 * 28.9 / NET_TO_GROSS_SOLID_LIQUID / 1000.0,
    _COKE: 1.249925 / NET_TO_GROSS_SOLID_LIQUID / 1000.0,
    _WOOD: 0.039662 * 19.1 / NET_TO_GROSS_SOLID_LIQUID / 1000.0,
}
# Fuel prices other than natural gas: no official 2025 price paid by Canadian
# industry exists for these fuels (search log F51). US proxies, flagged (Kassem,
# log F52), USD per MMBtu (EIA, gross basis), x FX 1.3978 CAD/USD / 1.055056 GJ
# per MMBtu, no escalation of the 2024 values:
#   petroleum liquids (distillate + residual) received by US industrial plants,
#     2025 annual: 16.88 (EIA Electric Power Monthly, Table 4.5, "Receipts,
#     Average Cost, and Quality of Fossil Fuels: Industrial Sector", 2025 final)
#   coal received by US industrial plants, 2025: 2.89 (same table)
#   coal coke imports, US industrial sector, 2024: 14.03 (EIA SEDS, "Prices in
#     dollars per million Btu", industrial sector, US, 2024 row)
#   HGL (propane, LPG), US industrial sector, 2024: 8.63 (EIA SEDS, same table)
#   wood and waste, US industrial sector, 2024: 3.09 (EIA SEDS, same table)
USD_MMBTU_TO_CAD_GJ = FX["USD"] / 1.055056
HEAT_MIX_FUEL_USD_MMBTU = {_HFO: 16.88, _LFO: 16.88, _COAL: 2.89, _COKE: 14.03,
                           _PROPANE: 8.63, _WOOD: 3.09}
HEAT_MIX_FUEL_CAD_GJ = {k: v * USD_MMBTU_TO_CAD_GJ for k, v in HEAT_MIX_FUEL_USD_MMBTU.items()}


def heat_mix_price_cad_per_MJ(province, gas_cad_gj):
    """Cost of one MJ of heat from the province's industrial heat mix (2025 CAD),
    with the LCA's dataset weights. NaN when the mix contains natural gas and
    the province has no gas price (NL, PE, YT)."""
    from hydrochar_enduse import regional_heat_mix_datasets
    mix = regional_heat_mix_datasets(province)
    tot = sum(e[2] for v in mix.values() for e in v)
    p = 0.0
    for grp, entries in mix.items():
        for act, _prod, pj in entries:
            if grp == "natural_gas":
                if gas_cad_gj is None:
                    return float("nan")
                p += pj / tot * GJ_GAS_PER_MJ_HEAT * gas_cad_gj
            else:
                p += pj / tot * FUEL_GJ_PER_MJ_HEAT[act] * HEAT_MIX_FUEL_CAD_GJ[act]
    return p
# PSA upgrading electricity: 0.18563 kWh per m3 biomethane (ecoinvent 3.12
# "biogas purification to biomethane by pressure swing adsorption", RoW, sum of
# its electricity inputs; the LCA scales this dataset by biomethane_m3).
PSA_KWH_PER_M3 = 0.18563
# Electricity constants of the model, used only to rebuild main_v5 rows that
# lack the F40 keys: filter press PRESS_KWH_PER_T_DS (sampled, x_ column; default
# 25 kWh/t DS), dryer fans 0.085 kWh/kg water (heat_integration, [10]),
# digester 0.006 kWh/kg inflow (system_builder e_elec_AD), centrifuge 0.003
# kWh/kg digestate (system_builder, assumption in the code).
DRYER_FAN_KWH_PER_KG = 0.085
AD_KWH_PER_KG = 0.006
CENTRIFUGE_KWH_PER_KG = 0.003

# Water and sewer, CAD/m3, one city per province (tea_cost_data.csv; official
# schedules; log F48, F51). ON Toronto combines water and wastewater in one
# water rate; its sewer surcharge on private water is 57 % of the block 1 rate,
# used for wastewater discharged (4.6872 x 0.57). BC Vancouver: 3.936 (Oct 16 -
# Apr 30) and 4.934 (May 1 - Oct 15) CAD per 100 ft3 = 1.390 and 1.742 CAD/m3,
# time-weighted 1.540; sewer, metered property 7.545 CAD per 100 ft3 = 2.665
# CAD/m3 (2025 Annual Review of Sewer Rates). PE Charlottetown 2025: water 0.449,
# sewer 1.081. NB Moncton (city page, year not printed; 2025 or 2026): water
# 1.579, sewer 0.646 + wastewater treatment 0.95 (0-1,200 m3/month). Missing
# (QC sewer; NL, YT water and sewer): the mean of the cities found (Kassem,
# log F51), flagged in the cost table.
_W = {"ON": 4.6872, "AB": 1.5173, "MB": 2.09, "QC": 0.105, "NS": 1.596, "SK": 2.74,
      "BC": (1.390 * 197 + 1.742 * 168) / 365, "PE": 0.449, "NB": 1.579}
_S = {"ON": 4.6872 * 0.57, "AB": 2.4272, "MB": 3.47, "BC": 7.545 / 2.83168, "NS": 2.425, "SK": 2.42,
      "PE": 1.081, "NB": 0.646 + 0.95}
WATER_MEAN = sum(_W.values()) / len(_W)
SEWER_MEAN = sum(_S.values()) / len(_S)
WATER_CAD_M3 = {k: _W.get(k, WATER_MEAN) for k in ("ON", "AB", "MB", "QC", "NS", "SK", "BC", "PE", "NB", "NL", "YT")}
SEWER_CAD_M3 = {k: _S.get(k, SEWER_MEAN) for k in ("ON", "AB", "MB", "QC", "NS", "SK", "BC", "PE", "NB", "NL", "YT")}


def _f(row, key, default=None):
    v = row.get(key)
    return default if v in (None, "") else float(v)


def electricity_kWh_per_FU(row, heat_config):
    """Electricity per FU (kWh) and flags. Heat supplied as electricity only in
    'paper1' (HTC: E_HTC_elec_kWh; dryer: E_dryer_heat_kWh)."""
    flags = ""
    hc_dry = float(row["HC_dry_mass_kg"])
    sec = _f(row, "x_DRYER_SEC_TH_MJ_PER_KG", 3.6)
    water = _f(row, "heat_demand_dryer_MJ", 0.0) / sec
    fp = _f(row, "dryer_fan_press_kWh")
    if fp is None:
        fp = water * DRYER_FAN_KWH_PER_KG + _f(row, "x_PRESS_KWH_PER_T_DS", 25.0) * hc_dry / 1000.0
        flags += "press and fan electricity rebuilt; "
    e = fp + PSA_KWH_PER_M3 * _f(row, "biomethane_m3", 0.0)
    ad = _f(row, "E_elec_AD_kWh")
    if ad is None:
        m_in = _f(row, "m_AD_in_kg")
        if m_in is None and row["pathway"] == "B":
            m_in = max(float(row["m_wet_per_FU"]), float(row["m_dry_per_FU"]) / 0.10)
        if m_in is None:
            flags += "A digester electricity missing (main_v5); "
            ad = 0.0
        else:
            ad = m_in * AD_KWH_PER_KG
    e += ad
    if row["pathway"] == "B":
        cf = _f(row, "E_centrifuge_kWh")
        if cf is None:
            cf = max(float(row["m_wet_per_FU"]), float(row["m_dry_per_FU"]) / 0.10) * CENTRIFUGE_KWH_PER_KG
            flags += "centrifuge electricity approximated (inflow); "
        e += cf
    if heat_config == "paper1":
        e += _f(row, "E_HTC_elec_kWh", 0.0) + _f(row, "E_dryer_heat_kWh", 0.0)
    return e, flags


def gas_heat_MJ_per_FU(row, heat_config):
    """Heat bought as natural gas per FU (MJ of heat)."""
    d = {c: _f(row, f"heat_demand_{c}_MJ", 0.0) for c in ("htc", "dryer", "ad")}
    if heat_config == "paper1":
        return d["ad"]
    if heat_config == "all_ng":
        return d["htc"] + d["dryer"] + d["ad"]
    if heat_config == "own_biogas":
        return sum(_f(row, f"heat_shortfall_{c}_MJ", 0.0) for c in ("htc", "dryer", "ad"))
    raise ValueError(f"unknown heat_config {heat_config}")


def water_m3_per_FU(row):
    """(dilution water, wastewater) m3 per FU and flags. A HTC water = slurry -
    wet feed; B digester water = slurry at 10 % TS - wet feed; A digester
    dilution and effluent need F40 keys; B wastewater = HTC process water
    (+ centrate when stored)."""
    flags = ""
    m_wet = float(row["m_wet_per_FU"])
    if row["pathway"] == "A":
        w = max(0.0, htc_slurry_kg_per_FU(row) - m_wet) / 1000.0
        dil = _f(row, "dilution_water_PW_m3")
        if dil is None:
            flags += "A digester dilution and effluent missing (main_v5); "
            return w, 0.0, flags
        m_in = _f(row, "m_AD_in_kg", 0.0)
        return w + dil, m_in / 1000.0, flags
    slurry = max(m_wet, float(row["m_dry_per_FU"]) / 0.10)
    w = (slurry - m_wet) / 1000.0
    ww = _f(row, "PW_yield", 0.0) / 1000.0
    cen = _f(row, "m_centrate_dewater_kg")
    if cen is None:
        flags += "B centrate missing (main_v5); "
    else:
        ww += cen / 1000.0
    return w, ww, flags


def energy_and_revenue_per_FU(row, province, heat_config, rng_cad_gj=RNG_CAD_PER_GJ):
    """Variable costs and revenues per FU (2025 CAD). Hydrochar heat is valued
    at the province's industrial heat mix, as in the LCA credit (log F52; US
    EIA proxies for fuels other than natural gas)."""
    e_kWh, fl1 = electricity_kWh_per_FU(row, heat_config)
    g = GAS_CAD_GJ.get(province)
    gas_MJ = gas_heat_MJ_per_FU(row, heat_config)
    w, ww, fl2 = water_m3_per_FU(row)
    pw, ps = WATER_CAD_M3.get(province), SEWER_CAD_M3.get(province)
    nan = float("nan")
    out = dict(
        electricity=e_kWh * ELEC_CAD_KWH[province],
        gas=(gas_MJ * GJ_GAS_PER_MJ_HEAT * g) if g is not None else (0.0 if gas_MJ == 0 else nan),
        water=w * pw if pw is not None else nan,
        wastewater=ww * ps if ps is not None else nan,
        rev_biomethane=_f(row, "biomethane_m3", 0.0) * LHV_CH4_GJ_PER_M3 * rng_cad_gj,
        rev_hydrochar_heat=float(row["MJ_hydrochar"]) * heat_mix_price_cad_per_MJ(province, g),
        elec_kWh=e_kWh, gas_heat_MJ=gas_MJ, water_m3=w, wastewater_m3=ww,
        flags=fl1 + fl2 + ("" if g is not None else "no gas price in this province; ")
        + ("gas price borrowed from the heat-mix region (no network); " if province in GAS_BORROWED else ""))
    return out



# =============================================================================
# COST UNCERTAINTY: second Latin hypercube paired with the sample ids (log F46)
# =============================================================================
# Ranges, all from tea_cost_data.csv: capital estimate +-30 % (Towler and
# Sinnott 2008, Example 6.2: "+30% within the accuracy of the method");
# digester exponent 0.5-0.85 (log F41); U 300-1500 W/m2/K (log F46); maintenance
# 3-8 % (five sources), discount rate 5-10 %, lifetime 20-30 yr (sources in the
# table); SNCR capital x 0.2-1.0 (vendor range of Prossergy 2025 against the
# extended EPA line, log F49); electricity, gas and wages between the low and
# high values of their sources (Hydro-Quebec 1,000-5,000 kW; utility periods;
# Job Bank low-high). The RNG price stays at the BC cap (low end pending).
ELEC_RANGE = {"QC": (0.0583, 0.0971), "ON": (0.1280, 0.1727), "AB": (0.0802, 0.1107),
              "MB": (0.0600, 0.0792), "SK": (0.0957, 0.1294), "BC": (0.0842, 0.0973),
              "NS": (0.1343, 0.1661), "NB": (0.1113, 0.1589), "PE": (0.1127, 0.1728),
              "NL": (0.1115, 0.1214), "YT": (0.2760, 0.3094)}
GAS_RANGE = {"ON": (5.75, 6.96), "QC": (8.97, 12.47), "BC": (8.33, 8.72), "AB": (1.27, 3.94),
             "SK": (4.47, 5.21), "MB": (2.99, 4.10), "NB": (12.93, 16.73), "NS": (16.69, 18.03)}
# borrowed prices (log F54): the lowest low and highest high of the source provinces
for _p, _src in GAS_BORROWED.items():
    GAS_RANGE[_p] = (min(GAS_RANGE[k][0] for k in _src), max(GAS_RANGE[k][1] for k in _src))
WAGE_RANGE = {"CA": (26.50, 52.00), "NL": (25.00, 47.00), "PE": (25.32, 48.75), "NS": (23.39, 37.77),
              "NB": (30.29, 35.00), "QC": (24.00, 48.30), "ON": (30.00, 53.00), "MB": (23.61, 44.39),
              "SK": (22.99, 49.72), "AB": (29.00, 52.00), "BC": (28.80, 42.50), "YT": (26.24, 52.44)}
COST_DIMS = ["capital_mult", "ad_exponent", "U_HX", "maint", "discount", "lifetime",
             "sncr_mult", "u_elec", "u_gas", "u_wage"]
COST_BOUNDS = {"capital_mult": (0.7, 1.3), "ad_exponent": (0.5, 0.85), "U_HX": (300.0, 1500.0),
               "maint": (0.03, 0.08), "discount": (0.05, 0.10), "lifetime": (20.0, 30.0),
               "sncr_mult": (0.2, 1.0), "u_elec": (0.0, 1.0), "u_gas": (0.0, 1.0), "u_wage": (0.0, 1.0)}
CENTRAL = {"capital_mult": 1.0, "ad_exponent": AD_N, "U_HX": U_HX, "maint": MAINT_FRAC_FCI,
           "discount": DISCOUNT_RATE, "lifetime": float(LIFETIME_YR), "sncr_mult": 1.0,
           "u_elec": None, "u_gas": None, "u_wage": None}


def cost_draws(sample_ids, seed=20261211):
    """{sample_id: params} from a Latin hypercube over COST_BOUNDS, one row per
    sweep sample id (independent of the process hypercube)."""
    from scipy.stats import qmc
    ids = sorted(int(i) for i in sample_ids)
    X = qmc.LatinHypercube(d=len(COST_DIMS), seed=seed).random(len(ids))
    out = {}
    for i, x in zip(ids, X):
        out[i] = {k: COST_BOUNDS[k][0] + u * (COST_BOUNDS[k][1] - COST_BOUNDS[k][0])
                  for k, u in zip(COST_DIMS, x)}
    return out


def _price(central, rng, u):
    if central is None:
        return None
    if u is None or rng is None:
        return central
    return rng[0] + u * (rng[1] - rng[0])


def cost_per_FU(row, province, heat_config, cap_t_dm_per_day, p=None):
    """Cost per FU (2025 CAD/t DM), components and flags. p: one cost draw
    (cost_draws) or None for central values. Components that cannot be computed
    from the row are NaN and named in 'missing'."""
    p = dict(CENTRAL, **(p or {}))
    cap = cap_t_dm_per_day
    fd = cap * 365.0
    i, n = p["discount"], int(round(p["lifetime"]))
    k_cap = crf(i, n)
    flags, missing = "", []
    # capital (ISBL -> FCI)
    h = htc_side_isbl(row, cap, U=p["U_HX"])
    isbl = sum(h[u] for u in ("reactor", "E1", "E2", "filter_press", "dryer", "boiler"))
    flags += h["flags"]
    if row["pathway"] == "B":
        isbl += digester_B_isbl(row, cap, n=p["ad_exponent"])["digester"]
        isbl += dewatering_B_isbl(row, cap)["centrifuge"]
    else:
        V = _f(row, "adm1_V_feed_m3")
        if V is None:
            missing.append("A digester")
        else:
            isbl += digester_isbl_cad(digester_volume_m3(cap, V, float(row["HRT"])), p["ad_exponent"])
    G = _f(row, "biogas_m3")
    if G is None:
        missing.append("upgrading")
    elif G > 0:
        isbl += upgrading_isbl_cad(G * cap / 24.0)
    isbl *= p["capital_mult"]
    fci = isbl * fci_factor()
    f = flue_gas_treatment(row, cap)
    fci_fgt = (f["FCI_sncr"] * p["sncr_mult"] + f["FCI_fabric_filter"]) * p["capital_mult"]
    flags += f["flags"]
    maint = p["maint"] * fci
    wage = _price(WAGE_CAD_H[province], WAGE_RANGE.get(province), p["u_wage"])
    lab = N_SHIFT_POSITIONS * HOURS_PER_YEAR * wage * (1 + SUPERVISION) * (1 + DIRECT_OVERHEAD)
    fixed = (k_cap * (fci + fci_fgt) + maint + TAX_INS_FRAC_ISBL * isbl
             + PLANT_OVERHEAD * (lab + maint) + lab
             + EPA_SNCR_MAINT * f["FCI_sncr"] * p["sncr_mult"] + FF_OM * f["FCI_fabric_filter"])
    # variable
    e = energy_and_revenue_per_FU(row, province, heat_config)
    pe = _price(ELEC_CAD_KWH[province], ELEC_RANGE.get(province), p["u_elec"])
    pg = _price(GAS_CAD_GJ.get(province), GAS_RANGE.get(province), p["u_gas"])
    elec = e["elec_kWh"] * pe
    gas = (e["gas_heat_MJ"] * GJ_GAS_PER_MJ_HEAT * pg) if pg is not None else (0.0 if e["gas_heat_MJ"] == 0 else float("nan"))
    rev_hc = float(row["MJ_hydrochar"]) * heat_mix_price_cad_per_MJ(province, pg)
    var = (elec + gas + e["water"] + e["wastewater"] + f["reagent_cad_per_FU"]
           + f["elec_kWh_per_FU"] * pe)
    rev = e["rev_biomethane"] + rev_hc
    comp = dict(capital_and_fixed=fixed / fd, labour=lab * (1 + PLANT_OVERHEAD) / fd,
                electricity=elec, gas=gas, water=e["water"], wastewater=e["wastewater"],
                reagents=f["reagent_cad_per_FU"], rev_biomethane=e["rev_biomethane"],
                rev_hydrochar_heat=rev_hc)
    gross = fixed / fd + var
    return dict(cost=gross - rev, gross_cost=gross, components=comp,
                missing=missing, flags=flags + e["flags"])
