# Techno-economic layer, Phase 2: design note

Status: reviewed 2026-12-10; all Section 11 items accepted by Kassem (F46). Companion files: `docs/tea_cost_data.csv` (cost lines, ids T001...), `docs/tea_phase1.md` (sources, sizing inventory, capacity scenarios). Log: F45.

Scope: what `ADM1/techno_economics.py` will compute, with every equation, its source and its units. The module is post-processing only: it reads sweep rows and returns cost per functional unit (FU = 1 t dry matter). It does not change ADM1, the balances or the LCA.

Notation: per-FU quantities are the sweep-row values after `fu_factor` (F32). `cap` = plant capacity (t DM/day, Section 1.4). Money is 2025 CAD unless stated. "[assumption]" marks a value with no source, listed in Section 11 for decision.

---

## 1. Basis

### 1.1 Cost year, index and currency

Every cost C_src (currency X, cost index I_src, location L_src) is brought to 2025 CAD in Canada by

    C = C_src x (I_2025 / I_src) x FX_X x (LF_CA / LF_src)                              (1)

| Symbol | Value | Source |
|---|---|---|
| I_2025 | CEPCI 810.7 | 797.9 (2023, Chemical Engineering) x 1.016 (2025 over 2024, Chemical Engineering 2026-04-02); accepted by Kassem (F44) |
| FX_USD | 1.3978 CAD/USD | Bank of Canada, annual average 2025 |
| FX_EUR | 1.5782 CAD/EUR | Bank of Canada, annual average 2025 |
| LF_CA | 1.00 | Towler and Sinnott 2008, Table 6.7, Canada (Ontario) |
| LF_src | USGC 1.00; France 1.13; Germany 1.11; Italy 1.14; Netherlands 1.19; UK 1.02 | Towler and Sinnott 2008, Table 6.7 (2003 basis) |
| LF_Spain | 1.14 | not in Towler Table 6.7; value used by Medina-Martos et al. 2020, Table 3 [assumption: taken from a secondary source] |

Order of operations (Towler Sec. 6.3.6, eq. 6.17 and Example 6.4): escalate in the source currency, convert at the 2025 rate, then apply the location ratio. Using the 2025 rate for an older cost is a simplification of eq. 6.17; it is exact only if the cost is first escalated in its own currency, which (1) does.

### 1.2 Annualisation

    CRF(i, n) = i (1 + i)^n / ((1 + i)^n - 1)                                            (2)

i = 7 %, n = 25 yr (Kassem, F41; ranges 5 to 10 %, 20 to 30 yr from the sources in T-rows "Discount rate and lifetime"). CRF(7 %, 25) = 0.0858 /yr. Validation: Lucian and Fiori 2017, TCI 1,773,811 EUR x CRF(5 %, 10) = 229,717 EUR/yr (Section 10).

### 1.3 Operating time

    H_op = 8,000 h/yr                                                                     (3)

Towler and Sinnott 2008 (Sec. 5.6: "The normal attainment for a chemical process plant will be between 90 and 95%, so take the operating hours per year as 8000"; Example 6.7, Sec. 6.4.4) and Lucian and Fiori 2017 (Sec. 2: "operating time of 8000 h/y"). The plant receives cap x 365 t DM/yr; the HTC line processes it in H_op hours:

    FU_h = cap x 365 / H_op          (FU per operating hour)                              (4)

Digesters run continuously on the average daily feed (no downtime of the biology): their sizing uses cap (FU per day). [assumption: feed storage absorbs HTC downtime]

### 1.4 Capacity

cap = small / medium / large per waste (tea_phase1.md, Section 4): sewage sludge 8.8 / 25 / 260; food waste 3.3 / 21.9 / 63; OFMSW 4.4 / 29.6 / 85; dairy manure 3.8 / 10.2 / 25.4 t DM/day. Capacity changes only the cost objective (the LCA is per FU). Each result is reported for the three capacities.

---

## 2. Capital cost roll-up (Towler and Sinnott 2008, Sec. 6.3)

Purchased cost of each item from its correlation (Sections 3 to 8), then installed ISBL cost by the factorial method:

    carbon steel or unknown material:  ISBL_i = Ce_i,CS x [(1 + fp) fm + (fer + fel + fi + fc + fs + fl)]       (5, Towler eq. 6.13)
    item priced in its alloy:          ISBL_i = Ce_i,A  x [(1 + fp) + (fer + fel + fi + fc + fs + fl) / fm]    (6, Towler eq. 6.14)

Factors, "fluids-solids" column of Towler Table 6.4 (accepted, F41): fp 0.6, fer 0.5, fel 0.2, fi 0.3, fc 0.3, fs 0.2, fl 0.1; fm = 1.3 for 304 stainless (Table 6.5), 1.0 for carbon steel or concrete. Hence a CS item has ISBL = 3.2 Ce; a 304 item priced in CS has 3.68 Ce,CS; a 304 item priced in 304 (the pressure vessel) has 2.83 Ce,A.

Vendor or module prices quoted as installed (belt dryer, Bagheri and Wetterlund 2023; upgrading, Barbera et al. 2019) are ISBL already: not multiplied by (5) or (6) (F41, assumption 4 accepted).

    FCI = (sum_i ISBL_i) x (1 + OS) x (1 + DE + X)                                       (7, Towler Table 6.4)

OS = 0.4, DE = 0.25, X = 0.1 (fluids-solids): FCI = 1.89 x ISBL. Check: 3.2 x 1.89 = 6.05, the Table 6.4 total for fluids-solids.

Working capital: left out of the comparison [assumption]: it is recovered at the end of life, and the sources give 5 to 15 % of FCI (T-row "Working capital"); its annual cost i x WC is below 1 % of FCI per year. Listed in Section 11.

---

## 3. HTC reactor (both pathways)

Decision F41: 304 stainless vertical pressure vessel costed by shell mass.

Slurry fed per FU (kg/FU): A, `m_feedstock_effective` (next runs) or m_wet x max(1, (1 - WC)/(1 - W)) (main_v5, `system_builder` step 2); B, `m_feedstock_effective` or HC_dry_mass_kg / (Y_char/100) / (1 - W) (main_v5).

    V_R = m_slurry x FU_h x (RT / 60) / (rho_s x phi)              (m3)                   (8)

rho_s = 920 kg/m3, phi = 0.75 fill (Lucian and Fiori 2017, Sec. 3.6; accepted F41). RT in min.

Geometry: cylinder with L = 2 D (Towler Example 6.2 uses L = 2 D for a vessel given by volume) [assumption: geometry is a choice of the designer; a slimmer vessel has thinner walls and a lower cost]:

    D = (4 V_R / (2 pi))^(1/3),  L = 2 D                                                (9)

Design pressure (Lucian and Fiori 2017, Sec. 3.6: (23 + 10) x 1.5 bar at 220 °C):

    P_d = 1.5 x (p_sat(T) + 10 bar)                                                     (10)

p_sat(T): saturation pressure of water (IAPWS-IF97; 10.03, 15.55, 23.20 bar at 180, 200, 220 °C) [source to add: IAPWS R7-97(2012), free official release; in code, the IAPWS-IF97 saturation equation]. Towler (Example 6.2, citing Chapter 13) uses operating pressure + 10 %; Lucian's rule is kept (F41) and is the more conservative.

Wall thickness (ASME VIII Div. 1 UG-27, Towler eq. 13.41) plus corrosion allowance:

    t_w = P_d D / (2 S E - 1.2 P_d) + c_a,   t_w >= t_min(D)                            (11)

S = 89 N/mm2 (304 stainless at 260 °C, Towler Example 6.2 from Table 13.2; conservative for 180 to 220 °C), E = 1.0 (fully radiographed welds, Towler Example 6.2), c_a = 2 mm and t_min(D) from Towler Sec. 13.4.8 (minimum practical wall thickness including 2 mm corrosion allowance: 5 mm at D <= 1 m ... 12 mm at 3 to 3.5 m). Consistent units (P in N/mm2, D in mm).

Shell mass and purchased cost (Towler Example 6.2; Table 6.6, note 5: shell only, no heads, ports, internals):

    M_sh = pi D L t_w rho_ss,   rho_ss = 8,000 kg/m3                                     (12)
    Ce_R = -10,000 + 600 M_sh^0.6     (USD, Jan 2006 USGC, CEPCI 478.6; 304 stainless; 90 <= M_sh <= 124,200 kg)   (13, T-row "Pressure vessel, vertical, 304 ss")

Installed by (6) (alloy price): ISBL_R = 2.83 Ce_R. Above M_sh = 124,200 kg or D > 4 m (end of the correlation and of the thin-wall rule, Turton Sec. A.2.1), the reactor is split into n identical vessels of V_R / n [assumption]. Heads are not costed (Towler note 5) [assumption: shell only; heads add roughly 10 to 20 % of the shell mass for L = 2 D, no source in the library].

Validation (Section 10): Towler Example 6.2 column, D 3.0 m, L 30 m, 11 bar design: t_w 18.7 mm (20 mm), M_sh 46,685 kg, Ce 370,000 USD.

Pre-check (main_v5 quantities, food waste A, 21.9 t DM/day, central values): RT 60 / 120 / 240 min at 180 °C gives V_R 10 / 19 / 39 m3, t_w 34 / 42 / 52 mm and 21 / 33 / 50 CAD/t DM; at 220 °C, 29 / 45 / 69 CAD/t DM. Residence time moves reactor cost as much as temperature. The walls are thick (34 to 90 mm) because of the 1.5 x (p_sat + 10 bar) rule and L = 2 D; a design with several slimmer vessels would cost less.

---

## 4. HTC heat exchangers

### 4.1 Feed/product recuperator (E1)

The code models E1 with an effectiveness eps_HR and balanced streams (`heat_integration.htc_duty`: product cools by the same dT as the feed is heated). For a balanced counter-current exchanger (C_min = C_max):

    NTU = eps_HR / (1 - eps_HR)                                                         (14)
    A_E1 = NTU x m_dot cp / U_E1,   m_dot = m_slurry x FU_h / 3600 (kg/s),  cp = 4.18 kJ/kg/K (`CP_KJ_PER_KG_K`)   (15)

[source to add for (14): the effectiveness-NTU relation for a counter-flow exchanger with C_r = 1, e.g. Incropera and DeWitt, Fundamentals of Heat and Mass Transfer, Table 11.3; not in the library]. With eps_HR = 0.55 (central), NTU = 1.22.

U_E1 = 800 W/m2/K [assumption: lower end of water-water shell and tube, 800 to 1,500 W/m2/K, Towler Table 12.1; a fouling slurry would be lower]. Range 300 to 1,500 is wider than the source and is flagged.

### 4.2 Product cooler (E2)

    A_E2 = Q_E2 / (U_E2 x dT_lm)                                                        (16)

Q_E2 = `Q_E2_MJ` x FU_h / 3.6 (kW) (next runs; main_v5: `heat_integration.product_cooler_duty` with the stored inputs). dT_lm from T_prod1 -> T_prod2 (stored) against cooling water 15 -> 25 °C [assumption]. U_E2 = 800 W/m2/K as E1.

### 4.3 Cost

    Ce_HX = 10,000 + 88 A     (USD Jan 2006, CS, U-tube shell and tube, 10 to 1,000 m2; T015)   (17)

304 stainless on the slurry side: installed by (5) with fm = 1.3 (3.68 Ce). Below 10 m2 the correlation is extrapolated (flagged in the output). E1 works at reactor pressure: Towler's correlation has no pressure factor; Turton's U-tube line with its pressure factor (T019, eq. A.3) is the cross-check.

---

## 5. Filter press

    S_FP = HC_dry_mass_kg x cap x 365 / 1000          (t dry solids/yr)                 (18)
    Ce_FP = 183,161 EUR x (S_FP / 1,301.73)^0.6        (EUR 2019, CEPCI 617.0, Spain)   (19, Medina-Martos et al. 2020, SM Table S2; exponent 0.6 as Khoury et al. 2026, Table S6)

Installed by (5), fm = 1. Reproduces Khoury S6 (396,625 EUR) when scaled as they did (validation, Section 10). Towler's plate and frame line (T-row, 0.4 to 1.4 m3 chamber) and Turton 5th ed. (plate and frame, area 0.5 to 80 m2) need a filtration area or chamber volume, which needs a filtration rate not in HADES: cross-check only.

---

## 6. Dryer

HADES models a belt dryer (Tanczuk and Kostowski 2021). Feed to the dryer = wet hydrochar:

    m_dot_D = HC_wet_yield x FU_h / 1000              (t/h)                              (20)

`HC_wet_yield` stored in the next runs; main_v5: HC_dry_yield + heat_demand_dryer_MJ / DRYER_SEC_TH (water evaporated).

    C_D = 3.0e6 EUR x n_mod,  n_mod = m_dot_D / 2.9 t/h   (EUR 2022, installed vendor module, Bagheri and Wetterlund 2023, Table 3)   (21)

For m_dot_D < 2.9 t/h (one module), C_D = 3.0e6 x (m_dot_D / 2.9)^0.6 [assumption: Williams rule below one module, no source]. Installed price: not multiplied by (5). Needs CEPCI 2022 [pending: Bagheri's index, or the Chemical Engineering 2022 annual average; the free 2023 article only says 2022 was "more than 18 points" above 797.9]. Bagheri is Sweden: LF not in Table 6.7 [assumption LF_src = 1.0].

---

## 7. Hydrochar boiler, flue gas treatment, ash

### 7.1 Boiler

    Q_B = MJ_hydrochar x FU_h / 3.6         (kW fuel input)                              (22)
    Ce_B = 53,000 + 69,000 (Q_B / 1000)^0.8  (USD Jan 2006, carbon steel, 0.2 to 60 MW; Towler Table 6.6, cylindrical fired heater, used as a proxy)   (23)

Implemented with Towler's fired-heater line (F47) because the Khoury SI boiler line (1,662,120 at 76,155 kJ/s, CEPCI 400, 2004, from Kubis and Lynd) does not state its currency [pending]. The duty is the heat delivered (MJ_hydrochar is delivered heat, F50). Flue gas treatment is sized on the fuel input, MJ_hydrochar / 0.760 (the LCA boiler's gross efficiency). Installed by (5).

### 7.2 Flue gas treatment (F49)

Removed masses per FU are the LCA's (`enduse_NOx_removed_kg`, `enduse_SO2_removed_kg`, `enduse_PM_removed_kg`: uncontrolled minus emitted at the limit values). Boiler thermal input Q_B = MJ_hydrochar x FU_h (MMBtu/h = MJ/h / 1,055.06).

- NOx, SNCR with urea: US EPA Control Cost Manual, Sec. 4 Ch. 1 (2019), industrial coal-fired form, TCI = 1.3 (SNCR + BOP), SNCR = 220,000 (0.1 Q_B)^0.42 RF, BOP = 320,000 (0.1 Q_B)^0.33 (NOx removed, lb/h)^0.12 RF, RF = 0.84 (new), 2016 USD (CEPCI 541.7), used as FCI; maintenance 1.5 % TCI. Valid >= 250 MMBtu/h; extended down to 0.3 to 35 MMBtu/h (Kassem, F49) because no small-boiler source was found. Urea: NSR = [(2 NOx_in + 0.7)/NOx_in] eta (eq. 1.17, valid to 50 % reduction), m_urea = NOx_in Q_B NSR 60.06/(46.01 x 2) (eq. 1.18), 0.771 USD/kg (2016). Cross-check: Prossergy (TFTEI 2025, vendor) 50 to 180 k EUR at 3 to 7 MW, 3 to 5 times below the extended EPA line: lower bound for sensitivity.
- Particulates: fabric filter, IIASA RAINS-PM (Klimont et al. 2002, UBA, Table 4.1, eq. 4.1), I = (ci_f + ci_v/bs) per kWth input, 21.5 EUR/kWth below 5 MWth, (11.0 + 52.3/bs) for 5 to 50 MWth, 1995 EUR (CEPCI 381.1), Germany location; fixed O&M 1 %, 0.20 kWh/GJ.
- SO2: dry sorbent into the same fabric filter, reagent only (no capital source for small dry sorbent injection): Ca(OH)2 = SO2 removed x 74.09/64.07 x 1.03 (EPA wet FGD Ca/S, a lower bound for dry injection), 140 EUR/t (Bagheri and Wetterlund 2023).

### 7.3 Ash

    C_ash = enduse_ash_kg / 1000 x p_landfill      (CAD/FU)                              (24)

p_landfill: Canadian landfill tipping fee by province [pending: municipal rate schedules, official]; 50 EUR/t bottom ash, 120 EUR/t fly ash in Bagheri (T038) as fallback.

---

## 8. Anaerobic digestion

### 8.1 Digester volume

    V_B = cap x v_in,B x HRT_B,   v_in,B = m_slurry,AD / 1,020 kg/m3 (m3/FU)             (25)
    V_A = cap x v_in,A x HRT_A,   v_in,A = adm1_V_feed_m3 (m3/FU)                        (26)

B: m_slurry,AD = max(m_wet, m_dry / 0.10) (`ADM1.translate_feedstock_to_adm1`); on main_v5 this is 10,000 kg/FU for every point (no sampled feed is wetter than 90 % moisture, so the dilution to 10 % solids always applies), so v_in,B = 9.80 m3/FU. A: needs `adm1_V_feed_m3` (F40, next runs). Volume is the working volume; head space [assumption: none added].

### 8.2 Digester cost (F41, F42)

    Ce_AD = 241,283 EUR x (V / 2,446.7)^n,  n = 0.6 (range 0.5 to 0.85)   (EUR 2019, CEPCI 617.0, Spain; vendor, Assentoft Silo; Medina-Martos et al. 2020, SM Table S2)   (27)

Installed by (5), fm = 1 [assumption: concrete or carbon steel tank; whether the vendor price includes heating, mixing and gas cover is not stated]. Exponent support: 0.6 fitted by Tsilemou and Panagiotakopoulos 2006 on 16 European plants; 0.72 Komilis and Liogkas 2014; 0.7 Smith et al. 2021 (dry AD). Canadian cross-check, whole plant (Sanscartier et al. 2012, SI eq. SI-9):

    C_AD,plant = 706,000 x V_dot^0.6   (CAD 2009, V_dot = slurry at 10 % TS, m3/d)   (28)

### 8.3 Biogas upgrading

    G = biogas_m3 x cap / 24          (Nm3/h raw biogas, continuous)                     (29)
    C_UP = 723,517 EUR x (G / 500)^0.6   (EUR 2018, installation cost of PSA; Barbera et al. 2019, Table 5; Italy LF 1.14)   (30)

Treated as ISBL (installed) [assumption]; exponent 0.6 generic [assumption: no fitted value in the library; Bauer et al. 2013, Fig. 7, shows specific cost against capacity, figure only]. Cross-check: Lauer et al. 2018, Table 1, eq. 10 (USD 2013, quadratic in B). Needs `biogas_m3` (F40, next runs).

### 8.4 Digestate dewatering (B) (F49)

Dry solids into the decanter = digestate dry matter fed to HTC (HC_dry_mass_kg / (Y_char/100)) x FU_h. Seider et al. 2017 (4th ed.), Table 16.32 (p. 484), continuous scroll solid bowl: Cp = 68,040 S^0.50 USD (S = US short tons/h of solids, 2 to 40; CE 567; f.o.b., 304 stainless), installed by (6). Below 2 ton/h the 2 ton/h cost is kept [assumption]: the US EPA 2000 fact sheet (EPA 832-F-00-053) prices a 42.5 kg DS/h unit at about 215,000 USD, so small units do not get cheaper as S^0.5.

---

## 9. Operating costs and revenues

### 9.1 Variable (per FU)

    OPEX_var = E_el x p_el + sum_k (Q_k / eta_k) x p_fuel,k + V_w x p_w + V_ww x p_ww + C_ash + C_reag     (31)
    REV = biomethane_m3 x 0.0358 GJ/m3 x p_RNG + MJ_hydrochar x eta_HC x p_heat / 1000                    (32)

| Term | Quantity (per FU) | Price |
|---|---|---|
| E_el | electricity of HTC heating (if electric), press, dryer fans, digester, centrifuge, upgrading: the LCI electricity exchanges of the row (to list in Phase 3 from the row keys) | p_el: Hydro-Quebec 2025 by city, 2,500 kW, 65 % LF (10 provinces); Yukon rate 2160 (2026 basis, flagged) |
| Q_k | heat demands `heat_demand_htc_MJ`, `heat_demand_dryer_MJ`, `heat_demand_ad_MJ` met by the supply of the heat_config | p_fuel: natural gas from the utilities' rate schedules for a reference customer (Section 9.2), not Statistics Canada 25-10-0059-01; grid electricity for electric heat configs; eta_k: same efficiencies as the LCA inventory |
| V_w | dilution water (A HTC, A digester, B digester) | p_w [pending: Canadian municipal water rates] |
| V_ww | wastewater (A digester effluent; B process water + centrate) | p_ww [pending: Canadian sewer surcharge] |
| biomethane_m3 | stored | p_RNG: 36.34 CAD/GJ (BC regulated maximum, upper bound); low end pending (Regie 15 CAD/GJ, 2019). 0.0358 GJ/m3 = `LHV_biomethane` 35.8 MJ/Nm3 (`system_builder.py`) |
| MJ_hydrochar | stored | p_heat: avoided fuel per useful MJ at the province's industrial heat mix, consistent with the LCA credit (D5, F27); eta_HC = boiler efficiency of the LCA |

Gate fees: out of A against B (F40); a common gate fee would not change the A minus B difference.

### 9.2 Natural gas price: why not Statistics Canada

Statistics Canada's reporting guide for the distribution survey (Reporting Guide, Monthly Natural Gas Distribution Survey 2023, statcan.gc.ca document 5215_D1_V8) asks utilities for quantity and value of system gas and of marketer-supplied gas, but only the quantity for customers who buy directly from suppliers (Section K). Dividing the table's industrial dollars by its industrial volume therefore mixes full bills with deliveries that carry no or only delivery revenue. Utility rate schedules (official, read 2026-12-10) confirm it for a customer using 1,000,000 m3/yr:

| Province | Full bill, gas included | Delivery only | Statistics Canada industrial |
|---|---|---|---|
| ON (Enbridge EGD zone, Rate 6, Oct 2025; OEB EB-2025-0244, Exhibit F, Tab 1, Sch. 1, App. A) | 5.75 to 6.56 CAD/GJ (with or without Rider C and the Dawn charge; 39.08 MJ/m3) | 1.82 to 1.95 CAD/GJ | 6.08 |
| QC (Energir, Conditions of Service and Tariff, 1 Oct 2025, rate D1) | 8.97 to 10.20 CAD/GJ; 11.24 to 12.47 with the cap-and-trade charge (37.89 MJ/m3) | 4.54 to 5.77 CAD/GJ | 4.23 |

Ontario's table value happens to match a full bill; Quebec's is below the supply price alone (16.785 c/m3 = 4.43 CAD/GJ). Decision proposed: price natural gas from each utility's rate schedule for a reference customer sized to the plant's annual gas use (Phase 3), not from Table 25-10-0059-01. Remaining provinces: FortisBC, ATCO Gas / Apex, SaskEnergy, Manitoba Hydro, Liberty (NB), Eastward (NS). These figures are computed from the quoted rates (arithmetic in the decision log, F45), not printed by the utilities.

### 9.3 Fixed (per year, Towler and Sinnott 2008, Sec. 6.2.4 and 6.4.7)

    C_lab = N_pos x 8,760 h x w_prov x (1 + 0.25) x (1 + 0.5)                            (33)
    C_maint = 0.05 x FCI                                                                (34)
    C_tax+ins = 0.015 x ISBL                                                            (35)
    C_ovh = 0.65 x (C_lab + C_maint)                                                    (36)

(33): 4.8 operators per shift position cover 8,760 h (Towler Sec. 6.4.7), so one position costs 8,760 h x hourly wage; supervision 25 % of labour, direct salary overhead 40 to 60 % of labour plus supervision (Towler Sec. 6.2.4; 50 % central [assumption]); w_prov: Job Bank NOC 92101 median 2024-2025. N_pos = 3 for both pathways [assumption: Towler's "at least three shift positions"; same number for A and B, so labour cancels in A minus B but not in the absolute cost]. (34): 5 % of FCI (Kassem, F41; Towler gives 3 to 5 % of ISBL). (35): 1 to 2 % of ISBL (Towler), 1.5 % central [assumption]. (36): general plant overhead 65 % of total labour plus maintenance (Towler) [to decide: include or not; it scales the fixed costs by about 1.65]. Rent of land and environmental charges (Towler items 6 and 8) left out [assumption: same site for A and B].

### 9.4 Cost per functional unit

    c_FU = [CRF x FCI + C_lab + C_maint + C_tax+ins + C_ovh] / (cap x 365) + OPEX_var - REV       (CAD/t DM)   (37)

c_FU can be negative (net revenue). The A minus B difference per sample is the cost analogue of the LCA difference in step 13.

---

## 9.5 As implemented (F50)

- Heat supply follows the heat configuration of the row (`sweep_engine.HEAT_CONFIGS`): paper1, HTC and dryer heat as electricity (E_HTC_elec_kWh, E_dryer_heat_kWh), digester heat from the gas boiler; all_ng, all three heat demands from the gas boiler; own_biogas, methane diverted (already subtracted from biomethane_m3), shortfalls from the gas boiler. Gas heat costs 1.0893e-3 GJ gas per MJ heat x CAD/GJ (ecoinvent boiler: 0.0272331 m3/MJ at 40.0 MJ/m3 gross).
- Electricity: filter press and dryer fans (stored, or rebuilt from the sampled press value and 0.085 kWh/kg water), PSA 0.18563 kWh/m3 biomethane (ecoinvent), digester 0.006 kWh/kg inflow, centrifuge 0.003 kWh/kg, fabric filter 0.20 kWh/GJ fuel, plus the electric heat in paper1.
- Revenues: biomethane x 0.0358 GJ/m3 x RNG price; hydrochar heat valued at the province's industrial heat mix, with the LCA credit's datasets and NRCan 2023 weights (F52): p_heat = sum over datasets of weight x gross fuel per MJ heat (ecoinvent 3.12 CA-QC) x fuel price. Natural gas at the province price; oil, coal, coke, propane and wood at US EIA industrial prices (2025 EPM Table 4.5; 2024 SEDS), flagged as proxies. Result, CAD/GJ heat: QC 11.8, ON 11.8, AB 4.7, BC 10.1, NS 12.8, NB 12.5, MB 7.0, SK 6.8 (gas alone: 12.9, 6.9, 2.7, 9.3, 18.5, 16.9, 3.9, 4.9). No gas network in NL, PE, YT: they take the gas price of their heat-mix region (NS and NB mean; BC), F54.
- Water at the city rate, wastewater at the sewer rate (one city per province; None where not found).
- Cost draws: second Latin hypercube (10 dimensions, seed 20261211) paired with sample_id: capital x 0.7 to 1.3 (Towler, +-30 %), digester exponent 0.5 to 0.85, U 300 to 1,500, maintenance 3 to 8 %, discount 5 to 10 %, lifetime 20 to 30 yr, SNCR x 0.2 to 1.0, electricity, gas and wages between their source low and high values. RNG price fixed at the BC cap.
- Step 13b regret: "relative" (F35) with cost divided by the gross cost of the best design (positive even when net cost < 0), or "range" (best 0, worst 1). Both are computed; F35 explains why relative was chosen for the impacts.
- Step 13b design choice, main method (F53): weighted sum of the relative scores, score = w_c x (cost - best cost) / gross cost of the cheapest design + (1 - w_c) / 3 x sum over GWP, human health, ecosystem quality of (impact - best) / |best|, minimum per pathway and cell. Run at w_c = 0.2, 0.5 and 0.8 and reported side by side; relative regret kept as a check. Where a cell has no cost, the weights are renormalised over the impacts. With all weights > 0 the chosen design is on the Pareto front.

## 10. Validation tests (Phase 3, `tests/test_techno_economics.py`)

1. Pressure vessel (eqs. 11 to 13): Towler Example 6.2 column, t_w = 18.7 mm, M_sh = 46,685 kg, Ce = 370,000 USD; horizontal vessel 3 m3, 11 bar: t_w 8 mm, M_sh 636 kg, Ce 12,000 USD (horizontal line a = -15,000, b = 560).
2. Factorial method (eq. 5 to 7): Towler Example 6.2 factor solution, (68,260 USD) x 3.74 = 255,300 USD and (387,640 USD) x 3.2 = 1,240,500 USD.
3. Williams rule and escalation (eq. 1): Khoury SI Table S6 from Medina-Martos (CEPCI 617.0 -> 799.1, 0.6): reactor 566,040, filter press 396,625, HX2 34,845 EUR (within 0.1 %).
4. Annualisation (eq. 2): Lucian and Fiori 2017, 1,773,811 x CRF(5 %, 10) = 229,717 EUR/yr; 832,984 EUR / 5,317 t = 157 EUR/t.
5. Ontario AD curve (eq. 28): 25,000 t/yr (320 m3/d) -> 22.5 M CAD 2009, against "approximately 22 M" (Sanscartier et al. 2012, p. 1240).
6. Medina-Martos Table 5 ratios: OSBL = 0.40 ISBL, D&E = 0.25 (ISBL + OSBL), contingency 0.10.

---

## 11. Decisions needed

| # | Item | Proposal |
|---|---|---|
| 1 | Reactor geometry L = 2 D, one vessel unless out of range | accept, or set L/D = 3 to 5 (tubular reactors); cost falls with slimmer vessels |
| 2 | Heads not costed | accept (Towler note 5) or add 15 % shell mass [no source] |
| 3 | U = 800 W/m2/K for slurry exchangers | accept, range 300 to 1,500 |
| 4 | Belt dryer below one module: Williams 0.6 | accept |
| 5 | Upgrading: Barbera PSA point, 0.6, as ISBL | accept |
| 6 | Dewatering centrifuge: capital left out until a source is found | accept |
| 7 | Labour: 3 shift positions, same for A and B; overhead 50 % | accept |
| 8 | Plant overhead 65 % (Towler item 7) | include or leave out |
| 9 | Taxes and insurance 1.5 % ISBL | accept |
| 10 | Working capital left out | accept |
| 11 | Cost parameters sampled: a second Latin hypercube over prices, exponents, installation factor, U, paired with the 100 existing samples (same sample ids, new seed) | accept, or use central cost values for all samples |
| 12 | Regret in step 13b (below) | choose |
| 13 | Natural gas priced from utility rate schedules for a reference customer, not Statistics Canada (Section 9.2) | accept |
| 14 | Targeted run: B retention time 15 (if ADM1 is stable), 20, 25, 30, 40 d and RT 60, 120, 240 min at 180 °C (Section 12) | decide after this note |

### 11.1 Cost as a fourth objective (steps 13, 13b, 14)

Step 13 (`fair_map`): A wins on cost in a sample if c_FU,A < c_FU,B; share over the 100 samples; robust A >= 80 %, robust B <= 20 % (F31), per capacity scenario.

Step 13b (`design_choice`): Pareto set over four objectives (GWP, human health, ecosystem quality, cost). The current minimax regret is relative to |best| (`_rel_regret`), which breaks for cost: c_FU is near zero or negative in many cells. Options:
- (a) range-normalised regret for all four objectives, r = (f - f_best) / (f_worst - f_best) over the designs of the cell. Scale-free and defined for negative values; changes the step 13b compromises already reported for three impacts.
- (b) relative regret for the three impacts, range-normalised for cost. Mixes two regret definitions in one minimax.
- (c) Pareto set only for cost, no single compromise.

Recommendation: (a), reported with the old three-impact result for comparison. No weighting in any option (ISO 14044).

Step 14: the cost difference is added to the driver analysis and the guide rules as a fourth response.

---

## 12. Pre-check on main_v5: does the cost optimum of B's digester sit inside the grid?

Inputs: main_v5 rows, B, T 180 °C, RT 60 min (B's biomethane does not depend on the HTC design), 100 samples per waste. Biomethane per FU at 30 d and the gain from 30 to 40 d and 40 to 50 d (mean over samples):

| Waste | CH4 at 30 d (m3/t DM) | +30 -> 40 d | +40 -> 50 d |
|---|---|---|---|
| Food waste | 308.8 | 8.3 (6.4 to 10.3) | 5.8 |
| OFMSW | 265.2 | 7.1 (5.5 to 8.9) | 4.9 |
| Sewage sludge | 176.9 | 4.8 (3.5 to 8.7) | 3.2 |
| Dairy manure | 121.2 | 7.2 (4.7 to 10.5) | 4.9 |

Digester cost by (25), (27), (5), (7), (2), (34), central values (n = 0.6, FCI = 6.05 x Ce, CRF 0.0858 + maintenance 0.05), against the gas value at the RNG cap (1.30 CAD/m3, upper bound):

| Waste, capacity | Digester at 30 d (CAD/t DM) | Extra cost 30 -> 40 d | Extra gas value 30 -> 40 d |
|---|---|---|---|
| Food waste, 3.3 / 21.9 / 63 | 196 / 92 / 60 | 37 / 17 / 11 | 10.8 |
| OFMSW, 4.4 / 29.6 / 85 | 175 / 82 / 53 | 33 / 15 / 10 | 9.2 |
| Sewage sludge, 8.8 / 25 / 260 | 132 / 87 / 34 | 25 / 16 / 6.4 | 6.2 |
| Dairy manure, 3.8 / 10.2 / 25.4 | 185 / 125 / 87 | 35 / 24 / 16 | 9.3 |

Reading: on cost alone, going from 30 to 40 d does not pay for itself in any case except the largest food waste and sludge plants, where it breaks even, and only at the RNG cap; at 15 CAD/GJ the gas gain is 40 % of these values. With n = 0.85 the extra cost at medium capacity is 31 to 36 CAD/t DM. The cost optimum of B's retention time is therefore at or below 30 d: the targeted run needs B at 20 and 25 d (and 15 d if ADM1 stays stable for sludge and manure) to show where it lies. The conclusion depends most on the installation factor (6.05): with purchased cost only, 30 to 40 d would pay for itself; it is the first parameter to sample (Section 11, item 11).

Not included: the extra wall heat loss of a larger digester (F38, open item E(2)), and the LCA side (more methane lowers GWP), which pulls the other way: the design choice in step 13b weighs both.

HTC reactor (Section 3): 60 -> 240 min adds about 29 CAD/t DM at 180 °C (food waste A, medium), 180 -> 220 °C adds 8 to 18 CAD/t DM. Residence time is a cost driver of the same size as temperature, so the targeted run should keep RT 120 min.
