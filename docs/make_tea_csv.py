"""Builds docs/tea_cost_data.csv (Phase 1 of the techno-economic layer).
Every row was read from the source named in `source` / `location`; status:
  library    = read from a PDF in the user's Zotero "TEA" collection
  official   = official public page (government, regulator, utility, central bank) read on 2026-12-10;
               use authorised by the user on 2026-12-10 ("fetch and use public official pages")
  pending    = found on the web, not yet in the library: do not use until the user confirms
  assumption = no source; listed for the user's decision
usage: python make_tea_csv.py <out.csv>
"""
import csv, sys

COLS = ["id", "unit", "item", "parameter", "value", "uom", "cost_form", "coefficients",
        "size_parameter", "size_unit", "ref_size", "size_min", "size_max", "exponent",
        "year", "cost_index", "currency", "range_low", "range_high",
        "source", "location", "status", "notes"]

T08 = "Towler G., Sinnott R. (2008) Chemical Engineering Design, 1st ed., Butterworth-Heinemann"
TUR = "Turton R. et al. (2009) Analysis, Synthesis and Design of Chemical Processes, 3rd ed., Prentice Hall, ISBN 978-0-13-512966-1"
LF17 = "Lucian M., Fiori L. (2017) Energies 10:211, doi:10.3390/en10020211"
KH26 = "Khoury O., Spatari S., Posmanik R. (2026) Waste Manag. 225:115780, doi:10.1016/j.wasman.2026.115780"
MM20 = "Medina-Martos E. et al. (2020) J. Clean. Prod. 277:122930, doi:10.1016/j.jclepro.2020.122930"
SA19 = "Saba A., McGaughy K., Reza M.T. (2019) Energies 12:630, doi:10.3390/en12040630"
BW23 = "Bagheri M., Wetterlund E. (2023) Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006"
BA19 = "Barbera E. et al. (2019) Renew. Energy 135:663-673, doi:10.1016/j.renene.2018.12.052"
BAU13 = "Bauer F. et al. (2013) Biofuels Bioprod. Bioref. 7:499-511, doi:10.1002/bbb.1423"
LA18 = "Lauer M. et al. (2018) Appl. Energy 222:621-636, doi:10.1016/j.apenergy.2018.04.026"
CB18 = "Cowley C., Brorsen B.W. (2018) Ecol. Econ. 152:347-357, doi:10.1016/j.ecolecon.2018.06.013"
MO13 = "Moriarty K. (2013) NREL/TP-7A30-57082, doi:10.2172/1067946"
BT20 = "Bhatt A.H., Tao L. (2020) Bioengineering 7:74, doi:10.3390/bioengineering7030074"
SAA16 = "Saari J. et al. (2016) Energy 113:574-585, doi:10.1016/j.energy.2016.06.102"
BOC = "Bank of Canada, Annual exchange rates, https://www.bankofcanada.ca/rates/exchange/annual-average-exchange-rates/ (read 2026-12-10)"
JB = "Job Bank (Government of Canada), Wages: Wastewater Treatment Plant Operator in Canada (NOC 92101), https://www.jobbank.gc.ca/marketreport/wages-occupation/20827/ca (wages updated 2026-11-18, read 2026-12-10)"
YEC = "Yukon Energy / ATCO Electric Yukon, Yukon Base Rates with Riders R and J Cross Reference, effective April 1, 2026, https://yukonenergy.ca/media/site_documents/Base_Rates_with_R_and_J_Cross-Reference_effective_April_1__2026.pdf (read 2026-12-10)"
YEC39 = "Yukon Energy, Rate Schedule 39 Industrial Primary, effective 2024-10-01 (YUB Order 2024-13), https://yukonenergy.ca/media/site_documents/2024-10-01_-_Rate_Schedule_39.pdf (read 2026-12-10)"
GGRR = "B.C. Reg. 102/2012 Greenhouse Gas Reduction (Clean Energy) Regulation, s. 2.2(3) and s. 9, consolidation current to 2026-12-01, https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/102_2012 (read 2026-12-10)"
BCCPI = "BC Stats, Consumer Price Index annual averages (CSV), BC Data Catalogue resource 2a88899d-e962-43c5-81a5-438e9ef89b9d, adapted from Statistics Canada, January 2026 (read 2026-12-10)"
TUR5 = "Turton R., Shaeiwitz J.A., Bhattacharyya D., Whiting W.B. (2018) Analysis, Synthesis, and Design of Chemical Processes, 5th ed., Prentice Hall, ISBN 978-0-13-417740-3"
TS06 = "Tsilemou K., Panagiotakopoulos D. (2006) Waste Manag. Res. 24:310-322, doi:10.1177/0734242X06066343"
KL14 = "Komilis D., Liogkas V. (2014) Global NEST J. 16 (journal proof, pages not assigned)"
SM21 = "Smith S.J., Satchwell A.J., Kirchstetter T.W., Scown C.D. (2021) Waste Manag. 128:122-131, doi:10.1016/j.wasman.2021.04.048"
SC59 = "Statistics Canada, Table 25-10-0059-01, Canadian monthly natural gas distribution, Canada and provinces (archived, inactive), release 2026-02-23; CSV downloaded by Kassem 2026-12-10, January-December 2025, all provinces, m3, GJ and dollars (Zotero)"
SMB12 = "Sanscartier D., MacLean H.L., Saville B. (2012) Environ. Sci. Technol. 46:1233-1242, doi:10.1021/es2016268"
HQ25 = "Hydro-Quebec (2025) Comparison of Electricity Prices in Major North American Cities, rates in effect April 1, 2025, ISBN 978-2-555-02337-6"

R = []


def row(**k):
    r = dict.fromkeys(COLS, "")
    r.update(k)
    r["id"] = f"T{len(R) + 1:03d}"
    R.append(r)


TOWF = "Ce = a + b*S^n (purchased, carbon steel unless noted)"
TURF = "log10 Cp = K1 + K2*log10 A + K3*(log10 A)^2 (purchased, carbon steel, ambient pressure)"
TOWIDX = "CEPCI 478.6 (Jan 2006, US Gulf Coast)"
TURIDX = "CEPCI 397 (May-Sep 2001)"

# ------------------------------------------------------------------ HTC reactor
row(unit="HTC reactor", item="Jacketed agitated reactor", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=14000; b=15400; n=0.7", size_parameter="volume", size_unit="m3",
    size_min=0.5, size_max=100, exponent=0.7, year=2006, cost_index=TOWIDX, currency="USD",
    source=T08, location="Table 6.6, p. 320", status="library",
    notes="carbon steel; stainless via materials factor (Table 6.5: 304 ss 1.3); no pressure rating in the correlation")
row(unit="HTC reactor", item="Pressure vessel, vertical, 304 ss", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=-10000; b=600; n=0.6", size_parameter="shell mass", size_unit="kg",
    size_min=90, size_max=124200, exponent=0.6, year=2006, cost_index=TOWIDX, currency="USD",
    source=T08, location="Table 6.6, p. 320 (note 5)", status="library",
    notes="a is negative (minus sign lost in raw text extraction; layout extraction shows it). Shell mass from wall thickness at design pressure: carries both T (pressure) and residence time (volume). Candidate main correlation for the HTC reactor")
row(unit="HTC reactor", item="Process vessel, vertical", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=3.4974; K2=0.4485; K3=0.1074", size_parameter="volume", size_unit="m3",
    size_min=0.3, size_max=520, year=2001, cost_index=TURIDX, currency="USD",
    source=TUR, location="Appendix A, Table A.1 (p. 851 of the PDF)", status="library",
    notes="2nd-edition data (manufacturer survey 2001); pressure factor eq. A.2 and bare module eq. A.4 apply")
row(unit="HTC reactor", item="Process vessel pressure factor", parameter="F_P,vessel", cost_form="F_P = [(P+1)D / (2(850 - 0.6(P+1))) + 0.00315] / 0.0063, P in barg, D in m; F_P = 1 if < 1",
    source=TUR, location="Appendix A, eq. A.2", status="library",
    notes="text quotes S = 944 bar but the equation uses 850; equation used as printed")
row(unit="HTC reactor", item="Bare module, vertical process vessel", parameter="B1, B2", coefficients="B1=2.25; B2=1.82",
    cost_form="C_BM = Cp*(B1 + B2*F_M*F_P)", source=TUR, location="Appendix A, Table A.4, eq. A.4", status="library")
row(unit="HTC reactor", item="Jacketed agitated reactor (3rd-ed. table, as printed)", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=4.1052; K2=-0.4680; K3=-0.0005", size_parameter="volume", size_unit="m3",
    size_min=0.1, size_max=35, year=2001, cost_index=TURIDX, currency="USD",
    source=TUR, location="Appendix A, Table A.1 and Fig. A.16", status="library",
    notes="DO NOT USE AS PRINTED: gives a cost falling with size (35 m3 -> 2,410 USD). Misprint confirmed by the 5th edition (next row): K2 = 0.5320 = printed + 1")
row(unit="HTC reactor", item="Reactor, jacketed agitated (5th ed.)", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=4.1052; K2=0.5320; K3=-0.0005", size_parameter="volume", size_unit="m3", size_min=0.1, size_max=35,
    year=2001, cost_index=TURIDX, currency="USD", source=TUR5, location="Appendix A, Table A.1 (Reactors) and Sec. A.1", status="library",
    notes="corrected coefficients; 3rd-ed. additions (reactors, filters, dryers) priced 2003, normalised to 2001 (CEPCI 397); no pressure or materials factors for these units (Sec. A.1). Cross-check only: main reactor correlation is Towler (F41)")
row(unit="HTC reactor", item="Process vessel, vertical (5th ed. check)", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=3.4974; K2=0.4485; K3=0.1074", size_parameter="volume", size_unit="m3", size_min=0.3, size_max=520,
    year=2001, cost_index=TURIDX, currency="USD", source=TUR5, location="Appendix A, Table A.1 (Process vessels); eq. A.2 text S = 944 bar, E = 0.9",
    status="library", notes="identical to the 3rd edition")
row(unit="HTC reactor", item="Jacketed agitated reaction chamber", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=4.1052; K2=0.532; K3=-0.0005; F_BM=4.00", size_parameter="volume", size_unit="m3",
    year=2016, cost_index="CEPCI 541.7 (2016) for escalation in the source; Turton base 397 (2001)", currency="USD",
    source=SA19, location="Table 2 (and Table 3 for CEPCI)", status="library",
    notes="corrected form of the Turton 3rd-ed. reactor line; carbon steel, no pressure factor")
row(unit="HTC reactor", item="HTC reactor 8 m3, 50 bar, stainless, 220 C / 1 h", parameter="bare module cost", value=436051,
    uom="EUR", size_parameter="volume", size_unit="m3", ref_size=8, year=2015, cost_index="CEPCI 2015 (value not stated)",
    currency="EUR", source=LF17, location="Table 4 and Sec. 3.6 (8 m3, 75 % fill, slurry 920 kg/m3, design P = (23 + 10) x 1.5 bar)",
    status="library", notes="Seider method, USD 2000 -> EUR at 0.87 EUR/USD; single point. Design pressure rule: vapour pressure + 10 bar gas, x 1.5 safety")
row(unit="HTC reactor", item="HTC reactor (continuous)", parameter="purchased cost", value=422032, uom="EUR",
    size_parameter="treating capacity", size_unit="t/day", ref_size=54.24, year=2019, cost_index="CEPCI 617.0 (Feb 2019)",
    currency="EUR", source=MM20, location="Supplementary Material, Table S2", status="library",
    notes="value taken by the authors from Akbari et al. 2019 (not in library); wet throughput basis")
row(unit="HTC reactor", item="HTC reactor (batch)", parameter="bare module cost", value=566040, uom="EUR",
    size_parameter="treating capacity", size_unit="t/day", ref_size=57.5, exponent=0.6, year=2024, cost_index="CEPCI 799.1 (2024)",
    currency="EUR", source=KH26, location="Supporting Information, Tables S5-S6, eq. S1", status="library",
    notes="scaled from Medina-Martos (422,032 EUR at 54.24 t/d, CEPCI 617) with the generic 0.6 rule; reproduced to < 0.1 %: validation candidate")
row(unit="HTC reactor", item="HTC module, C-Green", parameter="installed module cost", value=10e6, uom="EUR/module",
    size_parameter="dewatered sludge throughput", size_unit="t/h", ref_size=2.5, exponent=1.0, year=2022, currency="EUR",
    source=BW23, location="Table 3", status="library",
    notes="vendor quote; includes equipment, piping, electrical, instruments, engineering, building; excludes civil. Modular: cost linear in number of modules")
row(unit="HTC reactor", item="HTC module, TerraNova", parameter="installed module cost", value=3.2e6, uom="EUR/module",
    size_parameter="dewatered sludge throughput", size_unit="t/h", ref_size=2.9, exponent=1.0, year=2022, currency="EUR",
    source=BW23, location="Table 3", status="library", notes="vendor quote, same scope as C-Green line")

# ------------------------------------------------------------------ heat exchangers
for item, co, smin, smax in [("U-tube shell and tube", "a=10000; b=88; n=1.0", 10, 1000),
                             ("Floating head shell and tube", "a=11000; b=115; n=1.0", 10, 1000),
                             ("Double pipe", "a=500; b=1100; n=1.0", 1, 80),
                             ("Plate and frame", "a=1100; b=850; n=0.4", 1, 180)]:
    row(unit="HTC heat exchangers", item=item, parameter="purchased cost", cost_form=TOWF, coefficients=co,
        size_parameter="area", size_unit="m2", size_min=smin, size_max=smax, exponent=co.split("n=")[1],
        year=2006, cost_index=TOWIDX, currency="USD", source=T08, location="Table 6.6, p. 320", status="library")
row(unit="HTC heat exchangers", item="U-tube", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=4.1884; K2=-0.2503; K3=0.1974; B1=1.63; B2=1.66", size_parameter="area", size_unit="m2",
    size_min=10, size_max=1000, year=2001, cost_index=TURIDX, currency="USD", source=TUR,
    location="Appendix A, Tables A.1, A.4", status="library", notes="2nd-edition data; pressure factor Table A.2")
row(unit="HTC heat exchangers", item="Double pipe", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=3.3444; K2=0.2745; K3=-0.0472; B1=1.74; B2=1.55", size_parameter="area", size_unit="m2",
    size_min=1, size_max=10, year=2001, cost_index=TURIDX, currency="USD", source=TUR,
    location="Appendix A, Tables A.1, A.4", status="library")
row(unit="HTC heat exchangers", item="H1-HS shell & tubes (feed preheat)", parameter="purchased cost", value=45724, uom="EUR",
    size_parameter="area", size_unit="m2", ref_size=10.72, year=2019, cost_index="CEPCI 617.0", currency="EUR",
    source=MM20, location="Supplementary Material, Table S2", status="library", notes="from Towler & Sinnott 2013")
row(unit="HTC heat exchangers", item="Heat exchangers H1-H3", parameter="bare module cost", value=32983, uom="EUR",
    year=2015, currency="EUR", source=LF17, location="Table 4", status="library", notes="three units together, sizes not given")

# ------------------------------------------------------------------ filter press
row(unit="Filter press", item="Plate and frame filter", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=76000; b=54000; n=0.5", size_parameter="capacity", size_unit="m3", size_min=0.4, size_max=1.4,
    exponent=0.5, year=2006, cost_index=TOWIDX, currency="USD", source=T08, location="Table 6.6, p. 320", status="library",
    notes="capacity = filter chamber volume; narrow range (0.4-1.4 m3)")
row(unit="Filter press", item="Leaf filter press", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=3.8187; K2=0.6235; K3=0.0176; F_BM=1.80", size_parameter="filter area", size_unit="m2",
    year=2016, currency="USD", source=SA19, location="Table 2", status="library",
    notes="corrected Turton 3rd-ed. form (printed K2 = -0.3765); 5th ed. Table A.1 (Filters, Leaf) prints 3.8187, 0.6235, 0.0176: confirms the correction. 5th ed. plate and frame: 4.2756, 0.3520, 0.0714 (area 0.5-80 m2)")
row(unit="Filter press", item="Solids separator, filter press", parameter="purchased cost", value=183161, uom="EUR",
    size_parameter="solid feed", size_unit="t/yr", ref_size=1301.73, year=2019, cost_index="CEPCI 617.0", currency="EUR",
    source=MM20, location="Supplementary Material, Table S2", status="library", notes="from Suwelack et al. 2016 (not in library)")
row(unit="Filter press", item="Filter press", parameter="bare module cost", value=396625, uom="EUR",
    size_parameter="hydrochar", size_unit="t/yr", ref_size=3066, exponent=0.6, year=2024, cost_index="CEPCI 799.1", currency="EUR",
    source=KH26, location="Supporting Information, Table S6", status="library", notes="scaled from Medina-Martos with 0.6; reproduced")
row(unit="Filter press", item="Filter / centrifuge (decanter)", parameter="bare module cost", value="1359 / 55028", uom="EUR",
    year=2015, currency="EUR", source=LF17, location="Table 4", status="library", notes="sizes not given")

# ------------------------------------------------------------------ dryer
row(unit="Dryer", item="Direct contact rotary dryer", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=-7400; b=4350; n=0.9", size_parameter="area", size_unit="m2", size_min=11, size_max=180,
    exponent=0.9, year=2006, cost_index=TOWIDX, currency="USD", source=T08, location="Table 6.6, p. 319 (note 1)",
    status="library", notes="a is negative")
row(unit="Dryer", item="Belt dryer HUBER BT8", parameter="module cost", value=3e6, uom="EUR/module",
    size_parameter="dewatered sludge throughput", size_unit="t/h", ref_size=2.9, exponent=1.0, year=2022, currency="EUR",
    source=BW23, location="Table 3", status="library",
    notes="vendor quote, belt type (the dryer HADES models: Tanczuk & Kostowski 2021). Heat 850 kWh/t water, electricity 85 kWh/t water (Table 2)")
row(unit="Dryer", item="Direct contact rotary (hydrochar)", parameter="purchased cost", value=199679, uom="EUR",
    size_parameter="not stated (46.58)", year=2019, cost_index="CEPCI 617.0", currency="EUR", source=MM20,
    location="Supplementary Material, Table S2", status="library", notes="from Erlach 2014 (not in library); size unit missing in the table")
row(unit="Dryer", item="Dryer", parameter="bare module cost", value=134524, uom="EUR",
    size_parameter="capacity", size_unit="kg/h", ref_size=500, exponent=0.6, year=2024, cost_index="CEPCI 799.1", currency="EUR",
    source=KH26, location="Supporting Information, Table S6 (base 430,000 at 6,000 kg/h, CEPCI 575.4)", status="library",
    notes="Table S5 gives 60 kg water/h for the same dryer: size basis inconsistent inside the source")
row(unit="Dryer", item="Dryer", parameter="bare module cost", value=131535, uom="EUR", year=2015, currency="EUR",
    source=LF17, location="Table 4", status="library", notes="size not given")

# ------------------------------------------------------------------ hydrochar boiler, flue gas, ash
row(unit="Hydrochar boiler", item="Packaged boiler 15-40 bar", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=4600; b=62; n=0.8", size_parameter="steam", size_unit="kg/h", size_min=5000, size_max=200000,
    exponent=0.8, year=2006, cost_index=TOWIDX, currency="USD", source=T08, location="Table 6.6, p. 319", status="library",
    notes="fuel-fired steam boiler; a solid-fuel (hydrochar) firing and fuel handling surcharge is not in the correlation")
row(unit="Hydrochar boiler", item="Cylindrical furnace", parameter="purchased cost", cost_form=TOWF,
    coefficients="a=53000; b=69000; n=0.8", size_parameter="duty", size_unit="MW", size_min=0.2, size_max=60,
    exponent=0.8, year=2006, cost_index=TOWIDX, currency="USD", source=T08, location="Table 6.6, p. 320", status="library")
row(unit="Hydrochar boiler", item="Boiler", parameter="bare module cost", value=66630, uom="EUR",
    size_parameter="duty", size_unit="kJ/s", ref_size=113, exponent=0.6, year=2024, cost_index="CEPCI 799.1", currency="EUR",
    source=KH26, location="Supporting Information, Table S6 (base 1,662,120 at 76,155 kJ/s, CEPCI 400, 2004; Kubis & Lynd 2023)",
    status="library", notes="natural gas steam boiler for HTC heat, not a solid fuel boiler")
row(unit="Flue gas treatment", item="SNCR / SCR, wet and dry scrubbers", parameter="capital and operating cost equations",
    source="US EPA Air Pollution Control Cost Manual, 7th ed.: SCR chapter (2019), SNCR chapter, Wet and Dry Scrubbers for Acid Gas Control (Section 5, Chapter 1, 2021)",
    location="EPA cost reports and guidance page", status="pending",
    notes="official US source with equations; to download and add. EPA notes the boiler equations are derived for >= 25 MW: extrapolation for 1-5 MW boilers to state")
row(unit="Flue gas treatment", item="Ca(OH)2 / NaOH / NH3 reagent", parameter="price",
    value="140 / 303 / 300", uom="EUR/t", year="2016-2021", currency="EUR", source=BW23, location="Table 3",
    status="library", notes="European prices (Egle et al. 2016; Farago et al. 2021)")
row(unit="Ash disposal", item="Bottom and cyclone ash", parameter="disposal cost", value=50, uom="EUR/t",
    currency="EUR", source=BW23, location="Table 3 (Eboh et al. 2019)", status="library",
    notes="fly ash 120 EUR/t (3 % of ash, hazardous); Canadian landfill fee to find")

# ------------------------------------------------------------------ digesters
row(unit="Digester", item="Digester, reactor tank (Assentoft Silo)", parameter="purchased cost", value=241283, uom="EUR",
    size_parameter="volume", size_unit="m3", ref_size=2446.70, year=2019, cost_index="CEPCI 617.0", currency="EUR",
    source=MM20, location="Supplementary Material, Table S2 (Sc_HTC+AD)", status="library",
    notes="CHOSEN (user, 2026-12-10): vendor point scaled with 0.6 on volume; range 0.5-0.85. No tank-vs-volume curve found in the literature (search 2026-12-10); 0.6 is the exponent fitted by Tsilemou and Panagiotakopoulos 2006 on 16 European AD facilities (whole plant against throughput) and the wet-AD value cited by Smith et al. 2021; 0.72 fitted on 5 planned Greek plants (Komilis and Liogkas 2014); 0.7 assumed for dry AD (Smith et al. 2021). Second point 243,493 EUR at 2,491.73 m3 (Table S1): implied exponent 0.50 over a 2 % size step (not a fitted exponent)")
row(unit="Digester", item="Cone roof tank", parameter="purchased cost", cost_form=TOWF, coefficients="a=5700; b=700; n=0.7",
    size_parameter="capacity", size_unit="m3", size_min=10, size_max=4000, exponent=0.7, year=2006, cost_index=TOWIDX,
    currency="USD", source=T08, location="Table 6.6, p. 320", status="library",
    notes="storage tank, not a digester (no heating, mixing, gas collection): proxy only")
row(unit="Digester", item="Floating roof tank", parameter="purchased cost", cost_form=TOWF, coefficients="a=53000; b=2400; n=0.6",
    size_parameter="capacity", size_unit="m3", size_min=100, size_max=10000, exponent=0.6, year=2006, cost_index=TOWIDX,
    currency="USD", source=T08, location="Table 6.6, p. 320", status="library", notes="proxy only")
row(unit="Digester", item="API fixed roof tank", parameter="purchased cost", cost_form=TURF,
    coefficients="K1=4.8509; K2=-0.3973; K3=0.1445", size_parameter="volume", size_unit="m3", size_min=90, size_max=30000,
    year=2001, cost_index=TURIDX, currency="USD", source=TUR, location="Appendix A, Table A.1", status="library", notes="proxy only")
row(unit="Digester", item="Complete-mix farm digester incl. CHP", parameter="capital cost", cost_form="I = (563*cows + 320864) * escalation",
    size_parameter="dairy cows", size_unit="cows", exponent=1.0, year=2010, currency="USD", source=LA18,
    location="Table 1, eq. 2", status="library", notes="linear with a fixed part; includes CHP unit; covered lagoon and plug flow in eqs. 1, 3")
row(unit="Digester", item="Farm digester fixed cost function", parameter="elasticity of average fixed cost",
    value="-0.413 (herd), -0.147 (volume, not significant)", uom="-", source=CB18, location="Table 4", status="library",
    notes="US dairy and swine digesters, n = 50; implied total-cost exponent on volume ~0.85 if herd held constant (derived, weak)")
row(unit="Digester", item="Food waste AD facilities (whole plant)", parameter="capital per installed capacity",
    value=561, uom="USD/(t/yr)", range_low=266, range_high=836, year="2010-2012", currency="USD", source=MO13,
    location="Table 12 (Toronto 40,000 t/yr, 18 M USD)", status="library",
    notes="whole facility incl. preprocessing and energy; secondary data (ILSR 2010). O&M 40-55 USD/t (EBMUD)")
row(unit="Digester", item="AD cost against scale (sludge, food waste, manure)", parameter="biogas cost", uom="USD/GJ",
    year=2016, currency="USD", source=BT20, location="Figures 6-8; Table 1 scales 0.9-227 wet t/day", status="library",
    notes="figures only (values would be read off charts); cross-check, not an input")

row(unit="Digester", item="AD facilities, source-separated MSW, Europe (fitted)", parameter="initial capital investment",
    cost_form="y = 35,000 x^0.6 (x in t/yr, y in EUR, price level 2003)", exponent=0.6, size_parameter="inflow", size_unit="t/yr",
    size_min=2500, size_max=100000, year=2003, currency="EUR", source=TS06, location="Table 4 (16 facilities) and suggested cost functions table, Fig. 4",
    status="library", notes="whole facility against throughput; operating cost y = 17,000 x^-0.6 EUR/t. Fitted exponent 0.6 supports the digester choice (F41)")
row(unit="Digester", item="Planned MSW AD plants, Greece", parameter="investment cost", cost_form="y = 11268 x^0.72 (x in t/yr, y in EUR 2012)",
    exponent=0.72, size_parameter="MSW inflow", size_unit="t/yr", year=2012, currency="EUR", source=KL14, location="Sec. 3.2, Fig. 2a",
    status="library", notes="n = 5 planned facilities (4 with cost data), R2 = 0.41; unit cost y = 2004 x^-0.51 EUR/t (Fig. 2b); whole plant")
row(unit="Digester", item="Dry AD digester capital (California)", parameter="capital cost", cost_form="C = 15,900 x (facility capacity, t/yr)^0.7",
    exponent=0.7, size_parameter="capacity", size_unit="t/yr", currency="USD", range_low="-20 %", range_high="+20 %", source=SM21,
    location="Table 2 and Sec. 2.3", status="library",
    notes="0.7 assumed for dry batch AD (parallel reactors); wet AD 0.6 citing Sanscartier et al. 2012; calibrated on ZWEDC (43.5 M USD); operating cost excl. labour 5 % of capital")
row(unit="Digester", item="AD facility, Ontario household source-separated organics, electricity", parameter="capital cost", value=22e6, uom="CAD",
    size_parameter="inflow", size_unit="t/yr", ref_size=25000, year=2009, currency="CAD", source=SMB12, location="Discussion, p. 1240 ('approximately $22M' for 25 kt/yr); cost curve in the SI (not in library)",
    status="library", notes="whole facility incl. pretreatment and CHP; consistent with eq. SI-9 (next row): 25,000 t/yr = 320 m3/d -> 22.5 M CAD")
row(unit="Digester", item="AD facility with HSSOW pretreatment, Ontario (cost curve)", parameter="capital cost",
    cost_form="C = 706,000 x V^0.6 (C in CAD 2009; V = degradable waste slurry at 10 % TS, m3/d)", exponent=0.6,
    size_parameter="slurry flow at 10 % TS", size_unit="m3/d", size_min=160, size_max=2564, year=2009, currency="CAD", source=SMB12,
    location="Supporting Information, Sec. 4.1, eq. SI-9 (p. SI-20); land eq. SI-10; Fig. SI-3", status="library",
    notes="AD part from Ghafoori and Flynn 2007 (Trans. ASABE) and Hjort-Gregersen data, with CHP and grid connection; pretreatment from Hartmann et al. (EUR 1-2 M at 12,500 t/yr, low end) scaled with an assumed 0.6. Land: 130,000 CAD/ha x 0.089 x V^0.6 ha. Valid 12,500-200,000 t/yr (1,000 m3/d = 78,000 t/yr). Authors: curve at the upper end of reported data. Maintenance 3 % of capital, personnel 50,000 CAD/person-yr (Table SI-6). Canadian cross-check of the digester line; whole plant against throughput, includes CHP (not in HADES) and pretreatment (FW and OFMSW only)")
row(unit="Digester", item="AD plant, total capital vs inlet flow", parameter="capital cost", cost_form="C = 19.355e6 x (Q/911.054 m3/h)^0.6",
    exponent=0.6, year=2012, currency="USD", source="WaterTAP costing module (anaerobic_digester), stated basis NREL Waste-to-Energy model",
    location="watertap.readthedocs.io, costing/unit_models/anaerobic_digester", status="pending",
    notes="software, not peer reviewed; whole AD plant; cross-check only")

# ------------------------------------------------------------------ upgrading
row(unit="Biogas upgrading", item="PSA", parameter="installation cost", value=723517, uom="EUR",
    size_parameter="raw biogas", size_unit="Nm3/h", ref_size=500, year=2018, currency="EUR", source=BA19,
    location="Table 5", status="library", notes="TCI = 2.36 x installation cost, FCI = TCI/1.30 (Douglas); maintenance 4 % FCI; PWS 687,924, HPC 575,169")
row(unit="Biogas upgrading", item="Conditioning (upgrading)", parameter="capital cost",
    cost_form="I = -0.076*B^2 + 1534.7*B + 1e6", size_parameter="B = hourly biogas production", size_unit="m3/h",
    year=2013, currency="USD", source=LA18, location="Table 1, eq. 10", status="library",
    notes="compression eq. 11: -0.0077*(B*eta)^2 + 122.6*B*eta + 111,872")
row(unit="Biogas upgrading", item="All technologies", parameter="specific investment against capacity",
    source=BAU13, location="Fig. 7", status="library", notes="figure only; similar for all technologies above 1,500 Nm3/h")

# ------------------------------------------------------------------ cost method
for k, v, loc in [("f_er equipment erection", "0.3 / 0.5 / 0.6", "fluids / fluids-solids / solids"),
                  ("f_p piping", "0.8 / 0.6 / 0.2", ""), ("f_i instrumentation", "0.3 / 0.3 / 0.2", ""),
                  ("f_el electrical", "0.2 / 0.2 / 0.15", ""), ("f_c civil", "0.3 / 0.3 / 0.2", ""),
                  ("f_s structures", "0.2 / 0.2 / 0.1", ""), ("f_l lagging and paint", "0.1 / 0.1 / 0.05", ""),
                  ("OS offsites", "0.3 / 0.4 / 0.4", ""), ("D&E design and engineering", "0.3 / 0.25 / 0.2", ""),
                  ("X contingency", "0.1 / 0.1 / 0.1", ""), ("total fixed capital / sum Ce", "6.00 / 6.05 / 4.55", "")]:
    row(unit="Method", item="Installation factors", parameter=k, value=v, uom="fraction of Ce or ISBL", source=T08,
        location="Table 6.4, p. 315", status="library", notes=loc)
row(unit="Method", item="Materials factor", parameter="f_m 304 / 316 stainless", value="1.3 / 1.3", source=T08,
    location="Table 6.5", status="library")
row(unit="Method", item="Location factor", parameter="Canada (Ontario) vs US Gulf Coast", value=1.00, source=T08,
    location="Table 6.7 (2003 basis; update with USD/local currency ratio, eq. 6.17)", status="library",
    notes="Fort McMurray 1.60; local basis in USD")
row(unit="Method", item="Factorial set used for HTC + AD", parameter="Lang factors (fluids-solids), f_m 1.3, location 1.14, maintenance 5 % ISBL, taxes and insurance 2 % ISBL",
    source=MM20, location="Table 3", status="library", notes="Towler & Sinnott 2013 (2nd ed.)")
row(unit="Method", item="Lang factor", parameter="FCI / purchased equipment", value=1.68, source=KH26,
    location="Table 2; Sec. 2.3.1", status="library", notes="low compared with Towler 6.05 (fluids-solids); Khoury costs are bare module already")
row(unit="Method", item="Maintenance", parameter="annual maintenance", value="8 % TDC | 6 % FCI | 5 % ISBL | 4 % FCI | 3 % capital",
    source=f"{LF17} | {KH26} | {MM20} | {BA19} | {BT20}", location="Sec. 3.6.2 | Table 2 | Table 3 | Sec. 3.1 | Sec. 3.3.1",
    status="library", range_low=0.03, range_high=0.08, notes="range across sources")
row(unit="Method", item="Discount rate and lifetime", parameter="i / n",
    value="5 %/10 yr | 10 %/30 yr | 10 %/20 yr | 8 %/20 yr | undiscounted 20 yr | 30 yr straight line",
    source=f"{LF17} | {KH26} | {SA19} | {BW23} | {MM20} | {BT20}", status="library", range_low="5 %", range_high="10 %")
row(unit="Method", item="Chosen central values", parameter="maintenance / discount rate / lifetime", value="5 % of fixed capital / 7 % / 25 yr",
    range_low="3 % / 5 % / 20 yr", range_high="8 % / 10 % / 30 yr", status="assumption",
    notes="chosen by the user on 2026-12-10 inside the source ranges of the two rows above; ranges kept for sensitivity")
row(unit="Method", item="Working capital", parameter="share", value="10 % (FCI + labour) | 15 % FCI | 5 % FCI",
    source=f"{KH26} | {SAA16} | {BT20}", status="library")
row(unit="Method", item="Cost index anchors", parameter="CEPCI",
    value="397 (2001) | 478.6 (Jan 2006) | 532.9 (Jan 2010) | 541.7 (2016) | 617.0 (Feb 2019) | 799.1 (2024)",
    source=f"{TUR} | {T08} | {MM20} SM | {SA19} | {MM20} | {KH26} SI", status="library")
row(unit="Method", item="CEPCI 2018 annual average", parameter="CEPCI", value=603.1, year=2018,
    source="Chemical Engineering, 2018 CEPCI annual average (chemengonline.com; also in the magazine's annual index table: 2017 567.5, 2018 603.1, 2019 607.5)",
    status="official", notes="used to escalate Barbera et al. 2019 upgrading costs, taken as 2018 prices (assumption: the paper states no index)")
row(unit="Method", item="CEPCI 2025 annual average", parameter="CEPCI", value=810.7, range_low=797.9, range_high=810.7, year=2025, source="Chemical Engineering magazine, 2025 annual average (+1.6 % on 2024)",
    location="chemengonline.com, economic indicators", status="assumption",
    notes="index value behind the subscriber archive (article by S. Jenkins, 2026-04-02; teaser gives +1.6 % on 2024 only). Central (assumption proposed 2026-12-10, for Kassem to confirm): 2023 annual average 797.9 (Chemical Engineering, '2023 CEPCI annual average value decreases from previous year', chemengonline.com, free text) x 1.016 = 810.7. The 2024 average is paywalled; it was lower than 2023 (the 2025 article says 2025 reversed two years of decreases), so 810.7 is an upper bound; 2024 monthly values were near 800 (June 2024 prelim. 798.8). Khoury's 799.1 is not the 2024 annual average (it would be an increase over 2023). Checked and rejected 2026-12-10: '780 for 2025' is a fixed assumption in a NYSERDA solicitation, not the index; 'September 2025 final 818.1' not found on any free Chemical Engineering page (the Sept 2025 value was computed with missing BLS data)")
for cur, v25, v24, v23 in [("USD", 1.3978, 1.3698, 1.3497), ("EUR", 1.5782, 1.4818, 1.4597)]:
    row(unit="Method", item=f"Exchange rate 2025, CAD per {cur}", parameter="annual average", value=v25, uom=f"CAD/{cur}",
        year=2025, currency="CAD", range_low=v23, range_high=max(v24, v25), source=BOC, location="annual average table, 2025 column",
        status="official", notes=f"2024 {v24}; 2023 {v23} (same table); range = 2023 to 2025")
row(unit="Method", item="Labour", parameter="operator salary", value="52,700 USD/yr | 22,000 EUR/yr; 4 operators (1 per shift)",
    source=f"{SA19} | {BA19} | {LF17}", location="Table 3 | Sec. 3.1 | Sec. 3.6.2", status="library",
    notes="Canadian wages below (Job Bank)")
for prov, lo, med, hi, src in [("CA", 26.50, 38.25, 52.00, "LFS"), ("NL", 25.00, 35.71, 47.00, "LFS"), ("PE", 25.32, 33.16, 48.75, "SAE"),
                               ("NS", 23.39, 32.23, 37.77, "LFS"), ("NB", 30.29, 31.55, 35.00, "LFS"), ("QC", 24.00, 35.04, 48.30, "LFS"),
                               ("ON", 30.00, 39.60, 53.00, "LFS"), ("MB", 23.61, 31.55, 44.39, "SAE"), ("SK", 22.99, 31.67, 49.72, "SAE"),
                               ("AB", 29.00, 41.00, 52.00, "LFS"), ("BC", 28.80, 36.80, 42.50, "LFS"), ("YT", 26.24, 37.47, 52.44, "SAE")]:
    row(unit="Prices", item=f"Operator wage, {prov}", parameter="hourly wage (median)", value=med, uom="CAD/h",
        range_low=lo, range_high=hi, year="2024-2025", currency="CAD", source=JB, location=f"wage table, {prov} row",
        status="official", notes=f"NOC 92101 water and waste treatment plant operators; low/high = Job Bank low/high; source {'Labour Force Survey' if src == 'LFS' else 'Small Area Estimation (Statistics Canada model)'}; excludes payroll burden")


# ------------------------------------------------------------------ prices
cities = [("QC", "Montreal", 9.71, 8.25, 5.83), ("ON", "Toronto", 17.27, 16.20, 12.80), ("AB", "Calgary", 11.07, 8.82, 8.02),
          ("MB", "Winnipeg", 7.92, 6.68, 6.00), ("SK", "Regina", 12.94, 11.10, 9.57), ("BC", "Vancouver", 9.73, 9.06, 8.42),
          ("NS", "Halifax", 16.61, 15.51, 13.43), ("NB", "Moncton", 15.89, 15.39, 11.13), ("PE", "Charlottetown", 17.28, 16.77, 11.27),
          ("NL", "St. John's", 12.14, 11.59, 11.15)]
for prov, city, p1000, p2500, p5000 in cities:
    row(unit="Prices", item=f"Electricity, {prov} ({city})", parameter="average price excl. taxes", value=p2500, uom="CAD cents/kWh",
        range_low=min(p1000, p2500, p5000), range_high=max(p1000, p2500, p5000), year=2025, currency="CAD", source=HQ25,
        location="Detailed tables, average prices, summary excl. taxes (PDF p. 19)", status="library",
        notes="central = medium power 2,500 kW, 65 % load factor; range = 1,000 kW (56 %) to 5,000 kW (85 %)")
row(unit="Prices", item="Electricity, YT (Yukon integrated grid)", parameter="general service, hydro, non-government (rate 2160) incl. riders R and J",
    value=30.94, uom="CAD cents/kWh", range_low=27.60, range_high=30.94, year=2026, currency="CAD", source=YEC,
    location="General Service Rate Schedules, 2160 Hydro Non-Govt, column 'Base Rate with Rider R & J'", status="official",
    notes="energy block 4 (>20,000 kWh/month) 27.60 c/kWh + demand 15.86 CAD/kW-month; central = 27.60 + 1586/(0.65 x 730) = 30.94 c/kWh at the Hydro-Quebec 65 % load factor (derived); low = energy charge only. 2026 rates (Rider J 100.23 % from 2026-04-01) while other provinces are 2025: flag. Industrial Primary (rate 39: 8.08 c/kWh + 15.94 CAD/kVA, base rates, YEC39) applies only to manufacturing, processing or mining above 1,000 kW")
row(unit="Prices", item="Natural gas, NS", parameter="industrial deliveries by distribution systems, value / energy", value=3.09, uom="CAD/GJ",
    range_low=2.75, range_high=3.74, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 16.76 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, NB", parameter="industrial deliveries by distribution systems, value / energy", value=2.52, uom="CAD/GJ",
    range_low=2.3, range_high=2.94, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 8.92 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, QC", parameter="industrial deliveries by distribution systems, value / energy", value=4.23, uom="CAD/GJ",
    range_low=3.17, range_high=4.93, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 10.92 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, ON", parameter="industrial deliveries by distribution systems, value / energy", value=6.08, uom="CAD/GJ",
    range_low=4.59, range_high=7.28, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 6.31 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, MB", parameter="industrial deliveries by distribution systems, value / energy", value=4.42, uom="CAD/GJ",
    range_low=2.85, range_high=6.95, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 4.87 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, SK", parameter="industrial deliveries by distribution systems, value / energy", value=4.25, uom="CAD/GJ",
    range_low=1.0, range_high=11.16, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 5.74 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, AB", parameter="industrial deliveries by distribution systems, value / energy", value=1.63, uom="CAD/GJ",
    range_low=0.96, range_high=2.06, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 2.16 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, BC", parameter="industrial deliveries by distribution systems, value / energy", value=3.21, uom="CAD/GJ",
    range_low=2.84, range_high=3.57, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 9.73 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, CA", parameter="industrial deliveries by distribution systems, value / energy", value=5.28, uom="CAD/GJ",
    range_low=4.32, range_high=6.21, year=2025, currency="CAD", source=SC59, location="row 'Deliveries to industrial consumers', Gigajoules and Canadian dollars, Jan-Dec 2025",
    status="library", notes="12-month weighted mean (sum of dollars / sum of GJ, 2025); range = monthly min-max. Commercial and institutional, same months: 6.28 CAD/GJ. Industrial values look low for a bundled price (AB 1.58, NB 2.61): may exclude gas bought from marketers and carried by the utility; to check")
row(unit="Prices", item="Natural gas, NL, PE, YT", parameter="industrial price", status="pending",
    source=SC59, notes="no data in the table (no gas distribution network); hydrochar heat value there needs the provincial heat mix fuels (oil, propane, wood)")
row(unit="Prices", item="Renewable natural gas offtake (BC regulated maximum)", parameter="maximum acquisition price, fiscal 2025/26",
    value=36.34, uom="CAD/GJ", range_high=37.11, year=2025, currency="CAD", source=f"{GGRR} | {BCCPI}",
    location="GGRR s. 9(1)(a) 31 CAD/GJ in 2021/22, escalated each April 1 by the previous calendar year's BC CPI change (s. 9(1)(b)); BC CPI 2020 132.4, 2024 155.2, 2025 158.5",
    status="official",
    notes="derived: 31 x 155.2/132.4 = 36.34 (FY 2025/26); 31 x 158.5/132.4 = 37.11 (FY 2026/27). A cap, not a market price: upper bound of what a utility pays. Contracts signed after 2023-12-31 escalate at half the CPI change (s. 9(2)). Low end pending (Regie filing 15 CAD/GJ, 2019, historical). Carbon intensity must be <= 30.8 gCO2e/MJ (s. 8.2(3))")
row(unit="Prices", item="Process water", parameter="price", value="0.49 EUR/t | 1.12 USD/m3 | 0.5 EUR/m3",
    source=f"{MM20} | {SA19} | {BW23}", status="library", notes="no Canadian value yet")
row(unit="Prices", item="Wastewater treatment", parameter="price", value="13.7 EUR/t | 0.74 USD/t | 1 EUR/m3 (condensate)",
    source=f"{LF17} | {SA19} | {BW23}", status="library", notes="no Canadian value yet; spread is 20x")
row(unit="Prices", item="Natural gas, ON (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=6.32, uom="CAD/GJ",
    range_low=5.75, range_high=6.96, year=2025, currency="CAD", source="Enbridge Gas EGD zone, Rate 6 (OEB EB-2025-0244, Exhibit F, Tab 1, Sch. 1, App. A; Oct 2025)", status="official",
    notes="39.08 MJ/m3; full sales service; 5.75 with Rider C (-2.2248 c/m3), 6.56 with Dawn charge; July 2025 rates 6.71 (6.96 with Dawn); delivery only 1.82-1.95. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, QC (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=11.86, uom="CAD/GJ",
    range_low=8.97, range_high=12.47, year=2025, currency="CAD", source="Energir, Conditions of Service and Tariff as of 1 Oct 2025, rate D1 (art. 11.1.2.1, 12.1.2.1.1, 13.1.2, 14.2.2, 15.1.2.1)", status="official",
    notes="37.89 MJ/m3; supply 16.785 + transport 2.311 + load balancing 1.640-6.290 + distribution 13.26 c/m3; central includes the cap-and-trade charge (CTEAS 8.587 c/m3) paid by non-emitter customers; 8.97-10.20 without it. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, BC (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=8.52, uom="CAD/GJ",
    range_low=8.33, range_high=8.72, year=2025, currency="CAD", source="FortisBC Energy, Rate 3 Large Commercial, business rates page (Wayback copies 2025-06-19 and 2025-11-07)", status="official",
    notes="basic 4.3526 CAD/day, delivery 4.799, storage and transport 1.257 (Jan) / 1.648 (Jul), cost of gas 2.230 CAD/GJ; Rate 5 (likely class at this size) 2025 not found; BC carbon tax Jan-Mar excluded. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, AB (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=2.46, uom="CAD/GJ",
    range_low=1.27, range_high=3.94, year=2025, currency="CAD", source="ATCO Gas North, High Use delivery, 2025 interim rate schedules (AUC Decision 29299-D01-2024, App. 3) + AUC historic default supply (DERS) gas rates 2025", status="official",
    notes="delivery 0.547 CAD/GJ (fixed 7.214/day, demand 0.177 + Rider T 0.283 CAD/GJ/day of billing demand); commodity = DERS monthly average 1.918 CAD/GJ, a proxy (default supply likely closed to this size); range = monthly. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, SK (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=4.47, uom="CAD/GJ",
    range_low=4.47, range_high=5.21, year=2025, currency="CAD", source="SaskEnergy business rates (effective 1 Oct 2023, unchanged in a June 2025 document), Small Industrial full service", status="official",
    notes="0.03950 GJ/m3 (stated); basic 226.50/month, delivery 0.0507/0.0446 CAD/m3, commodity 0.1264 CAD/m3; 1e6 m3 is above the class ceiling (970,000 m3) and the class is closed; Large Commercial gives 5.21. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, MB (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=3.61, uom="CAD/GJ",
    range_low=2.99, range_high=4.1, year=2025, currency="CAD", source="Manitoba Hydro (Centra), Schedule of Sales and Transportation Services and Rates, High Volume Firm sales, App. A base rates plus riders (Board Orders 129/24, 12/25, 55/25, 105/25, 138/25)", status="official",
    notes="0.038 GJ/m3 assumed (schedule gives none); demand charge at 100 % load factor (lower bound); range = rates of each 2025 period annualised. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, NB (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=15.52, uom="CAD/GJ",
    range_low=12.93, range_high=16.73, year=2025, currency="CAD", source="Liberty Utilities (Gas New Brunswick), Handbook of Rates, 1 Jan 2025, Contract General Service + Liberty utility gas rate history 2025", status="official",
    notes="contract demand 19.89 CAD/GJ-month, volume 5.8559 (Sep-Apr) / 1.9625 (May-Aug) CAD/GJ, commodity 2025 average 10.31 CAD/GJ; range = monthly. Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Natural gas, NS (utility rate schedule)", parameter="all-in price, 1,000,000 m3/yr, 2025", value=17.01, uom="CAD/GJ",
    range_low=16.69, range_high=18.03, year=2025, currency="CAD", source="Eastward Energy, monthly rate tables 2025 (NSUARB M10960), General Service", status="official",
    notes="central without the federal carbon charge (4.095 CAD/GJ Jan-Mar, zero from April); 18.03 with it; 16.69 without carbon and municipal tax; July gas cost assumed equal to June and August (image PDF). Computed from the printed rates (arithmetic in log F45, F48), not printed by the utility; federal fuel charge (Jan-Mar 2025) excluded unless stated; taxes and franchise fees excluded")
row(unit="Prices", item="Water and wastewater, non-residential, Toronto (ON)", parameter="volumetric rate", value=4.6872, uom="CAD/m3", currency="CAD", source="City of Toronto, 2025 water rates (effective 1 Jan 2025)", status="official",
    notes="combined water and wastewater rate (block 1, <= 5,000 m3; block 2 3.2809 for the Industrial Water Rate Program); surcharges: BOD 0.64, TSS 0.70, TP 2.24, TKN 1.43 CAD/kg (2025 Interim Water and Wastewater Service Fees, App. B)")
row(unit="Prices", item="Water, non-residential, Calgary (AB)", parameter="volumetric rate", value=1.5173, uom="CAD/m3", currency="CAD", source="City of Calgary, Water rates and billing (business)", status="official",
    notes="25 mm meter; 1.4453 for 150 mm; plus service charge 30.69 CAD/30 days")
row(unit="Prices", item="Wastewater, non-residential, Calgary (AB)", parameter="volumetric rate", value=2.4272, uom="CAD/m3", currency="CAD", source="City of Calgary, Water rates and billing (business)", status="official",
    notes="on 90 % of water use; service 24.54 CAD/30 days; surcharge R = 0.1443 B + 0.1147 S + 0.1947 G (c/m3, mg/L above 300/300/100)")
row(unit="Prices", item="Water, Winnipeg (MB)", parameter="volumetric rate", value=2.09, uom="CAD/m3", currency="CAD", source="City of Winnipeg, 2025 Fees and Charges Schedule (effective 1 Jan 2025)", status="official",
    notes="daily basic charge 0.77-14.54 CAD/day by meter size")
row(unit="Prices", item="Sewer, Winnipeg (MB)", parameter="volumetric rate", value=3.47, uom="CAD/m3", currency="CAD", source="City of Winnipeg, 2025 Fees and Charges Schedule (effective 1 Jan 2025)", status="official",
    notes="overstrength: TSS 1.60, BOD 1.50, TP 29.00, TN 6.85 CAD/kg; a 4.40 rate from 1 Apr 2025 seen only in a search snippet (unverified)")
row(unit="Prices", item="Industrial discharge flow charge, Vancouver Sewerage Area, Metro Vancouver (BC)", parameter="volumetric rate", value=0.21, uom="CAD/m3", currency="CAD", source="Metro Vancouver, Waste discharge permit fees, 2025 usage charges", status="official",
    notes="BOD 0.13, TSS 2.20 CAD/kg; City of Vancouver water and sewer rates not reachable (403)")
row(unit="Prices", item="Water, non-residential volumetric, Montreal (QC)", parameter="volumetric rate", value=0.105, uom="CAD/m3", currency="CAD", source="Ville de Montreal, Immeubles non residentiels: tarification volumetrique de l'eau (2025 example)", status="official",
    notes="above a 1,000 m3 non-billable threshold; full 2025 grid and sewer rate not found")
row(unit="Prices", item="Water, Halifax (NS)", parameter="volumetric rate", value=1.596, uom="CAD/m3", currency="CAD", source="Halifax Water, NSERBT Board Order M12257", status="official",
    notes="2026 rate (1.722 from 1 Apr 2026); 2025 not found")
row(unit="Prices", item="Wastewater, Halifax (NS)", parameter="volumetric rate", value=2.425, uom="CAD/m3", currency="CAD", source="Halifax Water, NSERBT Board Order M12257", status="official",
    notes="2026 rate (2.591 from 1 Apr 2026); 2025 not found")
row(unit="Prices", item="Water, Regina (SK)", parameter="volumetric rate", value=2.74, uom="CAD/m3", currency="CAD", source="City of Regina, utility rates page", status="official",
    notes="2026 rate; 2025 not found")
row(unit="Prices", item="Sewer, Regina (SK)", parameter="volumetric rate", value=2.42, uom="CAD/m3", currency="CAD", source="City of Regina, utility rates page", status="official",
    notes="2026 rate; 2025 not found")
row(unit="Ash disposal", item="Landfill tipping fee, Toronto (ON)", parameter="general waste", value=183.0, uom="CAD/t", currency="CAD", source="City of Toronto, 2025 Solid Waste Rates and Fees, drop-off depots, garbage", status="official",
    notes="per tonne over 100 kg; no ash-specific fee found")
row(unit="Ash disposal", item="Landfill tipping fee, Winnipeg (MB)", parameter="general waste", value=97.0, uom="CAD/t", currency="CAD", source="City of Winnipeg, 2025 Fees and Charges Schedule, Brady Road", status="official",
    notes="special waste 201 CAD/t; no ash-specific fee found")
row(unit="Ash disposal", item="Landfill tipping fee, Metro Vancouver (BC)", parameter="general waste", value=153.0, uom="CAD/t", currency="CAD", source="Metro Vancouver, 2025 Garbage and Recycling Fees", status="official",
    notes="1-7.99 t loads; 175 below 1 t, 127 from 8 t; special handle waste 295 CAD/t; no ash-specific fee found")
row(unit="Ash disposal", item="Landfill tipping fee, Calgary (AB)", parameter="general waste", value=113.0, uom="CAD/t", currency="CAD", source="City of Calgary, landfill commercial rates", status="official",
    notes="2026 rate (2025 not shown); industrial waste 170, asbestos 220 CAD/t; no ash-specific fee found")
row(unit="Prices", item="Water and sewer, Vancouver (BC)", parameter="volumetric rates", value="water 3.936 / 4.934 CAD per 100 ft3 (1.390 / 1.742 CAD/m3); sewer 7.545 CAD per 100 ft3 (2.665 CAD/m3)",
    currency="CAD", source="City of Vancouver, By-law No. 14203 (2025 water rates); 2025 Annual Review of Sewer Rates (RTS 16421, Council 2024-12-03)", status="official",
    notes="read through search extracts (vancouver.ca returned 403); water Oct 16-Apr 30 / May 1-Oct 15, time-weighted 1.552 CAD/m3; 100 ft3 = 2.83168 m3")
row(unit="Prices", item="Water and sewer, Charlottetown (PE)", parameter="volumetric rates", value="water 0.449; sewer 1.081", uom="CAD/m3",
    currency="CAD", source="Charlottetown Water and Sewer Utility, 2025 Water and Sewer Rates (effective 2025-04-01)", status="official")
row(unit="Prices", item="Water and sewer, Moncton (NB)", parameter="volumetric rates", value="water 1.579; sewer 0.646 + wastewater treatment 0.95 (0-1,200 m3/month)", uom="CAD/m3",
    currency="CAD", source="City of Moncton, Pay Your Water and Wastewater Bill (page has no year; By-law A-1324.2 not reachable)", status="official",
    notes="may be the 2026 rate (an earlier page version showed 1.553)")
row(unit="Prices", item="Water and sewer where not found (QC sewer; NL, YT)", parameter="mean of the cities found", value="water 1.813; sewer 2.344", uom="CAD/m3",
    status="assumption", notes="Kassem, log F51: quick search, then averages. St. John's and Whitehorse not found; Montreal has no volumetric sewer charge on its page")
row(unit="Flue gas treatment", item="SNCR (urea), industrial boilers", parameter="capital and reagent equations",
    cost_form="TCI = 1.3 (SNCR + BOP); oil/gas: SNCR = 147,000 [(Q_B/NPHR) HRF]^0.42 ELEVF RF; BOP = 213,000 (Q_B/NPHR)^0.33 (NOx removed lb/h)^0.12 RF (eqs. 1.35-1.37)",
    year=2016, currency="USD", source="US EPA (2019) Air Pollution Control Cost Manual, 7th ed., Sec. 4 Ch. 1, Selective Noncatalytic Reduction (rev. 2019-04-25)",
    location="eqs. 1.13-1.21 (NSR, urea use), 1.31-1.37 (capital), 1.38-1.55 (annual); maintenance 1.5 % TCI; urea 50 % 1.66 USD/gal (2016 example)", status="official",
    notes="USED (log F49): coal-fired industrial form (eqs. 1.31-1.34) with HRF = CoalF = BTF = ELEVF = 1, RF = 0.84 (new); valid for industrial boilers >= 250 MMBtu/h (73 MW); HTC boilers are 0.1-10 MW: extended down as Kassem decided after no small-boiler source was found; EPA notes costs per kW rise sharply below 50 MW. 2016 USD (CEPCI 541.7). Urea 1.66 USD/gal of 50 % solution = 0.771 USD/kg urea")
row(unit="Flue gas treatment", item="SCR, industrial oil/gas boilers", parameter="capital",
    cost_form="TCI = 10,530 (1,640/Q_B)^0.35 Q_B ELEVF RF (gas, eq. 2.53); 7,850 (2,200/Q_B)^0.35 Q_B (oil, eq. 2.52)", year=2016, currency="USD",
    source="US EPA (2019) Air Pollution Control Cost Manual, 7th ed., Sec. 4 Ch. 2, Selective Catalytic Reduction (June 2019)", status="official",
    notes="valid 205-4,100 MMBtu/h (gas); maintenance 0.5 % TCI; ammonia 29 % 0.293 USD/gal (2016); far outside the HTC boiler range")
row(unit="Flue gas treatment", item="Acid gas (SO2) control", parameter="capital",
    source="US EPA (2021) Air Pollution Control Cost Manual, 7th ed., Sec. 5 Ch. 1, Wet and Dry Scrubbers for Acid Gas Control", status="official",
    notes="spray dryer absorber valid >= 50 MW (about 1,000 USD/kW below), wet FGD >= 100 MW (about 900 USD/kW below), 2016 USD; dry sorbent injection not covered; no small-boiler equation")
row(unit="Flue gas treatment", item="Fabric filter (also serves dry sorbent)", parameter="investment",
    cost_form="I = (ci_f + ci_v/bs) v (1 + r); ci_f EUR/kWth, ci_v kEUR, bs MWth: 0-5 MWth 21.5/0; 5-50 MWth 11.0/52.3; > 50 MWth 7.9/212.1",
    size_parameter="boiler thermal input", size_unit="MWth", year=1995, cost_index="CEPCI 381.1 (1995)", currency="EUR",
    source="Klimont Z., Cofala J., Bertok I., Amann M., Heyes C., Gyarfas F. (2002) Modellierung von Feinstaubemissionen in Europa, Umweltbundesamt UBA-FB 299 43 249 (IIASA RAINS-PM)",
    location="Sec. 4.2, eq. 4.1, Table 4.1 (printed p. 125)", status="official",
    notes="fixed O&M 1 % of investment; electricity 0.20 kWh/GJ fuel; coefficients from Rentz et al. 1996, uncertainty up to 30 %; worked example 30 MWth, v 1.2 -> 15.3 EUR/kWth (reproduced in tests); v = 1 and location Germany used (assumptions, log F49)")
row(unit="Flue gas treatment", item="SNCR on biomass boilers (vendor)", parameter="investment", value="50,000-180,000 (3-7 MW); 200,000-700,000 (> 7 MW)", uom="EUR",
    source="Larguier J. (Prossergy), Reduction of NOx emissions of medium combustion plants using biomass, 11th TFTEI annual meeting, 8 Oct 2025 (slides)",
    status="pending", notes="vendor presentation, not peer reviewed: cross-check only. The EPA SNCR equations extended down give about 3 to 5 times more (1.3 M CAD at 3.3 MW): EPA is kept as decided (log F49) and this is the lower bound for sensitivity. SNCR said to be difficult below about 7 MW (short residence time)")
row(unit="Method", item="CEPCI 1995 and 2016", parameter="CEPCI", value="381.1 (1995); 541.7 (2016)",
    source="Chemical Engineering, CEPCI table (CEPCI_2002.pdf, chemengonline.com) for 1995; Chemical Engineering annual index table and Saba et al. 2019, Table 3 for 2016",
    status="official", notes="1995 escalates the RAINS fabric filter costs; 2016 the EPA SNCR costs")
row(unit="Digestate dewatering", item="Decanter centrifuge (continuous scroll solid bowl)", parameter="purchased cost",
    cost_form="Cp = 68,040 S^0.50 (S = solids, short tons/h; 2 to 40; CE 567)", exponent=0.5,
    size_parameter="solids", size_unit="US short ton/h", size_min=2, size_max=40, cost_index="CE 567", currency="USD",
    source="Seider W.D., Lewin D.R., Seader J.D., Widagdo S., Gani R., Ng K.M. (2017) Product and Process Design Principles, 4th ed., Wiley",
    location="Table 16.32 (printed p. 484), Centrifuges, continuous scroll solid bowl; f.o.b., 304 stainless", status="library",
    notes="pusher: 170,100 S^0.30 (1-20). HADES digestate solids (0.1-1 t/h) are below 2 ton/h: the 2 ton/h cost is kept (log F49), since the EPA 2000 point shows small units are not cheaper")
row(unit="Digestate dewatering", item="Centrifuge, sludge dewatering", parameter="purchased and installed cost", value=215000, uom="USD",
    size_parameter="dry solids", size_unit="kg/h", ref_size=42.5, currency="USD",
    source="US EPA (2000) Biosolids Technology Fact Sheet: Centrifuge Thickening and Dewatering, EPA 832-F-00-053", location="Costs section",
    status="official", notes="750 lb solids/day in an 8 h shift (about 42.5 kg DS/h): about 215,000 USD; installed in an existing building with polymer feed and odour control about 650,000 USD; cost year not stated (about 2000); O&M 65-209 USD/dry ton")
row(unit="Method", item="Natural gas boiler of the LCA", parameter="gas per MJ heat", value=0.0272331, uom="m3/MJ",
    source="ecoinvent 3.12 cut-off, heat production, natural gas, at boiler condensing modulating >100kW (CA-QC; same value Europe without Switzerland); natural gas, high pressure (CA) heating value gross 40.0, net 36.0 MJ/m3 (Meili et al. 2022)",
    status="library", notes="1.0893 MJ gas (gross) per MJ heat; gas billed on gross GJ, so heat from gas costs 1.0893e-3 x CAD/GJ per MJ (log F50)")
row(unit="Method", item="PSA upgrading electricity", parameter="electricity per m3 biomethane", value=0.18563, uom="kWh/m3",
    source="ecoinvent 3.12 cut-off, biogas purification to biomethane by pressure swing adsorption (RoW), sum of its electricity inputs", status="library",
    notes="the LCA scales this dataset by biomethane_m3 (system_builder.build_biogas_upgrading_exchanges)")
row(unit="Method", item="Hydrochar boiler efficiency", parameter="heat delivered / fuel (gross)", value=0.760,
    source="hydrochar_enduse.py header: ecoinvent heat production, at hard coal industrial furnace 1-10MW (CA-QC), 0.04325 kg coal/MJ, HHV 30.42 MJ/kg", status="library",
    notes="MJ_hydrochar is heat delivered; flue gas treatment is sized on fuel input = MJ_hydrochar / 0.760 (log F50); the boiler line is sized on heat duty")
row(unit="Prices", item="Hydrochar heat", parameter="valuation", value="natural gas avoided in the LCA gas boiler (log F50); province heat mix pending fuel prices",
    status="assumption", notes="consistent with the LCA credit (D5, F27); needs fuel prices per province (coal, natural gas, oil, wood)")

# Hydrochar heat at the province heat mix (Kassem, log F52): US proxies, flagged.
EPM45 = "US EIA, Electric Power Monthly, Table 4.5 Receipts, Average Cost, and Quality of Fossil Fuels: Industrial Sector (table_4_05.xlsx)"
SEDS = "US EIA, State Energy Data System, Prices in dollars per million Btu, industrial sector, United States"
for it, v, yr, src, loc in (
        ("Petroleum liquids (distillate + residual) received by industrial plants", 16.88, 2025, EPM45, "Annual Totals 2025 (final), Petroleum Liquids, Average Cost"),
        ("Coal received by industrial plants", 2.89, 2025, EPM45, "Annual Totals 2025 (final), Coal, Average Cost"),
        ("Coal coke, imports", 14.03, 2024, SEDS, "2024 row, Coal coke Imports"),
        ("Hydrocarbon gas liquids (propane, LPG)", 8.63, 2024, SEDS, "2024 row, HGL"),
        ("Wood and waste", 3.09, 2024, SEDS, "2024 row, Wood and waste")):
    row(unit="Prices", item=f"Heat-mix fuel proxy: {it} (US)", parameter="delivered price, gross basis", value=v, uom="USD/MMBtu",
        year=yr, currency="USD", source=src, location=loc, status="official",
        notes="US proxy for Canadian industry (no official Canadian 2025 price); Kassem, log F52; x 1.3978 CAD/USD / 1.055056 GJ/MMBtu")
row(unit="Prices", item="Heat-mix fuel per MJ heat (ecoinvent 3.12 CA-QC heat datasets of the LCA)", parameter="gross fuel input",
    value="HFO 1.124; LFO 1.105; propane 1.141; hard coal 1.316; coke 1.316; wood CHP (heat, allocated) 0.797", uom="MJ fuel (gross) per MJ heat",
    source="ecoinvent 3.12 cut-off, exchange amounts x 'heating value, net' (propane: gross 50.38 MJ/kg); wood LHV oven-dry 19.1 MJ/kg from the comment of 'heat production, softwood chips from forest, at furnace 5000kW, state-of-the-art 2014' (CH)",
    status="assumption", notes="net to gross x 1/0.95 (IEA/OECD/Eurostat 2005, used for coal in hydrochar_enduse), extended to oil, coke and wood (assumption); wood priced on the LCA's allocated input")

row(unit="Prices", item="Natural gas where there is no network (NL, PE, YT)", parameter="price borrowed from the heat-mix region",
    value="NL, PE 16.27 (mean of NS 17.01 and NB 15.52; range 12.93-18.03); YT 8.52 (BC; range 8.33-8.72)", uom="CAD/GJ",
    currency="CAD", status="assumption",
    notes="log F54: the LCA burns natural gas there (NG boiler; gas in the ATL and BC_TER heat mixes); a real plant would burn oil or propane")

w = csv.DictWriter(open(sys.argv[1], "w", newline="", encoding="utf-8"), fieldnames=COLS)
w.writeheader()
w.writerows(R)
print(len(R), "rows")
