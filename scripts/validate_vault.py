"""Validate every delivered JSON and CSV, key fields, coverage and calculation invariants."""
import csv
import hashlib
import json
import math
from pathlib import Path
from datetime import date
from build_vault import ROOT, OUT, NAMES

EXPECTED = {
    "affordability_and_trends": 51,
    "top_100_us_utilities": 100,
    "tou_tariff_presets": 20,
    "ev_vs_gas_51_states": 51,
    "solar_state_benchmarks": 51,
    "heating_fuels_by_state": 51,
    "us_home_energy_breakdown": 6,
}
FAILURES = []
RESULTS = []
CHECKS = 0

def check(condition, reason):
    global CHECKS
    CHECKS += 1
    if not condition:
        FAILURES.append(reason)

def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")

def unique_keys(items):
    result = {}
    for key,value in items:
        if key in result:
            raise ValueError(f"Duplicate JSON property {key}")
        result[key] = value
    return result

def traversal(data, path):
    if isinstance(data, dict):
        for key, value in data.items():
            traversal(value, f"{path}.{key}")
    elif isinstance(data, list):
        for i,value in enumerate(data):
            traversal(value, f"{path}[{i}]")
    else:
        check(data is not None, f"{path}: null")
        if isinstance(data,float):
            check(math.isfinite(data), f"{path}: non-finite")

def numeric(row, keys, path):
    for key in keys:
        value = row.get(key)
        check(type(value) in (int,float) and math.isfinite(value), f"{path}.{key}: numeric required")

def close(a,b,tol,where):
    check(abs(a-b)<=tol, f"{where}: {a} differs from {b} by more than {tol}")

datasets = {}
json_paths = sorted(OUT.glob("*.json"))
check(set(p.stem for p in json_paths)==set(EXPECTED), "Missing/extra JSON datasets")
for path in json_paths:
    try:
        data=json.loads(path.read_text(encoding="utf-8-sig"),parse_constant=reject_constant,object_pairs_hook=unique_keys)
        datasets[path.stem]=data
        traversal(data,path.name)
        for key in ("sourceUrls","observationPeriod","fetchedAt","units","records"):
            check(bool(data.get(key)),f"{path.name}: missing {key}")
        date.fromisoformat(data["fetchedAt"][:10])
        check(all(isinstance(x,str) and x.startswith("https://") for x in data["sourceUrls"]),f"{path.name}: invalid source URL")
        check(len(data["records"])==EXPECTED[path.stem],f"{path.name}: wrong record count")
        if EXPECTED[path.stem]==51:
            states=[r["state"] for r in data["records"]]
            check(set(states)==set(NAMES) and len(states)==len(set(states)),f"{path.name}: incomplete/duplicate states")
        RESULTS.append((path.name,len(data["records"]),hashlib.sha256(path.read_bytes()).hexdigest()))
    except Exception as exc:
        FAILURES.append(f"{path.name}: {exc}")

if set(datasets)==set(EXPECTED):
    aff=datasets["affordability_and_trends"]["records"]
    for row in aff:
        p=row["state"]
        numeric(row,["rate2021JanSep","rate2026JanSep","growthPct","growthCents","fixed2021AnnualKwh","fixedUsageAnnualDollarIncrease","realFixedUsageAnnualDollarIncrease","realGrowthPct","medianIncome2025USD","incomeMoe90USD","bill2025USD","burdenPct","latest12MonthRateCents"],p)
        check(len(row["annualTrend"])==7 and sum(x["months"] for x in row["annualTrend"])==81,p+" annual months")
        check({r["month"] for r in row["seasonalMonthlyProfile"]}==set(range(1,13)),p+" monthly profile")
        close(row["burdenPct"],100*row["bill2025USD"]/row["medianIncome2025USD"],.006,p+" burden")
        close(row["growthCents"],row["rate2026JanSep"]-row["rate2021JanSep"],.015,p+" price change")
        close(row["fixedUsageAnnualDollarIncrease"],row["growthCents"]*row["fixed2021AnnualKwh"]/100,.9,p+" dollar effect")
    for rank_field in ("growthRank","growthCentsRank","dollarGrowthRank","realDollarGrowthRank","burdenRank"):
        check({r[rank_field] for r in aff}==set(range(1,52)),rank_field)

    utilities=datasets["top_100_us_utilities"]["records"]
    check(len({r["utilityId"] for r in utilities})==100,"duplicate utility ID")
    check([r["rank"] for r in utilities]==list(range(1,101)),"utility rank values")
    check([r["residentialCustomers"] for r in utilities]==sorted([r["residentialCustomers"] for r in utilities],reverse=True),"utility rank order")
    for r in utilities:
        p=r["utility"]
        numeric(r,["utilityId","residentialCustomers","residentialSalesMWh","residentialRevenueThousandUSD","averageRateCents","monthlyKwh","monthlyBillUSD","year","rank","bundledResidentialCustomers","deliveryOnlyResidentialCustomers"],p)
        check(r["residentialCustomers"]==r["bundledResidentialCustomers"]+r["deliveryOnlyResidentialCustomers"],p+" customer sum")
        close(r["averageRateCents"],100*r["residentialRevenueThousandUSD"]/r["residentialSalesMWh"],.006,p+" average rate")
        close(r["monthlyKwh"],1000*r["residentialSalesMWh"]/r["residentialCustomers"]/12,.006,p+" average use")
        close(r["monthlyBillUSD"],1000*r["residentialRevenueThousandUSD"]/r["residentialCustomers"]/12,.006,p+" average bill")
        if r["bundledResidentialCustomers"]>0:
            numeric(r,["bundledRateCents","bundledMonthlyBillUSD","bundledMonthlyKwh"],p)
        else:
            check("bundledRateStatus" in r,p+" missing bundled status")

    tariffs=datasets["tou_tariff_presets"]["records"]
    active=[r for r in tariffs if r.get("presetStatus")!="hold"]
    check(15<=len(active)<=20,"TOU active presest count")
    for r in tariffs:
        check(bool(r["sourceUrls"]) and r["checkedAt"],r["utility"]+" tariff provenance")
        months=[m for season in r["seasons"] for m in season["months"]]
        check(sorted(months)==list(range(1,13)),r["utility"]+" season coverage")
        for season in r["seasons"]:
            check(bool(season["periods"]),r["utility"]+" empty season")
            for p in season["periods"]:
                numeric(p,["centsPerKwh"],r["utility"])
                check(p["centsPerKwh"]>=0,r["utility"]+" negative tariff")
                check(bool(p["hours"] and p["days"] and p["name"]),r["utility"]+" missing hours")

    ev=datasets["ev_vs_gas_51_states"]
    pair_map={(r["ev"]["id"],r["ice"]["id"]):(r["ev"]["efficiency"]/100,r["ice"]["efficiency"]) for r in ev["vehiclePairs"]}
    check(len(pair_map)==5,"five unique EV pairs")
    n=0
    for r in ev["records"]:
        p=r["state"]
        numeric(r,["gasolineUSDPerGal","homeElectricityUSDPerKwh"],p)
        check(len(r["comparisons"])==5,p+" pair count")
        check({(pair["evId"],pair["iceId"]) for pair in r["comparisons"]}==set(pair_map),p+" pair coverage")
        home=r["homeElectricityUSDPerKwh"]
        gas=r["gasolineUSDPerGal"]
        mixed=.7*home+.3*ev["dcScenarioUSDPerKwh"]
        peak=.7*home+.3*ev["dcPeakScenarioUSDPerKwh"]
        for pair in r["comparisons"]:
            ek,mpg=pair_map[(pair["evId"],pair["iceId"])]
            numeric(pair,["homeBreakEvenGasUSDPerGal","mixedBreakEvenGasUSDPerGal","mixedPeakDcBreakEvenGasUSDPerGal","dcBreakEvenUSDPerKwh"],p)
            close(pair["homeBreakEvenGasUSDPerGal"],mpg*ek*home,.011,p+" break-even home")
            close(pair["mixedBreakEvenGasUSDPerGal"],mpg*ek*mixed,.011,p+" break-even mixed")
            close(pair["mixedPeakDcBreakEvenGasUSDPerGal"],mpg*ek*peak,.011,p+" break-even peak")
            check({x["miles"] for x in pair["annual"]}=={12000,15000},p+" mileage coverage")
            for ann in pair["annual"]:
                n+=1
                m=ann["miles"]
                numeric(ann,["gasUSD","homeEvUSD","mixedEvUSD","homeSavingsUSD","mixedSavingsUSD","mixedPeakDcEvUSD","mixedPeakDcSavingsUSD"],p)
                close(ann["gasUSD"],m/mpg*gas,.02,p+" gas")
                for charge,k in [(home,"home"),(mixed,"mixed"),(peak,"mixedPeakDc")]:
                    close(ann[k+"EvUSD"],m*ek*charge,.02,p+" EV "+k)
                    close(ann[k+"SavingsUSD"],ann["gasUSD"]-ann[k+"EvUSD"],.02,p+" savings "+k)
    check(n==510,"EV scenario rows")
    solar=datasets["solar_state_benchmarks"]["records"]
    for r in solar:
        numeric(r,["benchmarkAnnualKwhPerKw","eia2025SmallScaleYieldKwhPerKw","nationalPVOnlyMMPUSDPerW"],r["state"])
        check(r["benchmarkAnnualKwhPerKw"]>0,r["state"]+" NLR model yield")
        check(bool(r["netMeteringIOUCategory"] and r["policySourceUrl"] and r["benchmarkPeriod"]),r["state"]+" solar provenance")
        close(r["eia2025SmallScaleYieldKwhPerKw"],1000*r["eia2025SmallScaleGenerationGWh"]/((r["eia2025SmallScaleCapacityMW"]+r["eia2024SmallScaleCapacityMW"])/2),.006,r["state"]+" empirical solar yield")
    heating=datasets["heating_fuels_by_state"]["records"]
    for r in heating:
        numeric(r,["naturalGasUSDPerMcf","naturalGasUSDPerTherm","naturalGasUSDPerMMBtu"],r["state"])
        close(r["naturalGasUSDPerTherm"],r["naturalGasUSDPerMcf"]/10.37,.006,r["state"]+" therm")
        close(r["naturalGasUSDPerMMBtu"],r["naturalGasUSDPerMcf"]/1.037,.006,r["state"]+" MMBtu")
        for price,status in [("propaneUSDPerGallon","propaneStatus"),("heatingOilUSDPerGallon","heatingOilStatus")]:
            check((price in r)!=(status in r),r["state"]+" "+price+" status")
            if price in r: numeric(r,[price],r["state"])
    home=datasets["us_home_energy_breakdown"]
    for r in home["records"]:
        numeric(r,["totalBillionKwh","averageHouseholdKwh"],r["climateRegion"])
        close(sum(x["percent"] for x in r["categories"].values()),100,.12,r["climateRegion"]+" shares")
    check(len(home["applianceReplacementBenchmarks"])==10,"ten appliance groups")
    for r in home["applianceReplacementBenchmarks"]:
        for group in ["oldCohort2020","referenceNewerCohort2020"]:
            numeric(r[group],["unweightedN","weightedHomes","meanAnnualEnergy"],r["appliance"])
            check(r[group]["unweightedN"]>0,r["appliance"]+" empty cohort")
        numeric(r["newEnergyStarReference"],["value"],r["appliance"])
        check(bool(r["newEnergyStarReference"]["sourceUrl"]),r["appliance"]+" reference URL")

csv_paths=list(OUT.glob("*.csv"))
check({p.name for p in csv_paths}=={"top_100_us_utilities.csv"},"CSV file list")
for path in csv_paths:
    try:
        with path.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f,strict=True))
        check(len(rows)==100,path.name+" row count")
        check(all(None not in row and all(v not in ("NaN","null","Infinity","-Infinity") for v in row.values()) for row in rows),path.name+" syntax and values")
        for row,expected in zip(rows,datasets["top_100_us_utilities"]["records"]):
            check(row["sourceUrl"].startswith("https://") and row["year"] and row["fetchedAt"],path.name+" CSV provenance")
            for key,value in expected.items():
                check(str(value)==row[key],f"{path.name} rank {row['rank']} {key} mismatch")
        RESULTS.append((path.name,len(rows),hashlib.sha256(path.read_bytes()).hexdigest()))
    except Exception as exc:
        FAILURES.append(f"{path.name}: {exc}")

outcome="PASS" if not FAILURES else "FAIL"
lines=[f"# Vault validation — {outcome}","",f"Checked {len(RESULTS)} datasets; {CHECKS:,} assertions. Errors: {len(FAILURES)}.","","| File | Records | SHA-256 |","| --- | ---: | --- |"]
lines.extend(f"| {name} | {n} | `{digest}` |" for name,n,digest in RESULTS)
lines += ["","Checks: JSON/CSV syntax, duplicate JSON keys, finite numeric values, no JSON null values, source metadata, 51-region coverage, 81-month annual coverage, utility ranking, CSV/JSON agreement, 12-month TOU seasons, 5×51×2 EV coverage and formula reconciliation, solar yield, fuel conversion, climate category percentages and appliance cohorts.","","Optional missing state fuel/installation values are represented by status strings, never numerical zero. Xcel rate version is marked hold; validation does not certify date-current tariff applicability.",""]
lines.extend(f"- {err}" for err in FAILURES)
(ROOT/"VALIDATION.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(f"{outcome}: {len(RESULTS)} files, {CHECKS} assertions, {len(FAILURES)} errors")
for err in FAILURES[:30]: print(err)
raise SystemExit(bool(FAILURES))
