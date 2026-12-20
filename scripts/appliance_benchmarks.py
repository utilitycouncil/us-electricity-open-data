"""2020 RECS age cohorts and current Energy Star reference values (separate metrics)."""
from build_vault import ROOT, OUT, SOURCES, DATE, get
import json
import pandas as pd
import numpy as np

MICRO="https://www.eia.gov/consumption/residential/data/2020/csv/recs2020_public_v7.csv"
BOOK="https://www.eia.gov/consumption/residential/data/2020/xls/RECS%202020%20Codebook%20for%20Public%20File%20-%20v7.xlsx"
GUIDE="https://www.energystar.gov/sites/default/files/2024-08/2024%20Quick%20Reference%20Guide%20for%20Promoting%20ES%20Certified%20Products.pdf"
HVAC="https://www.energystar.gov/saveathome/heating-cooling/replace"
HP="https://www.energystar.gov/products/air_source_heat_pumps/key-product-criteria"
AC="https://www.energystar.gov/sites/default/files/2025-01/ENERGY%20STAR%20Version%206.2%20Central%20Air%20Conditioner%20and%20Heat%20Pump%20Final%20Specification.pdf#page=7"
FURNACE="https://www.energystar.gov/products/furnaces/key_product_criteria"
WATER="https://www.energystar.gov/products/water_heaters/residential_water_heaters_key_product_criteria"
features=[
 ("Top-freezer refrigerator","AGERFRI1","KWHRFG1","kWh/year",{"TYPERFR1":3,"SIZRFRI1":[2,3]},{"value":360,"unit":"kWh/year","description":"ENERGY STAR typical top-freezer refrigerator","sourceUrl":GUIDE+"#page=14","period":"2024 guide"}),
 ("Side-by-side refrigerator","AGERFRI1","KWHRFG1","kWh/year",{"TYPERFR1":2,"SIZRFRI1":[3,4]},{"value":630,"unit":"kWh/year","description":"ENERGY STAR typical side-by-side refrigerator","sourceUrl":GUIDE+"#page=14","period":"2024 guide"}),
 ("Separate freezer","AGEFRZR","KWHFRZ","kWh/year",{"NUMFREEZ":1,"SIZFREEZ":2},{"value":215,"unit":"kWh/year","description":"ENERGY STAR typical chest freezer; upright reference 395 kWh/year","sourceUrl":"https://www.energystar.gov/products/freezers","period":"page checked "+DATE,"uprightKwhYear":395}),
 ("Dishwasher","AGEDW","KWHDWH","kWh/year",{},{"value":240,"unit":"kWh/year","description":"maximum ENERGY STAR standard dishwasher test consumption at 215 cycles/year; includes water heating; not RECS machine-only metric","sourceUrl":"https://www.energystar.gov/products/dishwashers/key_product_criteria","period":"criteria effective 2023-07-19"}),
 ("Clothes washer","AGECWASH","KWHCW","kWh/year",{},{"value":105,"unit":"kWh/year","description":"LG WM5700H*A, 4.5 cu ft certified test energy; test boundary differs from RECS machine end use","sourceUrl":"https://www.energystar.gov/productfinder/product/certified-clothes-washers/details/2472838/export/pdf/download","period":"captured 2026-11-02","epaLaundryCostOldUSDPerYr":310,"epaLaundryCostNewUSDPerYr":130,"epaCostSourceUrl":GUIDE+"#page=12"}),
 ("Electric clothes dryer","AGECDRYER","KWHCDR","kWh/year",{"DRYRFUEL":5},{"value":607,"unit":"kWh/year","description":"LG DLE6100*, 7.3 cu-ft electric vented certified; standard test cycle, usage may differ","sourceUrl":"https://www.energystar.gov/productfinder/product/certified-clothes-dryers/details/2403712/export/pdf/download","period":"captured 2026-12-02","cefLbPerKwh":3.94}),
 ("Central air conditioning","ACEQUIPAGE","KWHCOL","kWh/year",{"ACEQUIPM_PUB":1,"ACEQUIPAUXTYPE_PUB":0,"COOLAPT":0},{"value":15.2,"unit":"SEER2 (Btu/Wh) minimum","description":"ENERGY STAR CAC split system minimum; up to 20% heating/cooling cost reduction for replacement of >10-year-old systems in EPA guidance","sourceUrl":AC,"period":"version 6.2, 2025","replacementGuidanceSourceUrl":HVAC,"guidanceSavingsUpToPct":20}),
 ("Central heat pump","EQUIPAGE","KWHSPH","kWh/year",{"EQUIPM":4,"FUELHEAT":5,"EQUIPAUX":0},{"value":7.8,"unit":"HSPF2 (Btu/Wh) minimum","description":"ENERGY STAR split HP; 15.2 SEER2; ducted cold climate HSPF2 >=8.1","sourceUrl":HP,"period":"page checked "+DATE,"coldClimateHSPF2Min":8.1}),
 ("Natural gas furnace","EQUIPAGE","BTUNGSPH","thousand Btu/year",{"EQUIPM":3,"FUELHEAT":1,"EQUIPAUX":0},{"value":97,"unit":"AFUE percent minimum US North","description":"2026 ENERGY STAR gas furnace min 97% North, 95% South","sourceUrl":FURNACE,"period":"v5.0 effective 2026-07-31","minimumSouthAFUEPct":95}),
 ("Electric storage water heater","WHEATAGE","KWHWTH","kWh/year",{"FUELH2O":5,"WHEATSIZ":[2,3],"MORETHAN1H2O":0},{"value":3.3,"unit":"UEF minimum","description":"ENERGY STAR integrated HPWH; EPA standard electric comparison 70% less energy","sourceUrl":WATER,"period":"page checked "+DATE,"comparisonSavingsPct":70,"comparisonSourceUrl":"https://www.energystar.gov/about/how-energy-star-protects-environment/energy-efficiency"})
]
columns={"NWEIGHT"}
for _,age,energy,_,filters,_ in features:
    columns.update([age,energy,*filters])
df=pd.read_csv(get("recs2020_microdata.csv",MICRO),usecols=list(columns))
records=[]
for name,age,energy,unit,filters,new in features:
    x=df.copy()
    for column,allowed in filters.items():
        x=x[x[column].isin(allowed if isinstance(allowed,list) else [allowed])]
    x=x[x[energy]>0]
    def estimate(cohort):
        g=x[x[age]==cohort]
        return dict(unweightedN=len(g),weightedHomes=round(g.NWEIGHT.sum()),meanAnnualEnergy=round(float(np.average(g[energy],weights=g.NWEIGHT)),2))
    old=estimate(3); recent=estimate(1)
    records.append(dict(appliance=name,oldCohort2020=old,referenceNewerCohort2020=recent,energyUnit=unit,ageVariable=age,endUseVariable=energy,filters=filters,newEnergyStarReference=new,comparisonNote="RECS 2020 modeled consumption for users in cohorts; ENERGY STAR reference is a separate test or efficiency metric. No causal savings or age degradation inferred from cohort averages."))
path=OUT/"us_home_energy_breakdown.json"; data=json.loads(path.read_text(encoding="utf-8"))
data["applianceReplacementBenchmarks"]=records
data["standbyPowerBenchmark"]=dict(minPct=5,maxPct=10,sourceUrl="https://standby.lbl.gov/",observationPeriod="LBL research synthesis; page undated",checkedAt=DATE,unit="percentage of residential electricity use",note="Overlaps RECS categories; do not add to the category shares.")
data["sourceUrls"]=list(dict.fromkeys(data["sourceUrls"]+[MICRO,BOOK,"https://standby.lbl.gov/","https://www.eia.gov/consumption/residential/data/2024/index.php?view=consumption"]+[r["newEnergyStarReference"]["sourceUrl"] for r in records]+[GUIDE,HVAC,"https://www.energystar.gov/about/how-energy-star-protects-environment/energy-efficiency"]))
data["observationPeriod"]="RECS 2020 (2024 revision); appliance cohort age 5–9 years in 2020 (~2011–2015 manufacture/purchase); ENERGY STAR 2023–2026; standby synthesis undated"
data["applianceMethod"]="Final RECS survey weights (NWEIGHT). Compare weighted mean for age code 3 (5–9 in 2020) and age code 1 (<2 in 2020). Positive modeled end-use energy only. Current Energy Star references are reported in their native units; they cannot automatically be subtracted from observed use. RECS 2024 consumption scheduled spring 2027."
path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
for r in records: print(r["appliance"],r["oldCohort2020"],r["referenceNewerCohort2020"])
