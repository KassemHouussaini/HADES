# Techno-economic layer, Phase 1: cost data, sizing inputs, plant capacity

Status: reviewed 2026-12-10 (decisions in Section 0). Companion files: `docs/tea_cost_data.csv` (116 rows, built by `docs/make_tea_csv.py`; columns: unit, item, parameter, value, unit of measure, cost form and coefficients, size parameter and range, exponent, year, cost index, currency, range, source, location in source, status, notes). Status `library` = read from a PDF in the Zotero "TEA" collection; `official` = official public page (government, regulator, utility, central bank) read on 2026-12-10, use authorised by Kassem the same day; `pending` = found on the web, not used until you add or confirm it; `assumption` = needs your decision.

Decisions already taken (log F40): gate fees left out of A against B; costs in 2025 CAD; biomethane at a renewable natural gas offtake price.

## 0. Decisions of 2026-12-10 (log F41)

- HTC reactor: costed as a 304 stainless vertical pressure vessel by shell mass (Towler and Sinnott 2008, Table 6.6, materials factor 1.3, Table 6.5), volume from flow x residence time / fill, wall thickness from the design pressure. Temperature and residence time both act on cost.
- Digester: no published cost curve of the digester tank against volume was found (search 2026-12-10; what exists is whole-plant cost against throughput, Section 5). Medina-Martos vendor point (2,446.7 m3, 241,283 EUR 2019) scaled on volume with 0.6, range 0.5 to 0.85. The 0.6 is also the wet-AD whole-plant exponent of Smith et al. 2021 (citing Sanscartier et al. 2012) and of the NREL waste-to-energy costing; Komilis and Liogkas 2014 fitted 0.72 on five Greek MSW plants. Read on 2026-12-10 (log F42): Tsilemou and Panagiotakopoulos 2006 fitted 0.6 on 16 European AD facilities (whole plant against throughput, 2,500 to 100,000 t/yr, EUR 2003: y = 35,000 x^0.6), which supports the choice. Sanscartier et al. 2012 SI (eq. SI-9) give the Canadian curve C = 706,000 x V^0.6 (CAD 2009, V = slurry at 10 % TS in m3/d, 12,500 to 200,000 t/yr, with pretreatment and CHP): a cross-check computable from the stored HADES feed volume.
- Central values: maintenance 5 % of fixed capital per year, discount rate 7 %, lifetime 25 years; source ranges (3 to 8 %, 5 to 10 %, 20 to 30 years) kept for sensitivity.
- Assumptions 2, 4, 5, 6, 7 of Section 6 accepted as proposed.
- Public official pages may be fetched and used (status `official`), with page, table and date of reading.

Values added under that rule:

| Item | Value | Source |
|---|---|---|
| Exchange rate 2025 | 1.3978 CAD/USD; 1.5782 CAD/EUR | Bank of Canada, annual exchange rates, 2025 column |
| Operator wage, NOC 92101 | median 31.55 (NB, MB) to 41.00 (AB) CAD/h; Canada 38.25 | Job Bank, 2024-2025 reference period, updated 2026-11-18 |
| Electricity, Yukon | 30.94 c/kWh at 65 % load factor (27.60 c/kWh energy + 15.86 CAD/kW-month) | Yukon rate 2160 with riders R and J, effective 2026-04-01 (2026 basis, flagged) |
| RNG offtake, BC regulated maximum | 36.34 CAD/GJ (fiscal 2025/26) | B.C. Reg. 102/2012 s. 9: 31 CAD/GJ in 2021/22 escalated by BC CPI (BC Stats: 132.4 in 2020, 155.2 in 2024) |

The RNG value is a regulatory cap, the most a BC utility may pay, so it is an upper bound on the offtake price; the low end is still open.

Natural gas (F43, F44): industrial price by province from Statistics Canada Table 25-10-0059-01 (download by Kassem), January to December 2025: AB 1.63, NB 2.52, NS 3.09, BC 3.21, QC 4.23, SK 4.25, MB 4.42, ON 6.08 CAD/GJ; none for NL, PE, YT (no gas network). The industrial values are low against the commercial ones (e.g. NS 3.09 against 16.76), which suggests they leave out gas bought from marketers; to check against utility large-volume tariffs before use. The CEPCI 2024 and 2025 values are behind the Chemical Engineering paywall. Accepted (F44): 2023 annual average 797.9 (free Chemical Engineering article) x 1.016 = 810.7, an upper bound since 2024 was below 2023. Natural gas: see the design note, Section 9.2 (F45): Table 25-10-0059-01 is not a price.

Turton 5th edition (2018, added 2026-12-10) confirms the misprint of the 3rd edition: reactor (jacketed agitated) K2 = 0.5320 and leaf filter K2 = 0.6235, both the printed 3rd-edition value + 1; vessel coefficients unchanged.

## 1. Sources read in this phase

Besides the 15 works of Phase 0: Turton et al. 2009 (3rd ed., Appendix A, tables read from the page images), Khoury et al. 2026 Supporting Information (Tables S1 to S8), Medina-Martos et al. 2020 Supplementary Material (Tables S1, S2: cost of every unit with its size), Lauer et al. 2018 (Tables 1, 2), Saari et al. 2016 (Sec. 5.1, Table 5).

## 2. Findings to know before using these sources

1. **Turton 3rd edition, Table A.1, equipment added in that edition (reactors, filters, dryers, mixers, conveyors, ...): the coefficients as printed give a cost that falls with size.** Jacketed agitated reactor: log10 Cp = 4.1052 − 0.4680 log10 V − 0.0005 (log10 V)², so a 35 m3 reactor costs 2,410 USD, and Fig. A.16 is drawn from the same numbers. Saba et al. 2019 (Table 2), citing this edition, use K2 + 1 (0.532 for the reactor, 0.6235 for the leaf filter): the printed values give cost per unit size. Equipment from the 2nd edition (vessels, exchangers, pumps, tanks) is not affected. A 4th or 5th edition would confirm the corrected values; until then those lines are marked "do not use as printed".
2. **Towler & Sinnott 2008, Table 6.6: several a constants are negative** (rotary dryer −7,400, pan dryer −5,300, vacuum drum filter −45,000, the four pressure vessels, steam turbine, field-erected boiler). The raw text extraction drops the sign; the layout extraction and the printed page keep it. Recorded with the sign.
3. **Khoury et al. 2026 Supporting Information, Table S6:** the HX2 base cost 10,726 EUR is a typo for 10,276 (only 10,276 reproduces their 34,845 EUR); the dryer is sized at 500 kg/h in S6 but 60 kg water/h in S5; the main text's gas price "0.005 EUR/m3" contradicts their 14,816 EUR/yr for 3.56 TJ/yr (about 0.15 EUR/m3).
4. **Khoury's equipment costs are Williams' rule with the generic exponent 0.6 applied to Medina-Martos's 2019 costs** (CEPCI 617.0 → 799.1). Reproduced: HTC reactor 566,070 against 566,040 EUR, filter press 396,625 exactly, HX2 34,842 against 34,845. Usable as the validation test of scaling and escalation.
5. **Medina-Martos's HTC reactor (54.24 t/d, 422,032 EUR) and filter press (183,161 EUR) come from Akbari et al. 2019 and Suwelack et al. 2016, the rotary dryer from Erlach 2014; none is in the library.** Their digester (2,446.7 m3, 241,283 EUR) is a vendor price (Assentoft Silo).
6. Medina-Martos used Towler & Sinnott 2013 (2nd ed.); the library has the 2008 1st edition, whose correlation base is January 2006 (CEPCI 478.6), not January 2010 (532.9). Factors may differ slightly between editions.
7. **No source in the library gives a municipal digester cost against volume with a fitted exponent.** Options: Medina-Martos's vendor point with the 0.6 rule (flagged as generic), Towler storage tanks as a proxy (n = 0.6 to 0.7, flagged: no heating, mixing or gas holder), or a new source (Section 5).

## 3. Sizing inventory (requirement 3)

All quantities per functional unit after `fu_factor` (1 t dry matter), as in the sweep rows. "main_v5" = what can be computed from the stored main_v5 rows; "next runs" = after F40 (commit 2fc512f). FUd = functional units per day = capacity (t DM/day).

| Unit | Size set by | Running cost set by | main_v5 | Next runs |
|---|---|---|---|---|
| HTC reactor | V = m_slurry × FUd × RT / (ρ × 24 × 60 × fill); design pressure from T (vapour pressure + gas margin, × safety; Lucian & Fiori 2017, Sec. 3.6: (23 + 10) × 1.5 bar at 220 °C) | heat (heat demands, stored) | A: exact, m_slurry = m_wet × max(1, (1 − WC)/(1 − W)) (`system_builder` step 2). B: exact, m_slurry = HC_dry_mass_kg / (Y_char/100) / (1 − W) (digestate dewatered or diluted to W, `WC_target_dewater = target_moisture_HTC`) | `m_feedstock_effective` |
| HTC heat exchangers (feed/product E1, product cooler E2) | area = Q / (U × ΔT_lm) | none | derivable by calling `heat_integration.htc_duty` and `product_cooler_duty` with the stored and sampled inputs (pure functions) | `Q_HTC_rec_MJ`, `Q_E2_MJ`, `T_feed_HTC_C`, `T_prod1_C`, `T_prod2_C` |
| Filter press | dry solids `HC_dry_mass_kg` (stored) or slurry volume | electricity (press) | exact | + `E_press_kWh` |
| Dryer | water evaporated = HC_wet_yield − HC_dry_yield | heat (stored), fans | exact: water = heat_demand_dryer_MJ / sampled dryer specific heat (MJ/kg water) | `HC_wet_yield`, `dryer_fan_press_kWh` |
| Hydrochar boiler | heat duty from `MJ_hydrochar` | fuel handling, electricity | exact | same |
| Flue gas treatment | flue gas `enduse_V_fluegas_Nm3` | reagents from `enduse_SO2_removed_kg`, `enduse_NOx_removed_kg` | exact | same |
| Ash disposal | none | `enduse_ash_kg` | exact | same |
| Digester A | V = V_in × HRT (V_in = diluted process water) | heat (`Q_heat_AD_MJ`), electricity | **missing**: dilution to 25 kg COD/m3 needs the process-water COD, not stored | `adm1_V_feed_m3`, `m_AD_in_kg`, `dilution_water_PW_m3`, `pw_COD_fed_kg`, `E_elec_AD_kWh` |
| Digester B | V = V_in × HRT, V_in = m_slurry / 1,020 kg/m3 | heat, electricity | exact: m_slurry = max(m_wet, m_dry / 0.10) (`ADM1.translate_feedstock_to_adm1`, 10 % solids) | `adm1_V_feed_m3`, `m_AD_in_kg` |
| Digestate dewatering (B) | digestate flow | electricity (0.003 kWh/kg, assumption in the code) | approximate (digestate = inflow − CH4 − CO2; CO2 not stored, about 5 % of the flow) | `m_cake_dewater_kg`, `m_centrate_dewater_kg`, `E_centrifuge_kWh` |
| Biogas upgrading | raw biogas Nm3/h | electricity (in the LCA), methane loss | **missing** (only `biomethane_m3` stored) | `biogas_m3`, `CO2_mass_AD` |
| Dilution water | m3 | water price | A HTC: exact; A digester: missing; B digester: exact (m_slurry − m_wet) | all stored |
| Wastewater | A: digester effluent; B: HTC process water + centrate (`system_builder` lines 807, 881, 893) | treatment price | A: missing; B: process water exact (`PW_yield`), centrate approximate | derivable exactly from the new keys |
| Revenues | `biomethane_m3`, `MJ_hydrochar` | prices | exact | same |
| Labour, insurance, overheads | plant level (capacity, number of units) | | n/a | n/a |

**Consequence for Phase 3 on main_v5:** Pathway A cannot be fully costed either (its digester and dilution water are missing); Pathway B lacks the upgrading size. A complete cost on main_v5 is therefore not possible for either pathway; the notebook step can cost the HTC side (reactor, exchangers, press, dryer, boiler, flue gas, ash) for both, and the digesters and upgrading only on the next runs. This corrects my earlier statement that A could be costed on main_v5.

## 4. Plant capacity scenarios (requirement 4)

Derived from plant sizes in the library; dry tonnes from the source's own dry basis where given, otherwise with the HADES central moisture of the class (F15: food waste 80 %, OFMSW 73 %, dairy manure 86 %). Small / medium / large are proposals for your decision.

| Waste | Small | Medium | Large | Basis |
|---|---|---|---|---|
| Sewage sludge (t DM/day) | 8.8 | 20.5 to 30.1 | 260 | 3,200 and 95,000 t DS/yr: German sludge incinerators cited by Bagheri & Wetterlund 2023 (Sec. 2.1.2, from Schnell et al. 2020); 7,500 t DS/yr: La China WWTP, Madrid (Medina-Martos 2020, Sec. 2.2); 11,000 t DS/yr for a city of 550,000 at 20 kg DS/person/yr (Bagheri & Wetterlund). Khoury 2026: 21,000 t/yr digested sludge (57.5 t wet/day; about 11.5 t DM/day if the 3,066 t/yr hydrochar is dry, to confirm) |
| Food waste (t DM/day) | 3.3 | 21.9 | 63 (pending) | 6,000 t/yr Humboldt County and 40,000 t/yr Toronto (Moriarty 2013, Table 12); 115,000 t/yr Surrey Biofuel Facility (city of Surrey web page, pending) |
| OFMSW (t DM/day) | 4.4 | 29.6 | 85 (pending) | same plants at 73 % moisture (source-separated organics) |
| Dairy manure (t DM/day) | 3.8 | 10.2 | 25.4 | 750 / 2,000 / 5,000 animal units: quartiles and median of US digester farms (Cowley & Brorsen 2018, Sec. 6); 36.29 kg manure per cow per day (Lauer et al. 2018, Sec. 2.7 and footnote 3, 450 kg cow), wet basis assumed (to confirm) |

Canadian checks still needed: dairy herd sizes by province (Agriculture and Agri-Food Canada, Canadian Dairy Information Centre, farm statistics; pending), Canadian WWTP sludge production (an Ontario study reports 356,265 dry t in 2022 over 548 WWTPs, University of Waterloo thesis, pending), Canadian food waste and OFMSW plants beyond Toronto and Surrey.

Note: `heat_integration.PLANT_CAPACITY_T_DM_PER_DAY = 10` stays a check value behind F_LOSS_AD and is not used as a design value.

## 5. Pending sources (not used until you add or confirm them)

| Needed for | Source | Where |
|---|---|---|
| CEPCI 2024 or 2025 annual average | Chemical Engineering magazine (2025 = 2024 + 1.6 %; values behind the subscriber archive); 810.7 used meanwhile | chemengonline.com; Polytechnique library |
| Natural gas, check of the industrial values | large-volume rate schedules of the gas utilities (Enbridge, Energir, FortisBC, ATCO, SaskEnergy, Manitoba Hydro, Liberty, Eastward), to see whether Table 25-10-0059-01 industrial dollars include the commodity | utility and regulator sites (official) |
| RNG offtake price, low end | Energir RNG rate case, Regie de l'energie R-4008-2017 (a 2019 filing assumed 15 CAD/GJ); the BC cap (36.34 CAD/GJ) is in the table as the high end | Regie docket |
| Flue gas treatment capital and operating cost | US EPA Air Pollution Control Cost Manual, 7th ed.: SCR (2019), SNCR, Wet and Dry Scrubbers for Acid Gas Control (2021) | epa.gov, cost reports and guidance |
| Canadian water, sewer, landfill fees (wages now from Job Bank) | municipal rate schedules; Job Bank | to search |
| Original costs behind Medina-Martos | Akbari et al. 2019 (HTC reactor), Suwelack et al. 2016 (filter press), Erlach 2014 (dryer) | to add to Zotero if we use those lines |

## 6. Assumptions for your decision

1. HTC reactor costed as a 304 stainless vertical pressure vessel by shell mass (Towler Table 6.6, materials factor 1.3), with volume from flow × residence time / fill and wall thickness from the design pressure, so that both T and residence time act on cost. Alternatives: Turton vertical vessel with pressure factor (eq. A.2), or the throughput-based Medina/Khoury point with 0.6 (no T or residence-time effect: unsuitable for the design choice).
2. Fill fraction 75 % and design pressure rule (vapour pressure + 10 bar) × 1.5 from Lucian & Fiori 2017 (single source).
3. Digester capital: Medina-Martos vendor point (2,446.7 m3, 241,283 EUR 2019) with the generic 0.6 exponent, flagged, range 0.5 to 0.85 (implied by the vendor points and Cowley & Brorsen); to replace if a fitted municipal source is found.
4. Installation: Towler Table 6.4 "fluids-solids" factors (total fixed capital = 6.05 × purchased cost) for units priced as purchased equipment; vendor module prices (Bagheri: HTC modules, belt dryer) used as installed and not multiplied again.
5. Location: Towler Table 6.7, Canada (Ontario) = 1.00 relative to the US Gulf Coast (2003), updated with exchange rates as in their eq. 6.17 and Example 6.4.
6. Electricity: Hydro-Québec 2025, medium power 2,500 kW at 65 % load factor as central, 1,000 kW to 5,000 kW as range, city per province as listed in the CSV (Calgary for AB, Regina for SK, St. John's for NL); Yukon pending.
7. Hydrochar heat valued at the avoided fuel cost of the province's industrial heat mix (consistent with the LCA credit); fuel prices per province needed.
8. Maintenance 3 to 8 % of capital (five sources), central to choose; discount rate 5 to 10 %, lifetime 20 to 30 years (sources in the CSV), central to choose.

## 7. Validation tests proposed for Phase 3

1. Williams' rule with CEPCI: reproduce Khoury SI Table S6 from Medina-Martos's costs (reactor, filter press, HX2) to 0.1 %.
2. Factorial chain: reproduce Medina-Martos Table 5 ratios (OSBL = 0.40 ISBL; D&E = 0.25 (ISBL + OSBL); contingency 0.10).
3. Annualization: Lucian & Fiori 2017, TCI 1,773,811 EUR × CRF(5 %, 10 yr) = 229,717 EUR/yr; production cost 832,984 EUR / 5,317 t = 157 EUR/t.
4. Turton 2nd-edition correlation: a vertical vessel with pressure and bare-module factors, checked against Turton's own worked example (Chapter 7) if one matches.
