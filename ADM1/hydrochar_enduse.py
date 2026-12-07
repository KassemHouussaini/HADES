"""
hydrochar_enduse.py
===================
End use of the dried hydrochar: combustion in an industrial boiler for heat,
displacing the Quebec industrial combustion heat mix (electricity excluded).
Pure Python and configuration; the Brightway exchanges are written by
system_builder.build_hydrochar_enduse_exchanges().

  SF       = HHV_char / HHV_coal                      (both gross, MJ/kg)
  MJ_heat  = m_dry_char x SF / COAL_KG_PER_MJ
           = m_dry_char x HHV_char x 0.760            (useful heat delivered)
  Stack    = min(composition-based estimate, emission limit x dry flue gas)
  Removed  = composition-based estimate - stack, charged to ecoinvent flue
             gas treatment (SO2, NOx)
"""

import numpy as np


# =============================================================================
# HEAT DELIVERED BY THE HYDROCHAR BOILER
# =============================================================================
# The boiler is represented by the ecoinvent activity "heat production, at
# hard coal industrial furnace 1-10MW" (CA-QC, ecoinvent 3.12 cut-off): 0.04325
# kg of hard coal per MJ of heat, with a net heating value of 28.9 MJ/kg. The
# HHV of the hydrochar predicted by the surrogate is a gross value, so the coal
# is put on the same basis with a net-to-gross ratio of 0.95 (IEA/OECD/
# Eurostat, 2005, Energy Statistics Manual): HHV_coal = 30.42 MJ/kg. The
# implied boiler efficiency is 1 / (0.04325 x 30.42) = 0.760 on a gross basis.
# The hydrochar is assumed to lose the same share of its HHV to water vapour
# as hard coal.
LHV_COAL_MJ_PER_KG = 28.9          # ecoinvent property "heating value, net"


COAL_NET_TO_GROSS = 0.95           # IEA/OECD/Eurostat (2005)


HHV_COAL_MJ_PER_KG = LHV_COAL_MJ_PER_KG / COAL_NET_TO_GROSS   # 30.42


COAL_KG_PER_MJ = 0.04325           # same ecoinvent activity, coal input per MJ heat


# Quebec industrial combustion heat mix (electricity excluded), normalized
# shares by energy carrier, from the industrial energy consumption reported in
# Whitmore, J. and Pineau, P.-O. (2026). Etat de l'energie au Quebec 2026.
# Chaire de gestion du secteur de l'energie, HEC Montreal.
QC_HEAT_MIX = {
    "natural_gas": 0.506,
    "bioenergy":   0.295,
    "petroleum":   0.148,
    "coal_coke":   0.042,
    "lng":         0.008,
}


# ecoinvent 3.12 datasets for each group of the heat mix, with exact activity
# names and reference products, taken from the two Quebec heat markets of
# ecoinvent ("market for heat, district or industrial, natural gas" and
# "... other than natural gas"). Each entry is
#     (activity name, reference product, weight within the group).
# The group shares come from QC_HEAT_MIX; the weights only split a group
# across datasets and are normalized within the group. They are the relative
# amounts of each dataset in the ecoinvent CA-QC "other than natural gas"
# market (petroleum: heavy fuel oil 0.584, light fuel oil 0.0262, propane
# 0.00671; coal and coke: hard coal 0.155, coal coke 0.067). Bioenergy is
# represented by the only CA-QC wood heat dataset of that market (wood chips
# CHP); because the activity has two products, the reference product is also
# matched. Liquefied natural gas (0.8 %) uses the natural gas heat market.
_H_NG = "heat, district or industrial, natural gas"


_H_OTHER = "heat, district or industrial, other than natural gas"


HEAT_MIX_DATASETS = {
    "natural_gas": [("market for heat, district or industrial, natural gas", _H_NG, 1.0)],
    "bioenergy":   [("heat and power co-generation, wood chips, 6667 kW, state-of-the-art 2014", _H_OTHER, 1.0)],
    "petroleum":   [("heat production, heavy fuel oil, at industrial furnace 1MW", _H_OTHER, 0.584),
                    ("heat production, light fuel oil, at industrial furnace 1MW", _H_OTHER, 0.0262),
                    ("heat production, propane, at industrial furnace >100kW", _H_OTHER, 0.00671)],
    "coal_coke":   [("heat production, at hard coal industrial furnace 1-10MW", _H_OTHER, 0.155),
                    ("heat production, at coal coke industrial furnace 1-10MW", _H_OTHER, 0.0670)],
    "lng":         [("market for heat, district or industrial, natural gas", _H_NG, 1.0)],
}


# =============================================================================
# FUEL NITROGEN TO NOx
# =============================================================================
# Share of the fuel N emitted as NOx (expressed as NO2). Paper 1 revision
# (docs/paper1_revision_log.md, R1), same values as the Paper 2 branch (decision
# log F22): range 1-6 %, central 3.5 %. The submitted version used 1-25 %,
# central 10 %.
# Houshfar et al. (2012, Energies 5, 270-290, doi:10.3390/en5020270,
# Figs. 10-11): conversion falls as the fuel N rises; their straw/sewage
# sludge blend (1.42 % N) converted 1.5-6 % of the fuel N to NOx across all
# primary air ratios. Glarborg et al. (2003, Prog. Energy Combust. Sci. 29,
# 89-113, doi:10.1016/S0360-1285(02)00031-X) explain the trend: at high fuel N
# the N species react with each other to N2 instead of NO. Hydrochar (2-5 % N
# in the case study) is above the N range Houshfar tested, so the range is an
# extrapolation in the direction the mechanism supports (assumption).
# Central value = midpoint of the range (assumption).
NOX_CONV_RANGE = (0.01, 0.06)


NOX_CONV_CENTRAL = 0.035


# Share of the hydrochar S emitted as SO2 (Paper 1 revision R1 = Paper 2 F22).
# Range 0.85-1.0, central = midpoint (assumption). Lower bound: in sewage
# sludge hydrochar about 13 % of the S is sulfate (Wang et al. 2023, Sci.
# Total Environ., doi:10.1016/j.scitotenv.2023.167318, Fig. 2; read off a
# chart, one sludge, XPS surface measurement), the only S form that clearly
# stays in the ash; organic S and metal sulfides burn to SO2 (Huang et al.
# 2021). Capture of SO2 by calcium in the ash could lower the share further,
# but none of these sources measures it, so the range does not include it.
S_TO_SO2_RANGE = (0.85, 1.0)


S_TO_SO2_CENTRAL = 0.925


# =============================================================================
# EMISSION LIMIT VALUES FOR HYDROCHAR COMBUSTION
# =============================================================================
# A permitted boiler cannot emit above its limits, so stack emissions are
#     E = min(composition-based estimate, ELV x dry flue gas volume at 6 % O2).
# ELVs: Directive (EU) 2015/2193 (Medium Combustion Plant Directive), Annex II,
# Part 2, Table 1, new plants of 1 to 5 MW (the scale of the ecoinvent
# template), dry gas at 6 % O2, 273.15 K, 101.3 kPa:
#   NOx   500 mg/Nm3 (300 in the table, footnote 23: 500 for plants of 1 to 5 MW)
#   SO2   400 mg/Nm3 ("other solid fuels"; 200 for solid biomass)
#   dust   50 mg/Nm3 (20 in the table, footnote 25: 50 for plants of 1 to 5 MW)
# Column "other solid fuels": the directive's definition of biomass (Art. 3(18))
# covers vegetable matter and listed vegetable/wood wastes only, not mixed
# food waste or OFMSW, so their hydrochar is not "solid biomass". NOx and dust
# are the same in both solid columns; only SO2 differs. Reference O2 6 % for
# solid fuels (Annex II, introduction).
# Assumption to state: the hydrochar has end-of-waste status and is burned as
# a fuel. If it stayed a waste, its combustion would fall under Directive
# 2010/75/EU Chapter IV (waste (co-)incineration; Art. 2(3)(a) of 2015/2193
# excludes it from the MCPD), with stricter limits; not modelled.
# Dust before the cap is the coal furnace PM scaled by the ash ratio
# Ash_char / Ash_coal; the PM size split of the coal template is kept.
# The SO2 and NOx removed to meet the limits are charged to ecoinvent flue gas
# treatment (FLUE_GAS_*_DATASET below, revision R1); dust removal has no
# treatment dataset (the captured dust is part of ash_kg, already sent to ash
# disposal). Sulfur kept in the ash is covered by S_TO_SO2_RANGE.
# ELV_CAP_ENABLED = False gives uncapped emissions.
ELV_CAP_ENABLED = True


ELV_KG_PER_NM3 = {"NOx": 500e-6, "SO2": 400e-6, "dust": 50e-6}


ELV_REF_O2_PCT = 6.0


# Total PM of the ecoinvent template, kg per MJ of heat:
# PM2.5 2.5e-5 + PM2.5-10 2.5e-5 + PM>10 1.25e-5.
PM_TOTAL_COAL_KG_PER_MJ = 6.25e-5


ASH_COAL_PCT = 10.0   # reference coal ash content (%) for the PM scaling


# =============================================================================
# FLUE GAS TREATMENT OF THE HYDROCHAR BOILER (Paper 1 revision R1 = Paper 2 F21)
# =============================================================================
# The boiler must remove what it would emit above the limit values:
#     removed = uncontrolled estimate - emitted       (kg per FU, >= 0)
# (compute_enduse_quantities, *_removed_kg). The removed mass is bought from
# the ecoinvent flue gas treatment activities that ecoinvent's own coal power
# plants use ("electricity production, hard coal", CA-QC, ecoinvent 3.11/3.12,
# inputs in kg retained):
#   SO2: market for SOx retained, in hard coal flue gas desulfurisation
#        (RoW; RER also exists; 1.01 kg CO2-eq per kg, ecoQuery 3.12)
#   NOx: market for NOx retained, by selective catalytic reduction
#        (GLO only; 1.20 kg CO2-eq per kg, ecoQuery 3.12)
# The amounts are written per MJ on heat_prod (removed kg / MJ_hydrochar), so
# the burden is booked with the hydrochar end use.
# Simplifications to state: ecoinvent has no SNCR dataset, the technology a
# 1-5 MW boiler would more likely use, so SCR stands for NOx removal; the hard
# coal desulfurisation dataset (power-plant scale) stands for any lime or
# limestone scrubbing of the hydrochar flue gas, including removal levels
# (up to about 90 % in Pathway B) that dry sorbent injection at boiler scale
# would not reach; SOx is counted as SO2 and NOx as NO2, as in the removed
# masses. The coal furnace template (heat production, at hard coal industrial
# furnace 1-10MW) contains no flue gas cleaning (checked on ecoQuery 3.12:
# inputs hard coal, electricity, furnace, softened water), so nothing is
# counted twice.
# Each entry: (activity name, reference product, location priority).
FLUE_GAS_SOX_DATASET = ("market for SOx retained, in hard coal flue gas desulfurisation",
                        "SOx retained, in hard coal flue gas desulfurisation", ["RoW", "RER", "GLO"])
FLUE_GAS_NOX_DATASET = ("market for NOx retained, by selective catalytic reduction",
                        "NOx retained, by selective catalytic reduction", ["GLO", "RoW"])


# =============================================================================
# BOILER ASH DISPOSAL (Paper 1 revision R2)
# =============================================================================
# The boiler ash (ash_kg = dry hydrochar x Ash_char) is sent to ecoinvent
# "market for bottom ash, MSWI, biowaste" (GLO): bottom ash of municipal
# incineration of biowaste, landfilled in a slag compartment. ecoinvent has no
# dataset for food waste, OFMSW or digestate ash; biowaste is the closest waste
# whose ash composition ecoinvent models, and the ash of Pathway B comes from
# the same food waste (digestion concentrates the ash, it does not add
# elements; the soluble part leaves with the centrate). Landfill is the
# default fate for an ash of unknown composition in Quebec: land application
# as a fertilizing residual requires a characterized ash.
# Replaces "market for wood ash mixture, pure" (RoW) of the submitted version,
# whose EQ score (18.8 PDF.m2.yr/kg, IMPACT World+ 2.2.1) came 99.5 % from its
# landfarming share: wood ash Al and Fe emitted to agricultural soil, scored
# as long-term ecotoxicity. Biowaste bottom ash: 0.087 PDF.m2.yr/kg.
# Limitation to state: hydrochar ash differs from incinerator bottom ash (HTC
# moves alkali and soluble salts to the process water); HADES predicts no
# metals, so the ash burden scales with ash mass only.
ASH_DISPOSAL_DATASET = ("market for bottom ash, MSWI, biowaste", ["GLO", "RoW"])


def dry_flue_gas_Nm3_per_kg(C, H, O, N, S, o2_ref_pct=ELV_REF_O2_PCT):
    """
    Dry flue gas (Nm3 per kg dry fuel) at the reference O2, from the
    ultimate analysis in wt % (dry basis). Complete combustion in air
    (21 % O2, 79 % N2); dry products CO2 + SO2 + fuel N2 + air N2, then the
    excess-air correction of Directive 2015/2193 Annex IV:
        V_ref = V_stoich x 21 / (21 - O2_ref)
    """
    c, h, o, n, s = (x * 10.0 for x in (C, H, O, N, S))      # g per kg
    o2_stoich = c / 12.0 + h / 4.0 + s / 32.0 - o / 32.0     # mol O2 per kg
    v0 = (c / 12.0 + s / 32.0 + n / 28.0 + (79.0 / 21.0) * o2_stoich) * 0.022414
    return v0 * 21.0 / (21.0 - o2_ref_pct)


def compute_enduse_quantities(inv, HC_dry_mass_kg, nox_conv=NOX_CONV_CENTRAL,
                              s_to_so2=S_TO_SO2_CENTRAL):
    """
    Heat delivered and stack emissions of the hydrochar boiler, per FU.
    HC_dry_mass_kg: bone-dry hydrochar per FU (HHV_char is a dry-basis value,
    so it applies to the dry mass, not to the dried product at 10 % moisture).
    """
    C = float(inv["C_char (%)"]); H = float(inv["H_char (%)"])
    O = float(inv["O_char (%)"]); N = float(inv["N_char (%)"])
    S = float(inv["S_char (%)"]); Ash = float(inv["Ash_char (%)"])
    HHV = float(inv["HHV_char (MJ/kg)"])
    for name, v in [("C", C), ("H", H), ("O", O), ("N", N), ("S", S), ("Ash", Ash), ("HHV", HHV)]:
        if not np.isfinite(v):
            raise ValueError(f"[hydrochar_enduse] property {name} is not finite ({v})")
    for name, v in [("C", C), ("H", H), ("O", O), ("N", N), ("S", S), ("Ash", Ash)]:
        if not 0.0 <= v <= 100.0:
            raise ValueError(f"[hydrochar_enduse] {name}_char = {v} % outside [0, 100]")
    if not 0.0 < HHV < 40.0:
        raise ValueError(f"[hydrochar_enduse] HHV_char = {HHV} MJ/kg outside (0, 40)")
    if not NOX_CONV_RANGE[0] <= float(nox_conv) <= NOX_CONV_RANGE[1]:
        raise ValueError(f"[hydrochar_enduse] nox_conv = {nox_conv} outside {NOX_CONV_RANGE}")
    if not S_TO_SO2_RANGE[0] <= float(s_to_so2) <= S_TO_SO2_RANGE[1]:
        raise ValueError(f"[hydrochar_enduse] s_to_so2 = {s_to_so2} outside {S_TO_SO2_RANGE}")
    m_dry = float(HC_dry_mass_kg)
    if m_dry < 0:
        raise ValueError(f"[hydrochar_enduse] negative hydrochar mass {m_dry}")

    CO2_bio_kg = m_dry * C / 100.0 * 44.0 / 12.0
    SO2_kg = m_dry * S / 100.0 * float(s_to_so2) * 64.0 / 32.0   # share s_to_so2 of the char S as SO2 (R1)
    NOx_kg = m_dry * N / 100.0 * float(nox_conv) * 46.0 / 14.0   # as NO2
    ash_kg = m_dry * Ash / 100.0

    SF = HHV / HHV_COAL_MJ_PER_KG
    MJ_heat = m_dry * SF / COAL_KG_PER_MJ
    per_MJ = (lambda x: x / MJ_heat) if MJ_heat > 0 else (lambda x: 0.0)

    V_fg_Nm3 = m_dry * dry_flue_gas_Nm3_per_kg(C, H, O, N, S)
    PM_uncapped_kg = PM_TOTAL_COAL_KG_PER_MJ * MJ_heat * Ash / ASH_COAL_PCT
    if ELV_CAP_ENABLED:
        NOx_comb_kg = min(NOx_kg, ELV_KG_PER_NM3["NOx"] * V_fg_Nm3)
        SO2_comb_kg = min(SO2_kg, ELV_KG_PER_NM3["SO2"] * V_fg_Nm3)
        PM_comb_kg = min(PM_uncapped_kg, ELV_KG_PER_NM3["dust"] * V_fg_Nm3)
    else:
        NOx_comb_kg, SO2_comb_kg, PM_comb_kg = NOx_kg, SO2_kg, PM_uncapped_kg
    PM_scale = (PM_comb_kg / (PM_TOTAL_COAL_KG_PER_MJ * MJ_heat)) if MJ_heat > 0 else 0.0
    _conc = (lambda x: x / V_fg_Nm3 * 1e6) if V_fg_Nm3 > 0 else (lambda x: float("nan"))

    return dict(
        m_hc_dry_kg=m_dry, nox_conv=float(nox_conv), s_to_so2=float(s_to_so2),
        CO2_bio_kg=CO2_bio_kg, SO2_kg=SO2_kg, NOx_kg=NOx_kg, ash_kg=ash_kg,
        SubstitutionFactor_HC_COAL=SF, MJ_hydrochar=MJ_heat,
        SO2_per_MJ=per_MJ(SO2_comb_kg), NOx_per_MJ=per_MJ(NOx_comb_kg),
        CO2_bio_per_MJ=per_MJ(CO2_bio_kg), Ash_char_pct=Ash, PM_scale=PM_scale,
        V_fluegas_Nm3=V_fg_Nm3, NOx_comb_kg=NOx_comb_kg, SO2_comb_kg=SO2_comb_kg,
        # mass a permitted boiler must remove to meet the limits (uncontrolled
        # minus emitted, kg per FU); SO2 and NOx are charged to flue gas
        # treatment (system_builder.add_flue_gas_treatment), PM is recorded only
        NOx_removed_kg=max(0.0, NOx_kg - NOx_comb_kg), SO2_removed_kg=max(0.0, SO2_kg - SO2_comb_kg),
        PM_removed_kg=max(0.0, PM_uncapped_kg - PM_comb_kg),
        PM_comb_kg=PM_comb_kg, PM_uncapped_kg=PM_uncapped_kg,
        NOx_uncapped_mgNm3=_conc(NOx_kg), SO2_uncapped_mgNm3=_conc(SO2_kg),
        PM_uncapped_mgNm3=_conc(PM_uncapped_kg),
        NOx_capped=bool(NOx_comb_kg < NOx_kg), SO2_capped=bool(SO2_comb_kg < SO2_kg),
        PM_capped=bool(PM_comb_kg < PM_uncapped_kg),
    )
