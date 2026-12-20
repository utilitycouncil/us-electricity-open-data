"""Verified manual tariff transcriptions. Numeric rates are in cents/kWh.
Each row names its exact component and the effective date if published.
"""
from build_vault import write, DATE

def period(name,hours,rate,days="all days"):
    return dict(name=name,hours=hours,days=days,centsPerKwh=rate)
def season(months,*periods):
    return dict(months=months,periods=list(periods))
def plan(utility,state,tariff,effective,urls,scope,seasons,notes="",**extra):
    return dict(utility=utility,state=state,tariff=tariff,effectiveDate=effective,checkedAt=DATE,sourceUrls=urls,priceScope=scope,seasons=seasons,notes=notes,**extra)
WD="Mon-Fri excluding tariff holidays"
EVERY="all days"
REST="all other hours"
ALL=list(range(1,13))
SUM=[6,7,8,9]
WIN=[10,11,12,1,2,3,4,5]
rows=[]
def add(*args,**kwargs): rows.append(plan(*args,**kwargs))
add("Pacific Gas & Electric","CA","E-TOU-C","2026-03-01",["https://www.pge.com/content/dam/pge/docs/account/rate-plans/residential-electric-rate-plan-pricing.pdf"],"rounded above-baseline energy rates",[
    season(SUM,period("peak","16:00-21:00",52),period("offPeak",REST,40)),
    season(WIN,period("peak","16:00-21:00",40),period("offPeak",REST,37))],
    "Published rounded March schedule; below baseline rates summer 44/32 and winter 32/29. Verify latest tariff before live use.",belowBaselineCents=dict(summerPeak=44,summerOffPeak=32,winterPeak=32,winterOffPeak=29))
add("Southern California Edison","CA","TOU-D-4-9PM","page checked 2026-12-19",["https://www.sce.com/save-money/rates-financing/rate-plan-comparison"],"rounded plan comparison energy rates",[
    season(SUM,period("peak","16:00-21:00",41,WD),period("midPeak","16:00-21:00",27,"weekends"),period("offPeak",REST,22)),
    season(WIN,period("midPeak","16:00-21:00",29),period("superOffPeak","08:00-16:00",17),period("offPeak","21:00-08:00",28))],
    "Website graphics; baseline credit, fixed charge, other bill elements may apply. Confirm holiday treatment.")
add("San Diego Gas & Electric","CA","TOU-DR1","summer 2026-08-01; winter 2026-11-01",["https://www.sdge.com/sites/default/files/regulatory/6-1-26%20Schedule%20TOU-DR1%20Total%20Rates%20Table.pdf","https://sdge.com/residential/pricing-plans","https://www.sdge.com/residential/pricing-plans?trk=public_post-text","https://www.sdge.com/sites/default/files/regulatory/A2301XXX%20SDGE_2024%20GRC%20Phase%202%20-%20Chapter%208%20Luna-Misc.%20Rate%20Design.pdf#page=30"],"bundled above-baseline rates from August and November rounded plan charts",[
    season([6,7,8,9,10],period("peak","16:00-21:00",69.1),period("superOffPeak","00:00-06:00",37.4,"weekdays"),period("superOffPeak","00:00-14:00",37.4,"weekends/holidays"),period("offPeak",REST,46.4)),
    season([11,12,1,2,5],period("peak","16:00-21:00",61.5),period("superOffPeak","00:00-06:00",43.7,"weekdays"),period("superOffPeak","00:00-14:00",43.7,"weekends/holidays"),period("offPeak",REST,53.1)),
    season([3,4],period("peak","16:00-21:00",61.5),period("superOffPeak","00:00-06:00;10:00-14:00",43.7,"weekdays"),period("superOffPeak","00:00-14:00",43.7,"weekends/holidays"),period("offPeak",REST,53.1))],
    "June dated exact tariff retained as cross-check; August rounded summer figures and November rounded winter figures have separate effective dates. Below-baseline summer 58.4/35.7/26.7; winter 50.8/42.4/33.0. Schedule 2022 in official 2024 GRC filing limits weekday midday super-off-peak to Mar/Apr; 2026 summary graphic has no date qualification, so verify latest schedule before activation.",baselineCreditCents=10.663,baseServiceChargeUSDPerDay=.79343)
add("Con Edison","NY","Residential Time-of-Use","page checked 2026-12-19",["https://www.coned.com/en/accounts-billing/your-bill/time-of-use"],"delivery only; supply fluctuates separately",[
    season(SUM,period("peak","08:00-24:00",27.86),period("offPeak","00:00-08:00",5.22)),
    season(WIN,period("peak","08:00-24:00",17.11),period("offPeak","00:00-08:00",5.22))],
    "Summer super-peak supply 14:00-18:00 weekdays is market-priced; separate supply not included.",fixedUSDPerMonth=21)
add("Florida Power & Light","FL","RTR-1","2026-10",["https://www.fpl.com/rates/pdf/residential-rates-oct2026.pdf","https://www.fpl.com/content/dam/fplgp/us/en/northwest/pdf/rates/electric-tariff-section8.pdf#page=25","https://www.fpl.com/rates/time-of-use.html"],"calculated from published RS-1 and RTR-1 energy/fuel components; first 1000 kWh",[
    season([4,5,6,7,8,9,10],period("peak","12:00-21:00",26.894,WD),period("offPeak",REST,6.003)),
    season([11,12,1,2,3],period("peak","06:00-10:00;18:00-22:00",26.894,WD),period("offPeak",REST,6.003))],
    "RS-1 first-tier components 7.865+.148+.052+.345+.995+2.893-.040=12.258; peak adder 14.410+.226, off-peak credit 6.157+.098. Above 1000 kWh add 2¢. Taxes/other adjustments excluded.",fixedUSDPerMonth=10.52)
add("Austin Energy","TX","Residential TOU pilot power supply rider","2026-10-01",["https://services.austintexas.gov/edims/document.cfm?id=478630#page=48"],"power supply adjustment only, underlying tariff applies",[
    season(ALL,period("peak","15:00-18:00",8.020,"weekdays"),period("midPeak","07:00-15:00;18:00-22:00",3.912,"weekdays"),period("offPeak","22:00-07:00",2.543,"weekdays"),period("offPeak","00:00-24:00",2.543,"weekends"))],
    "Pilot availability limited; base service, delivery, regulatory and other charges remain.")
add("Arizona Public Service","AZ","4-7pm Weekdays with Demand","page checked 2026-12-19",["https://www.aps.com/en/Residential/Service-Plans/Compare-Service-Plans/Time-of-Use-4pm-7pm-Weekdays-with-Demand-Charge"],"energy component; demand and basic service separate",[
    season([5,6,7,8,9,10],period("peak","16:00-19:00",14.227,WD),period("offPeak",REST,5.943)),
    season([11,12,1,2,3,4],period("peak","16:00-19:00",9.932,WD),period("superOffPeak","10:00-15:00",3.495,WD),period("offPeak",REST,5.938))],
    "Highest on-peak hourly demand billed; adjustors, taxes, fixed fees additional.",demandUSDPerKw=dict(summer=19.585,winter=13.747))
add("Salt River Project","AZ","E-28 Conserve 6-9 p.m.","2025-11 billing cycle; page checked 2026-12-19",["https://www.srpnet.com/srp-preparedness.aspx/price-plans/residential-electric/compare-plans","https://www.srpnet.com/v3/assets/bltefc1fc708dcc94e7/blt1ef44c9f285f9cf8/2025_Ratebook_E-28.pdf"],"published energy price comparison",[
    season([11,12,1,2,3,4],period("peak","18:00-21:00",15.08,WD),period("superOffPeak","08:00-15:00",4.32),period("offPeak",REST,13.55)),
    season([5,6,9,10],period("peak","18:00-21:00",18.85,WD),period("superOffPeak","08:00-15:00",3.95),period("offPeak",REST,15.06)),
    season([7,8],period("peak","18:00-21:00",40.20,WD),period("superOffPeak","08:00-15:00",6.61),period("offPeak",REST,12.76))],
    "Mountain Standard Time; monthly service charge separate.")
add("Dominion Energy Virginia","VA","Off-Peak Plan","page checked 2026-12-19",["https://www.dominionenergy.com/virginia/rates-and-tariffs/off-peak-plan"],"published tier rates",[
    season([5,6,7,8,9],period("peak","15:00-18:00",31.0288,WD),period("superOffPeak","00:00-05:00",13.3359),period("offPeak",REST,15.1240)),
    season([10,11,12,1,2,3,4],period("peak","06:00-09:00;17:00-20:00",27.0811,WD),period("superOffPeak","00:00-05:00",14.9402),period("offPeak",REST,15.5625))],
    "Weekends/holidays off or super-off peak. Smart meter required.",fixedUSDPerMonth=7.58)
add("Georgia Power","GA","Overnight Advantage TOU-OA","page checked 2026-12-19",["https://www.georgiapower.com/residential/rate-plans/overnight-advantage.html"],"displayed base energy only",[
    season(SUM,period("peak","14:00-19:00",29.7868,WD),period("superOffPeak","23:00-07:00",2.1859),period("offPeak",REST,10.1676)),
    season(WIN,period("superOffPeak","23:00-07:00",2.1859),period("offPeak",REST,10.1676))],
    "The same page shows a conflicting rounded promotional illustration (30.3/10.4/2.3 cents). Values are the detailed labeled rates; fuel, fees, taxes extra. Recheck tariff before calculator activation.")
add("DTE Electric","MI","D1.1 Time of Day 3-7 p.m.","2025-02-06 (March 2026 rate card)",["https://www.dteenergy.com/content/dam/dteenergy/deg/website/residential/Service-Request/pricing/residential-pricing-options/ResidentialElectricRateCard.pdf"],"capacity plus non-capacity energy and distribution charge combined",[
    season(SUM,period("peak","15:00-19:00",24.133,"weekdays"),period("offPeak",REST,18.435)),
    season(WIN,period("peak","15:00-19:00",20.045,"weekdays"),period("offPeak",REST,18.435))],
    "Calculated energy components and 9.726¢ distribution (e.g. summer peak 5.360+9.047+9.726). Other riders may apply; service charge $8.50 offset by RIA credit $8.50.")
add("Sacramento Municipal Utility District","CA","5-8 p.m. Time-of-Day","2026 rate page",["https://www.smud.org/account/rates/residential-rates","https://www.smud.org/Rate-Information/Residential-rates/Time-of-Day-5-8pm-Rate/Time-of-Day-Cost-Estimator"],"published energy prices",[
    season(SUM,period("peak","17:00-20:00",37.65,WD),period("midPeak","12:00-17:00;20:00-24:00",21.39,WD),period("offPeak",REST,15.50)),
    season(WIN,period("peak","17:00-20:00",17.76,WD),period("offPeak",REST,12.85))],
    "Base fixed and other charges separate; EV discount may apply.")
add("Portland General Electric","OR","Time of Day","2026-07-08 rate adjustment",["https://stage.portlandgeneral.com/about/info/pricing-plans/time-of-day","https://portlandgeneral.com/about/info/rates-and-regulatory/tariff"],"published energy price",[
    season(ALL,period("peak","17:00-21:00",43.13,WD),period("midPeak","07:00-17:00",16.70,WD),period("offPeak",REST,8.93))],
    "July prices; regulatory page lists later price summaries. Refresh before activation.")
add("Wisconsin Electric Power / We Energies","WI","Residential Rg2","page checked 2026-12-19",["https://www.we-energies.com/services/time-of-use-wi","https://www.we-energies.com/services/time-of-use"],"published comparison energy prices",[
    season(ALL,period("peak","07:00-19:00",30.084,WD),period("offPeak",REST,10.028))],
    "Selected 07:00-19:00 option; customer can choose 08-20, 09-21, 10-22.",customerCentsPerDay=49.3150,additionalMeterCentsPerDay=5.9510)
add("Evergy Missouri Metro","MO","RTOU Nights & Weekends","2025-04-21",["https://www.evergy.com/-/media/documents/billing/missouri/detailed_tariffs_mo/mo-metro-rate.pdf#page=16"],"filed base energy prices",[
    season(SUM,period("peak","16:00-20:00",33.803,WD),period("superOffPeak","00:00-06:00",5.633),period("offPeak",REST,11.268)),
    season(WIN,period("peak","16:00-20:00",27.642,WD),period("superOffPeak","00:00-06:00",4.675),period("offPeak",REST,10.840))],
    "Rates in dated tariff; riders and newer revisions may apply.",fixedUSDPerMonth=12)
add("Puget Sound Energy","WA","Schedule 307","2026-05-01",["https://www.pse.com/-/media/Project/PSE/Portal/Digital%20Welcome%20Packet/Welcome-Packet-Residential-Electric-With-Business.pdf#page=15","https://www.pse.com/en/account-and-billing/time-of-use/tou-faq"],"published total electricity charge before separately listed adjustment factors",[
    season([4,5,6,7,8,9],period("peak","17:00-20:00",34.1951,WD),period("offPeak",REST,11.4962)),
    season([10,11,12,1,2,3],period("peak","07:00-10:00;17:00-20:00",53.9210,WD),period("offPeak",REST,11.4962))],
    "Weekends and legal holidays off-peak; May dated snapshot; renew from current price summary.",fixedUSDPerMonth=7.49)
add("Duke Energy Carolinas","SC","Schedule RT","2026-11-01",["https://dms.psc.sc.gov/Attachments/Matter/50afb3aa-0485-4f82-a502-a027ac28f999#page=65","https://www.duke-energy.com/home/billing/rates"],"filed Duke energy rates; demand and riders additional",[
    season([5,6,7,8,9],period("peak","18:00-21:00",22.1917,WD),period("superOffPeak","01:00-06:00",6.5613),period("offPeak",REST,10.2396)),
    season([10,11,12,1,2,3,4],period("peak","06:00-09:00",22.1917,WD),period("superOffPeak","01:00-03:00;11:00-16:00",6.5613),period("offPeak",REST,10.2396))],
    "Duke tariff filed at state regulator; direct utility PDF for NC blocked. SC territory only; 30-min demands.",fixedUSDPerMonth=13.09,onPeakDemandUSDPerKw=2.02,maxDemandUSDPerKw=4.72)
add("Commonwealth Edison","IL","Rate BEST","2026-08-21 (Sep 2026–May 2027 bills)",["https://azure-na-assets.contentstack.com/v3/assets/blt3ebb3fed6084be2a/blt05c0a20ca37bcb9d/117_Rate%20BEST%20Supply%20Charges_Informational%20Sheet_Info%20Sheet%2070mpt.pdf","https://www.comed.com/ways-to-save/for-your-home/manage-my-energy/time-of-day-pricing"],"electric supply component only",[
    season(SUM,period("morning","06:00-13:00",3.778),period("peak","13:00-19:00",16.596),period("evening","19:00-21:00",5.793),period("superOffPeak","21:00-06:00",2.830)),
    season(WIN,period("morning","06:00-13:00",4.656),period("peak","13:00-19:00",14.700),period("evening","19:00-21:00",6.009),period("superOffPeak","21:00-06:00",3.394))],
    "Revised tariff Sheet 70 applies Sep 2026 to May 2027; for earlier summer Jun-Aug 2026 figures 3.778/16.594/5.793/2.829. Delivery rates, PJM and other charges separate; post-May 2027 prices not published in sheet.")
add("Consumers Energy","MI","RSP Residential Summer On-Peak Basic","2026-05-01",["https://www.consumersenergy.com/-/media/CE/Documents/rates/electric-rate-book.ashx?hash=3EC495A835F623EFFD51C5486014D83F&la=en","https://www.consumersenergy.com/residential/account-and-billing/rates/summer-rate"],"calculated power supply + distribution (MPSC D-14.00 and D-18.00)",[
    season(SUM,period("peak","14:00-19:00",24.5237,"weekdays including weekday holidays when applicable"),period("offPeak",REST,19.7303)),
    season(WIN,period("flat","00:00-24:00",17.6329))],
    "Tariff resolved discrepancy in FAQ: 10.3970 cents supply only + 9.3333 distribution = 19.7303 cents off-peak. PSCR, securitization, other surcharges and taxes excluded.",fixedUSDPerMonth=8)
add("Xcel Energy / Public Service Company of Colorado","CO","RE-TOU","2026-01-01 (NLR URDB approved March 2026)",["https://apps.openei.org/USURDB/rate/view/69bd927af5cd25efec0e9aad","https://co.my.xcelenergy.com/s/billing-payment/residential-rates/time-of-use-pricing","https://xcelnew.my.salesforce.com/sfc/p/1U0000011ttV/a/8b000002Y8xL/kYe61yf.9xyigvh2701Az49XLgU2izDS8ShGaCXiwsQ"],"dated NLR expert-verified URDB tariff rates",[
    season(SUM,period("peak","17:00-21:00",38.109,"weekdays"),period("offPeak",REST,13.926)),
    season(WIN,period("peak","17:00-21:00",32.832,"weekdays"),period("offPeak",REST,12.165))],
    "Official Xcel rate book PDF viewer returned Salesforce shell. NLR URDB record provides Jan 2026 rates and schedule, not verified as Dec current revision. Hold until direct current tariff is retrieved.",presetStatus="hold")
# Data source list is preserved with every plan.
write("tou_tariff_presets",rows,sorted({u for r in rows for u in r["sourceUrls"]}),"published rate versions 2025–2026; checked 2026-12-19",{"energy":"cents/kWh","hours":"local clock time","fixed charges":"USD/month or cents/day","demand":"USD/kW/month"},method="Manual transcription from named official company/commission documents. Explicit rate component; periods with REST are complement of other periods, super-off-peak is the cheapest special period. Rates may have changed after source's effective date. Presets for research, tariff validation and all bill components required for billing simulation.")
