"""Build the research vault. Run with Python 3.11+; dependencies in requirements.txt."""
import csv
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from statistics import mean
import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "datasets"
SOURCES = ROOT / "scripts" / "sources"
# Frozen copies of the existing project's read-only inputs keep this edition reproducible.
SITE_EIA = SOURCES / "site_eia_rates_snapshot.json"
SITE_VEHICLES = SOURCES / "site_vehicles_snapshot.json"
DATE = "2026-12-19"
NAMES = dict(x.split(":",1) for x in """AL:Alabama|AK:Alaska|AZ:Arizona|AR:Arkansas|CA:California|CO:Colorado|CT:Connecticut|DE:Delaware|DC:District of Columbia|FL:Florida|GA:Georgia|HI:Hawaii|ID:Idaho|IL:Illinois|IN:Indiana|IA:Iowa|KS:Kansas|KY:Kentucky|LA:Louisiana|ME:Maine|MD:Maryland|MA:Massachusetts|MI:Michigan|MN:Minnesota|MS:Mississippi|MO:Missouri|MT:Montana|NE:Nebraska|NV:Nevada|NH:New Hampshire|NJ:New Jersey|NM:New Mexico|NY:New York|NC:North Carolina|ND:North Dakota|OH:Ohio|OK:Oklahoma|OR:Oregon|PA:Pennsylvania|RI:Rhode Island|SC:South Carolina|SD:South Dakota|TN:Tennessee|TX:Texas|UT:Utah|VT:Vermont|VA:Virginia|WA:Washington|WV:West Virginia|WI:Wisconsin|WY:Wyoming""".split("|"))
# ACSBR-028, Appendix Table 1, 2025 estimate and 90% margin of error, transcribed from official report.
INCOME = dict(zip(NAMES, [(67663,1147),(95220,4301),(82940,1117),(65588,976),(102159,390),(99729,1273),(100056,1570),(92520,3776),(109505,7573),(80846,521),(81847,761),(105013,3065),(84234,1941),(86676,814),(74516,875),(76483,958),(77824,1333),(66447,962),(65139,1183),(81760,1561),(107700,1661),(106539,1459),(75832,691),(92297,1085),(59346,1510),(75485,937),(77099,2479),(81614,1319),(85198,1837),(106759,2502),(107797,1374),(70342,1508),(89210,934),(77638,876),(81545,2073),(74804,615),(68441,911),(86953,1920),(81473,603),(91039,2617),(73672,1216),(80506,1946),(75875,816),(82625,670),(99311,2056),(86018,2458),(99322,1105),(101946,719),(61340,1301),(80213,703),(80894,3128)]))
ACS = "https://www2.census.gov/library/publications/2026/demo/acsbr-028.pdf#page=8"
EIA = "https://www.eia.gov/electricity/data/eia861m/xls/sales_revenue.xlsx"
UTIL = "https://www.eia.gov/electricity/data/eia861/zip/f8612025.zip"
CPI_URL = "https://www.eia.gov/outlooks/steo/realprices/real_prices.xlsx"
GAS = "https://www.eia.gov/petroleum/gasdiesel/"
NG = "https://www.eia.gov/dnav/ng/ng_pri_sum_a_EPG0_PRS_dmcf_a.htm"
HEAT = "https://www.eia.gov/petroleum/heatingoilpropane/"
CONV = "https://www.eia.gov/tools/faqs/faq.php?id=45&t=9"
RECS = "https://www.eia.gov/consumption/residential/data/2020/c&e/xls/"
VEH = "https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip"
SOLAR_CAP = "https://www.eia.gov/electricity/annual/html/epa_04_07_b.html"
SOLAR_GEN = "https://www.eia.gov/electricity/annual/html/epa_03_21.html"
SOLAR_COST = "https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks"
RATES = json.loads(SITE_EIA.read_text(encoding="utf-8"))
def write(name, rows, sources, period, units, **meta):
    data = dict(sourceUrls=sources, observationPeriod=period, fetchedAt=DATE, units=units, **meta, records=rows)
    (OUT/f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf-8")
    return data
def get(name,url):
    path=SOURCES/name
    if not path.exists():
        r=requests.get(url,timeout=60); r.raise_for_status(); path.write_bytes(r.content)
    return path
def soup(name,url): return BeautifulSoup(get(name,url).read_bytes(),"html.parser")
def table_rows(table):
    return [[x.get_text(" ",strip=True).replace("\xa0"," ") for x in tr.find_all(['th','td'],recursive=False)] for tr in table.find_all('tr')]
def number(s):
    try: return float(str(s).replace(",","").strip())
    except ValueError: return None
def r2(x): return round(x,2)
def rate(months):
    return 100*sum(m["revenueThousand"] for m in months)/sum(m["salesMWh"] for m in months)
def cost(months):
    return sum(m["revenueThousand"]*1000/m["customers"] for m in months)
def kwh(months):
    return sum(m["salesMWh"]*1000/m["customers"] for m in months)
def by_period(ms,start,end): return [m for m in ms if start<=m["period"]<=end]
def affordability():
    cpi_sheet=pd.read_excel(get("real_prices.xlsx",CPI_URL),sheet_name="Electricity-M",header=None)
    cpi={r[0].strftime("%Y-%m"):float(r[1]) for _,r in cpi_sheet.iterrows() if isinstance(r[0],datetime) and r[4]==0}
    target=cpi["2026-09"]
    def real_rate(months):
        return 100*sum(m["revenueThousand"]*target/cpi[m["period"]] for m in months)/sum(m["salesMWh"] for m in months)
    rows=[]
    for code,name in NAMES.items():
        ms=RATES["series"][code]
        a=by_period(ms,"2021-01","2021-09"); b=by_period(ms,"2026-01","2026-09")
        trailing=by_period(ms,"2025-10","2026-09"); y25=by_period(ms,"2025-01","2025-12")
        y21=by_period(ms,"2021-01","2021-12"); ref_kwh=kwh(y21)
        p1,p2=rate(a),rate(b); real1,real2=real_rate(a),real_rate(b); income,moe=INCOME[code]
        profile=[]
        for month in range(1,13):
            sub=[m for m in ms if m["period"][:4] in ("2021","2022","2023","2024","2025") and int(m["period"][-2:])==month]
            profile.append(dict(month=month,rateCents=r2(rate(sub)),kwhPerCustomer=r2(mean(m["salesMWh"]*1000/m["customers"] for m in sub)),billUSD=r2(mean(m["revenueThousand"]*1000/m["customers"] for m in sub))))
        low=min(profile,key=lambda m:m["billUSD"])
        summer=max([m for m in profile if 6<=m["month"]<=8],key=lambda m:m["billUSD"])
        winter=max([m for m in profile if m["month"] in (12,1,2)],key=lambda m:m["billUSD"])
        rows.append(dict(state=code,name=name,rate2021JanSep=r2(p1),rate2026JanSep=r2(p2),growthPct=r2((p2/p1-1)*100),growthCents=r2(p2-p1),fixed2021AnnualKwh=r2(ref_kwh),fixedUsageAnnualDollarIncrease=r2((p2-p1)*ref_kwh/100),real2021JanSepRateCents=r2(real1),real2026JanSepRateCents=r2(real2),realGrowthPct=r2((real2/real1-1)*100),realFixedUsageAnnualDollarIncrease=r2((real2-real1)*ref_kwh/100),bill2021USD=r2(cost(y21)),bill2025USD=r2(cost(y25)),medianIncome2025USD=income,incomeMoe90USD=moe,burdenPct=r2(cost(y25)/income*100),latest12MonthBillUSD=r2(cost(trailing)),latest12MonthKwh=r2(kwh(trailing)),latest12MonthRateCents=r2(rate(trailing)),seasonalMonthlyProfile=profile,cheapestMonth=low,summerPeak=summer,winterPeak=winter,summerBillSpreadUSD=r2(summer["billUSD"]-low["billUSD"]),winterBillSpreadUSD=r2(winter["billUSD"]-low["billUSD"]),seasonalLowestRateCents=min(m["rateCents"] for m in profile),summerRateSpreadCents=r2(max(m["rateCents"] for m in profile if 6<=m["month"]<=8)-min(m["rateCents"] for m in profile)),winterRateSpreadCents=r2(max(m["rateCents"] for m in profile if m["month"] in (12,1,2))-min(m["rateCents"] for m in profile)),annualTrend=[dict(year=y,months=len(sub),rateCents=r2(rate(sub)),billUSD=r2(cost(sub)),kwh=r2(kwh(sub))) for y in range(2020,2027) for sub in [by_period(ms,f"{y}-01",f"{y}-12")]]))
    for field, rank in [("growthPct","growthRank"),("burdenPct","burdenRank"),("growthCents","growthCentsRank"),("fixedUsageAnnualDollarIncrease","dollarGrowthRank"),("realFixedUsageAnnualDollarIncrease","realDollarGrowthRank")]:
        for i,row in enumerate(sorted(rows,key=lambda r:r[field],reverse=True),1): row[rank]=i
    write("affordability_and_trends",rows,[EIA,ACS,CPI_URL],"2020-01 through 2026-09; ACS 2025; seasonality 2021-2025",{"rate":"cents/kWh","bill":"USD/customer","usage":"kWh/customer","income":"2025 USD/household","growthPct":"percent","burdenPct":"percent"},method="Weighted rate = 100*revenue(kUSD)/sales(MWh). Compare same Jan–Sep window; nominal fixed-usage annual dollar change based on each state's actual 2021 usage. Burden uses 2025 bill and 2025 median household income, ratio of aggregates. Real growth converts monthly revenue to September 2026 dollars using historical CPI in EIA STEO December 2026 Real Prices workbook, then weights by sales.",cpiBasePeriod="2026-09",cpiBaseIndex=target,existingEiaFetchedAt=RATES["fetchedAt"])
    return rows
def utilities():
    z=zipfile.ZipFile(get("eia861_2025.zip",UTIL))
    f=pd.read_excel(z.open("Sales_Ult_Cust_2025.xlsx"),sheet_name="States",header=None,skiprows=3)
    f=f.loc[(f[4].isin(["Bundled","Delivery"])) & (f[1]!=99999) & f[6].isin(NAMES) & ~f[7].isin(["Retail Power Marketer","Behind the Meter"])].copy()
    f=f[[1,2,4,6,9,10,11]]; f.columns=["utilityId","utility","service","state","revenue","sales","customers"]
    for c in ("revenue","sales","customers"): f[c]=pd.to_numeric(f[c],errors="coerce")
    f=f.dropna(subset=["revenue","sales","customers"]); f=f[(f.sales>0)&(f.customers>0)&(f.revenue>0)]
    rows=[]
    for id,g in f.groupby("utilityId"):
        sales,rev,cust=g.sales.sum(),g.revenue.sum(),g.customers.sum()
        bundled=g[g.service=="Bundled"]; b_sales,b_rev,b_cust=bundled.sales.sum(),bundled.revenue.sum(),bundled.customers.sum()
        row=dict(utilityId=int(id),utility=g.utility.iloc[0],states=";".join(sorted(set(g.state))),residentialCustomers=int(cust),residentialSalesMWh=r2(sales),residentialRevenueThousandUSD=r2(rev),averageRateCents=r2(100*rev/sales),monthlyKwh=r2(sales*1000/cust/12),monthlyBillUSD=r2(rev*1000/cust/12),year=2025,sourceUrl=UTIL,fetchedAt=DATE,bundledResidentialCustomers=int(b_cust),deliveryOnlyResidentialCustomers=int(cust-b_cust))
        if b_cust>0:
            row.update(bundledRateCents=r2(100*b_rev/b_sales),bundledMonthlyBillUSD=r2(b_rev*1000/b_cust/12),bundledMonthlyKwh=r2(b_sales*1000/b_cust/12))
        else:
            row.update(bundledRateStatus="delivery-only utility")
        rows.append(row)
    rows=sorted(rows,key=lambda r:r["residentialCustomers"],reverse=True)[:100]
    for i,r in enumerate(rows,1): r["rank"]=i
    write("top_100_us_utilities",rows,[UTIL],"2025",{"residentialCustomers":"count","averageRateCents":"cents/kWh","monthlyKwh":"kWh/customer/month","monthlyBillUSD":"USD/customer/month","sales":"MWh","revenue":"thousand USD"},method="Top 100 distribution utility IDs ranked by bundled plus delivery-only residential customers. Excludes energy-only suppliers, retail power marketers, behind-the-meter producers and adjustment ID 99999. Average rate and bill refer to revenue billed by the utility (includes delivery-only charges, excludes third-party suppliers). Bundled-only metrics are given separately where available.")
    with (OUT/"top_100_us_utilities.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
    return rows
def gas_prices():
    t=soup("gas.html",GAS).find_all("table")
    d={}
    for tb in t[:2]:
        for row in table_rows(tb):
            if len(row)>3 and number(row[3]) is not None: d[row[0]]=number(row[3])
    return d
def ev_study(aff):
    src=json.loads(SITE_VEHICLES.read_text(encoding="utf-8"))
    cars={v["id"]:v for v in src["vehicles"]}
    pairs=[(48770,48937),(48765,48032),(48705,48895),(48710,47957),(48697,48061)]
    # EIA regular gasoline survey: directly observed states, PADD/sub-PADD otherwise.
    group={}
    for label,codes in [("New England","CT ME MA NH RI VT"),("Central Atlantic","DE DC MD NJ NY PA"),("Lower Atlantic","FL GA NC SC VA WV"),("Midwest","IL IN IA KS KY MI MN MO NE ND OH OK SD TN WI"),("Gulf Coast","AL AR LA MS NM TX"),("Rocky Mountain","CO ID MT UT WY"),("West Coast","AK AZ CA HI NV OR WA")]:
        for c in codes.split(): group[c]=label
    # EIA PADD 3 includes New Mexico; PADD2 includes Tennessee and Oklahoma.
    prices=gas_prices()
    rows=[]
    for a in aff:
        c=a["state"]; name=a["name"]
        match=name if name in prices else ("West Coast less California" if group[c]=="West Coast" else next(k for k in prices if k.startswith(group[c]+" (")))
        price=prices[match]; home=a["latest12MonthRateCents"]/100
         # Public DC rates from Portland General Electric: $0.30 off peak, $0.58 peak.
        dc=0.30; mixed=.7*home+.3*dc; high=.7*home+.3*.58
        comparisons=[]
        for ev_id,ice_id in pairs:
            ev,ice=cars[ev_id],cars[ice_id]; ek=ev["efficiency"]/100; mpg=ice["efficiency"]
            results=[]
            for miles in (12000,15000):
                gasoline=miles/mpg*price
                results.append(dict(miles=miles,gasUSD=r2(gasoline),homeEvUSD=r2(miles*ek*home),mixedEvUSD=r2(miles*ek*mixed),homeSavingsUSD=r2(gasoline-miles*ek*home),mixedSavingsUSD=r2(gasoline-miles*ek*mixed),mixedPeakDcEvUSD=r2(miles*ek*high),mixedPeakDcSavingsUSD=r2(gasoline-miles*ek*high)))
            comparisons.append(dict(evId=ev_id,iceId=ice_id,homeBreakEvenGasUSDPerGal=r2(mpg*ek*home),mixedBreakEvenGasUSDPerGal=r2(mpg*ek*mixed),mixedPeakDcBreakEvenGasUSDPerGal=r2(mpg*ek*high),dcBreakEvenUSDPerKwh=r2((price/(mpg*ek)-.7*home)/.3),annual=results))
        rows.append(dict(state=c,name=name,gasolineUSDPerGal=price,gasolineGeography=match,homeElectricityUSDPerKwh=round(home,6),comparisons=comparisons))
    write("ev_vs_gas_51_states",rows,[EIA,GAS,VEH,"https://portlandgeneral.com/income-qualified-bill-discount/public-charging","https://www.eia.gov/petroleum/marketing/monthly/pdf/paddmap.pdf"],"2025 vehicle model year; electricity Oct 2025–Sep 2026; gasoline week 2026-12-14",{"gasoline":"USD/US gallon","electricity":"USD/kWh","vehicleEV":"kWh/100 mi","vehicleICE":"US MPG","annual expense":"USD/year","miles":"mi/year"},vehiclePairs=[dict(ev=cars[e],ice=cars[i],evUrl=f"https://www.fueleconomy.gov/feg/Find.do?action=sbs&id={e}",iceUrl=f"https://www.fueleconomy.gov/feg/Find.do?action=sbs&id={i}") for e,i in pairs],dcScenarioUSDPerKwh=dc,dcPeakScenarioUSDPerKwh=.58,scenarioNote="Portland General Electric published public DC standard $0.30/kWh and peak adder $0.28/kWh; both used as fixed tariff sensitivities in all regions, not state averages. Fuel-cost comparison only. Electric rates weighted over twelve months; EPA values include AC charging losses; DC comparison approximates same kWh per mile. Gasoline survey PADD proxy when no state price. Vehicle source existing snapshot dated "+src["snapshotDate"],vehicleSnapshot=src["retrievedFrom"])
    return rows
def heating():
    all_ng=soup("ng.html",NG).find_all("table")
    def parse_ng():
        d={}
        for table in all_ng:
            for r in table_rows(table):
                if len(r)>=7 and r[0] in NAMES.values() and number(r[6]) is not None: d[r[0]]=number(r[6])
        # EIA nested tables sometimes provide name in individual cell or data rows with whitespace.
        if len(d)<51:
            for tr in soup("ng.html",NG).find_all("tr"):
                cells=[td.get_text(" ",strip=True) for td in tr.find_all("td",recursive=False)]
                for i,name in enumerate(cells):
                    if name in NAMES.values() and len(cells)>i+6 and number(cells[i+6]) is not None: d[name]=number(cells[i+6])
        return d
    ng=parse_ng()
    ht=soup("heat.html",HEAT).find_all("table")
    def parse_ht(t):
        d={}
        for r in table_rows(t):
            if len(r)>=2 and r[0] in NAMES.values() and number(r[1]) is not None:d[r[0]]=number(r[1])
        return d
    prop,oil=parse_ht(ht[0]),parse_ht(ht[3])
    rows=[]
    for c,n in NAMES.items():
        row=dict(state=c,name=n)
        if n in ng:
            x=ng[n]; row.update(naturalGasUSDPerMcf=x,naturalGasUSDPerTherm=r2(x/10.37),naturalGasUSDPerMMBtu=r2(x/1.037))
        else: row["naturalGasStatus"]="not published"
        if n in prop: row["propaneUSDPerGallon"]=prop[n]
        else: row["propaneStatus"]="state price not surveyed/published"
        if n in oil: row["heatingOilUSDPerGallon"]=oil[n]
        else: row["heatingOilStatus"]="state price not surveyed/published"
        rows.append(row)
    write("heating_fuels_by_state",rows,[NG,HEAT,CONV],"natural gas calendar 2025; propane and heating oil 2026-12-14",{"naturalGas":"USD/Mcf, USD/therm, USD/MMBtu","propane":"USD/US gallon","heatingOil":"USD/US gallon"},conversion="2025 US end-use average heat content 1,037 Btu/cf; USD/Mcf / 10.37 = USD/therm; /1.037 = USD/MMBtu; actual local heat content varies.")
    return rows
def recs():
    cols={"hvac": [1,2,3,4,5,6,7],"waterHeating":[8],"laundry":[9,10],"lighting":[11],"evCharging":[12]}
    a=pd.read_excel(get("recs_ce5.1a.xlsx",RECS+"ce5.1a.xlsx"),sheet_name="kwh",header=None)
    b=pd.read_excel(get("recs_ce5.1b.xlsx",RECS+"ce5.1b.xlsx"),sheet_name="kWh",header=None)
    t=pd.read_excel(get("recs_ce2.1.xlsx",RECS+"ce2.1.xlsx"),sheet_name="physical units",header=None)
    rows=[]
    for i,j in zip([4,27,28,29,30,31],[4,27,28,29,30,31]):
        total=float(t.iloc[j,2])
        values={}
        excluded=[]
        for key,c in cols.items():
            vals=[number(a.iloc[i,k]) for k in c]
            if all(v is not None for v in vals):values[key]=sum(vals)
            else: excluded.append(key)
        for key,c in {"refrigeration":[1,4],"cooking":[5,6],"dishwashers":[7],"tvAndRelated":[8],"poolAndSpa":[12,13,14]}.items():
            vals=[number(b.iloc[i,k]) for k in c]
            if all(v is not None for v in vals):values[key]=sum(vals)
            else:excluded.append(key)
        values["otherIncludingUnallocatedAndSuppressed"]=max(0,total-sum(values.values()))
        rows.append(dict(climateRegion=str(a.iloc[i,0]),totalBillionKwh=total,averageHouseholdKwh=float(t.iloc[j,6]),categories={k:dict(billionKwh=r2(v),percent=r2(100*v/total)) for k,v in values.items()},suppressedCategories=excluded))
    write("us_home_energy_breakdown",rows,[RECS+"ce5.1a.xlsx",RECS+"ce5.1b.xlsx",RECS+"ce2.1.xlsx"],"2020; revised March 2024",{"consumption":"billion kWh; kWh per household","percent":"share of all household electricity"},note="Residual includes unallocated appliances, rounding and suppressed categories; televisions and related equipment are a subset of electronics; standby cannot be separated from RECS.")
    return rows
def solar():
    import pymupdf
    roof_url="https://www.house.mn.gov/comm/docs/0XD3LQOkxEiWNVShXgqDHg.pdf"
    roof_catalog="https://data.nlr.gov/submissions/121"
    pv_api="https://developer.nlr.gov/api/pvwatts/v8.json"
    policy_url="https://ncsolarcen-prod.s3.amazonaws.com/wp-content/uploads/2026/11/DSIRE_Net_Metering_Nov2026.pdf"
    roof=pymupdf.open(get("nlr_rooftop.pdf",roof_url))
    roofdata={}
    for page in (46,47):
        data=roof[page].get_text()
        for name in NAMES.values():
            needle="Washington DC" if name=="District of Columbia" else name
            m=re.search(r"(?m)^"+re.escape(needle)+r"\s*\n\s*([0-9.]+)%\s*\n\s*([0-9.]+)\s*\n\s*([0-9.]+)",data)
            if m: roofdata[name]=list(map(float,m.groups()))
    assert len(roofdata)==49,len(roofdata)
    # DSIRE November 2026 map, visually transcribed from the official PDF.
    green=set("CA UT AZ HI SD MI IL IN KY WV AR LA MS AL GA VT".split())
    mixed=set("OR ID NV TX NY NH".split())
    assert len(green)==16 and len(mixed)==6
    cap={}; gen={}
    for file,url,store,columns in [("solar_capacity.html",SOLAR_CAP,cap,[15,16]),("solar_generation.html",SOLAR_GEN,gen,[6])]:
        for tr in soup(file,url).find_all("tr"):
            r=[x.get_text(" ",strip=True) for x in tr.find_all(["td","th"],recursive=False)]
            if len(r)>max(columns) and r[0].strip() in NAMES.values():
                store[r[0].strip()]=[number(r[c]) for c in columns]
    # The 2024 report's state medians were limited to states with at least 20 observations.
    costs={"AK":3.2,"NV":3.5,"NH":3.5,"MA":3.9,"OR":4.0,"WI":4.0,"AZ":4.0,"TX":4.1,"NC":4.1,"CA":4.2,"MN":4.2,"MD":4.3,"WA":4.5,"NY":4.5,"FL":4.5,"CT":4.6,"NM":4.6,"CO":4.7,"NJ":4.8,"RI":5.0,"UT":5.2}
    lbl="https://emp.lbl.gov/sites/default/files/2024-10/Tracking%20the%20Sun%202024_Report.pdf#page=37"
    rows=[]
    for c,n in NAMES.items():
        policy="net billing or other compensation" if c in green else ("mixed/striped, consult utility" if c in mixed else ("no compensation shown" if c=="TN" else "net metering offered"))
        row=dict(state=c,name=n,netMeteringIOUCategory=policy,policySourceUrl=policy_url,policyPeriod="2026-11",nationalPVOnlyMMPUSDPerW=3.10,nationalPVOnlyMSPUSDPerW=2.87)
        if c=="TX": row["policyNote"]="ERCOT compensation depends on retail electric provider"
        if n in roofdata:
            pct,gw,twh=roofdata[n]; row.update(benchmarkAnnualKwhPerKw=r2(twh/gw*1000),benchmarkMethod="NREL 2016 statewide modeled rooftop technical potential",benchmarkSourceUrl=roof_url,benchmarkPeriod="2016 report",modeledCapacityGW=gw,modeledGenerationTWhPerYr=twh)
        else:
            pvfile=SOURCES/f"pvwatts_{c}.json"
            if not pvfile.exists():
                lat,lon={"AK":(61.218,-149.900),"HI":(21.307,-157.858)}[c]
                response=requests.get(pv_api,params=dict(api_key="DEMO_KEY",lat=lat,lon=lon,system_capacity=1,azimuth=180,tilt=30,array_type=1,module_type=0,losses=14),timeout=30)
                response.raise_for_status(); pvfile.write_bytes(response.content)
            pv=json.loads(pvfile.read_text(encoding="utf-8")); o=pv["outputs"]
            row.update(benchmarkAnnualKwhPerKw=r2(o["ac_annual"]),peakSunHoursDaily=r2(o["solrad_annual"]),benchmarkMethod="PVWatts V8 point model, Anchorage/Honolulu",benchmarkSourceUrl=pv_api,benchmarkPeriod="TMY weather, model run 2026-12-19",pvwattsInputs=pv["inputs"],pvwattsStation=pv["station_info"])
        if n in gen and n in cap and all(v is not None for v in gen[n]+cap[n]) and sum(cap[n])>0:
            g=gen[n][0]; c25,c24=cap[n]
            row.update(eia2025SmallScaleGenerationGWh=g,eia2025SmallScaleCapacityMW=c25,eia2024SmallScaleCapacityMW=c24,eia2025SmallScaleYieldKwhPerKw=r2(g*1000/mean([c25,c24])))
        else: row["eiaYieldStatus"]="suppressed or not published"
        if c in costs:row.update(installedPriceMedianUSD2023PerW=costs[c],installedPriceSourceUrl=lbl,installedPricePeriod="2023 installed systems, 2024 report")
        else:row["installedPriceStatus"]="state sample not published in cited report"
        rows.append(row)
    write("solar_state_benchmarks",rows,[roof_url,roof_catalog,pv_api,policy_url,SOLAR_CAP,SOLAR_GEN,SOLAR_COST,lbl],"NREL 2016 modeled; PVWatts TMY; EIA 2025; DSIRE Nov 2026; DOE Q1 2026; LBNL 2023 installed systems",{"solar yield":"kWh AC per kW DC per year (NREL/PVWatts); EIA generation / average capacity (indicative)","generation":"GWh or TWh/year","capacity":"MW or GW","installation cost":"USD/W DC","peakSunHoursDaily":"kWh/m2/day (plane of array PVWatts)"},note="NREL statewide modeled yield for 49 contiguous jurisdictions; AK/HI specific reference locations, not statewide means. Direct irradiance only at PVWatts locations. EIA small-scale yield estimates use average of year-end capacity 2024/25. Map applies to IOUs; customer credit depends on tariff. National market modeled price and minimum sustainable price from DOE Q1 2026 PV-only 8 kW, 2025 USD.")
    return rows

if __name__=="__main__":
    SOURCES.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    aff=affordability(); utilities(); ev_study(aff); heating(); solar(); recs()


