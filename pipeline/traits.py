"""The trait catalogue: every yes/no statement the game can offer, and how it is
read from the survey.

Each row is (id, family, label, mask). Labels describe one person.
Traits in one family overlap or exclude each other by definition (two age bands, two
states), so a puzzle never spreads one family over two rounds.

Left out on purpose: race, ethnicity, ancestry, religion, disability, citizenship,
immigration, language, public assistance and same-sex couple status.
"""
import numpy as np

STATES = {1:"Alabama",2:"Alaska",4:"Arizona",5:"Arkansas",6:"California",8:"Colorado",9:"Connecticut",10:"Delaware",
11:"the District of Columbia",12:"Florida",13:"Georgia",15:"Hawaii",16:"Idaho",17:"Illinois",18:"Indiana",19:"Iowa",
20:"Kansas",21:"Kentucky",22:"Louisiana",23:"Maine",24:"Maryland",25:"Massachusetts",26:"Michigan",27:"Minnesota",
28:"Mississippi",29:"Missouri",30:"Montana",31:"Nebraska",32:"Nevada",33:"New Hampshire",34:"New Jersey",35:"New Mexico",
36:"New York",37:"North Carolina",38:"North Dakota",39:"Ohio",40:"Oklahoma",41:"Oregon",42:"Pennsylvania",44:"Rhode Island",
45:"South Carolina",46:"South Dakota",47:"Tennessee",48:"Texas",49:"Utah",50:"Vermont",51:"Virginia",53:"Washington",
54:"West Virginia",55:"Wisconsin",56:"Wyoming"}

def build(d):
    T = []
    def add(id, fam, label, m): T.append((id, fam, label, np.asarray(m, dtype=bool)))
    a = d.AGEP.values
    btw = lambda x, lo, hi: (x >= lo) & (x <= hi)
    isin = lambda x, *v: np.isin(x, v)

    # --- age
    for id, lab, lo, hi in [("u5","Is under 5",0,4),("u10","Is under 10",0,9),("u18","Is under 18",0,17),("5_17","Is aged 5 to 17",5,17),
        ("teen","Is a teenager, 13 to 19",13,19),("18_24","Is aged 18 to 24",18,24),("20s","Is in their 20s",20,29),
        ("30s","Is in their 30s",30,39),("40s","Is in their 40s",40,49),("50s","Is in their 50s",50,59),("60s","Is in their 60s",60,69),
        ("70s","Is in their 70s",70,79),("25_34","Is aged 25 to 34",25,34),("35_44","Is aged 35 to 44",35,44),("45_64","Is aged 45 to 64",45,64),
        ("65p","Is 65 or older",65,199),("75p","Is 75 or older",75,199),("80p","Is 80 or older",80,199),("50p","Is 50 or older",50,199),
        ("u30","Is under 30",0,29),("18_49","Is aged 18 to 49",18,49),
        ("40p","Is 40 or older",40,199),("u40","Is under 40",0,39),("30_59","Is aged 30 to 59",30,59),("25_54","Is aged 25 to 54",25,54)]:
        add("age_"+id, "age", lab, btw(a, lo, hi))

    # --- place
    st = d.STATE.values
    top = list(d.groupby("STATE").PWGTP.sum().sort_values(ascending=False).index.astype(int))
    for c in [6,48,12,36,42,17,39,13,37,26,34,51,53,4,25,47]:
        add(f"st_{c}", "place", "Lives in "+STATES[c], st == c)
    for id, lab, s in [
        ("ne","Lives in New England",(9,23,25,33,44,50)),
        ("midatl","Lives in New York, New Jersey or Pennsylvania",(34,36,42)),
        ("mtn","Lives in the Mountain states, Montana to Arizona",(4,8,16,30,32,35,49,56)),
        ("plains","Lives in the Plains states, North Dakota to Missouri",(19,20,27,29,31,38,46)),
        ("lakes","Lives in Ohio, Michigan, Indiana, Illinois or Wisconsin",(17,18,26,39,55)),
        ("pac","Lives in a state on the Pacific",(2,6,15,41,53)),
        ("gulf","Lives in a state on the Gulf coast",(1,12,22,28,48)),
        ("mex","Lives in a state on the Mexican border",(4,6,35,48)),
        ("midw","Lives in the Midwest",(17,18,26,39,55,19,20,27,29,31,38,46)),
        ("west","Lives in the West",(4,8,16,30,32,35,49,56,2,6,15,41,53)),
        ("neast","Lives in the Northeast",(9,23,25,33,44,50,34,36,42)),
        ("south","Lives in the South",(10,11,12,13,24,37,45,51,54,1,21,28,47,5,22,40,48)),
        ("big4","Lives in California, Texas, Florida or New York",(6,48,12,36)),
        ("top10","Lives in one of the 10 most populous states",top[:10]),
        ("low25","Lives in one of the 25 least populous states",[c for c in top if c != 11][-25:]),
        ("atl","Lives in a state on the Atlantic, Maine to Florida",(23,33,25,44,9,36,34,10,24,51,37,45,13,12)),
        ("inland","Lives in a state with no ocean or Gulf coast",[c for c in STATES if c not in (23,33,25,44,9,36,34,10,24,51,37,45,13,12,1,28,22,48,6,41,53,2,15,11)]),
        ("carol","Lives in North or South Carolina",(37,45))]:
        add("pl_"+id, "place", lab, isin(st, *s))

    add("sex_f", "sex", "Is female", d.SEX.values == 2)
    add("sex_m", "sex", "Is male", d.SEX.values == 1)

    # --- marriage and household
    mar, mt = d.MAR.values, d.MARHT.values
    add("mar_now", "marital", "Is married", mar == 1)
    add("mar_div", "marital", "Is divorced", mar == 3)
    add("mar_wid", "marital", "Is widowed", mar == 2)
    add("mar_nev", "marital", "Is 15 or older and has never married", (mar == 5) & (a >= 15))
    add("mar_nev30", "marital", "Is 30 or older and has never married", (mar == 5) & (a >= 30))
    add("mar_twice", "marital", "Has been married two or more times", mt >= 2)
    add("mar_ever", "marital", "Has ever been married", mt >= 1)
    np_, hh, rel = d.NP.values, d.TYPEHUGQ.values == 1, d.RELSHIPP.values
    add("hh_1", "hhsize", "Lives alone", hh & (np_ == 1))
    add("hh_2", "hhsize", "Lives in a two-person household", hh & (np_ == 2))
    add("hh_3", "hhsize", "Lives in a three-person household", hh & (np_ == 3))
    add("hh_4", "hhsize", "Lives in a four-person household", hh & (np_ == 4))
    add("hh_5p", "hhsize", "Lives with four or more other people", hh & (np_ >= 5))
    add("hh_6p", "hhsize", "Lives with five or more other people", hh & (np_ >= 6))
    add("hh_4p", "hhsize", "Lives with three or more other people", hh & (np_ >= 4))
    add("hh_multi", "hhtype", "Lives in a home with three or more generations", d.MULTG.values == 2)
    add("hh_65", "hhtype", "Shares a home with someone 65 or older", hh & (((a < 65) & (d.R65.values >= 1)) | ((a >= 65) & (d.R65.values == 2))))
    add("hh_nokid", "hhtype", "Lives in a home with no children under 18", hh & (d.HUPAC.values == 4))
    add("hh_u6", "hhtype", "Lives in a home with a child under 6", isin(d.HUPAC.values, 1, 3))
    add("hh_kidadult", "hhtype", "Is an adult in a home with a child under 18", isin(d.HUPAC.values, 1, 2, 3) & (a >= 18))
    add("hh_teen", "hhtype", "Lives in a home with a child aged 6 to 17", isin(d.HUPAC.values, 2, 3))
    add("hh_cohab", "hhtype", "Lives in the home of an unmarried couple", d.PARTNER.values >= 1)
    add("rel_parent", "hhtype", "Is an adult living in a parent’s home", isin(rel, 25, 26, 27) & (a >= 18))
    add("rel_parent25", "hhtype", "Is 25 or older and lives in a parent’s home", isin(rel, 25, 26, 27) & (a >= 25))

    # --- education
    s, sch, g, fod = d.SCHL.values, d.SCH.values, d.SCHG.values, d.FOD1P.values
    add("ed_ba", "educ", "Has a bachelor’s degree or higher", s >= 21)
    add("ed_baonly", "educ", "Has a bachelor’s as their highest degree", s == 21)
    add("ed_grad", "educ", "Has a graduate or professional degree", s >= 22)
    add("ed_ma", "educ", "Has a master’s as their highest degree", s == 22)
    add("ed_doc", "educ", "Has a doctorate or a professional degree", s >= 23)
    add("ed_hs", "educ", "Finished high school and went no further", isin(s, 16, 17))
    add("ed_some", "educ", "Has some college but no degree", isin(s, 18, 19))
    add("ed_aa", "educ", "Has an associate’s as their highest degree", s == 20)
    add("ed_noba25", "educ", "Is 25 or older without a bachelor’s degree", (a >= 25) & (s < 21))
    add("ed_col", "educ", "Has attended college, with or without a degree", s >= 18)
    add("ed_hs25", "educ", "Is 25 or older and never attended college", (a >= 25) & (s < 18))
    add("sch_any", "school", "Is enrolled in school or college", isin(sch, 2, 3))
    add("sch_col", "school", "Is enrolled in college or graduate school", g >= 15)
    add("sch_grad", "school", "Is enrolled in graduate or professional school", g == 16)
    add("sch_priv", "school", "Attends private school or college, or is homeschooled", sch == 3)
    add("sch_hs", "school", "Is in high school", btw(g, 11, 14))
    add("sch_k8", "school", "Is in kindergarten to eighth grade", btw(g, 2, 10))
    for id, lab, lo, hi in [("bus","business",6200,6299),("edu","education",2300,2399),("eng","engineering",2400,2599),
        ("soc","social science",5500,5599),("heal","a health field",6100,6199),("arts","the arts",6000,6099),
        ("comp","computing",2100,2107),("bio","biology",3600,3699)]:
        add("fod_"+id, "field", f"Has a bachelor’s degree in {lab}", btw(fod, lo, hi) | btw(d.FOD2P.values, lo, hi))

    # --- work. Occupation is also recorded for people who left a job in the past five
    # years, so every job trait also requires a current job.
    esr = d.ESR.values
    emp = isin(esr, 1, 2, 4, 5)
    o, ind, cow, hrs = d.OCCP.values, d.INDP.values, d.COW.values, d.WKHP.values
    add("wk_emp", "status", "Has a job", emp)
    add("wk_nilf", "status", "Is 16 or older, not working or looking for work", esr == 6)
    add("wk_nilf_u65", "status", "Is 25 to 64, not working or looking for work", (esr == 6) & btw(a, 25, 64))
    for id, lab, m in [
        ("mgr","Works as a manager",btw(o,10,440)),
        ("exec","Works in management, business or finance",btw(o,10,960)),
        ("stem","Works in computing, engineering or science",btw(o,1005,1980)),
        ("comp","Works in a computer or math job",btw(o,1005,1240)),
        ("edu","Works as a teacher or in another education job",btw(o,2205,2555)),
        ("med","Works as a health professional or technician",btw(o,3000,3550)),
        ("hcs","Works in health care support, such as home aide",btw(o,3601,3655)),
        ("food","Works in a food preparation or serving job",btw(o,4000,4160)),
        ("clean","Works in cleaning, building or grounds care",btw(o,4200,4255)),
        ("care","Works in personal care, such as childcare or hair",btw(o,4330,4655)),
        ("sale","Works in a sales job",btw(o,4700,4965)),
        ("off","Works in an office or administrative job",btw(o,5000,5940)),
        ("con","Works in construction or extraction",btw(o,6200,6950)),
        ("rep","Works in installation, maintenance or repair",btw(o,7000,7640)),
        ("prod","Works in a production job, such as machinist",btw(o,7700,8990)),
        ("trn","Works in transportation or moving materials",btw(o,9005,9760)),
        ("ihc","Works in the health care industry",btw(ind,7970,8290)),
        ("ik12","Works at an elementary or secondary school",ind==7860),
        ("icol","Works at a college or university",ind==7870),
        ("ihos","Works at a hospital",isin(ind,8191,8192)),
        ("iret","Works in retail trade",btw(ind,4670,5791)),
        ("icon","Works in the construction industry",ind==770),
        ("imfg","Works in manufacturing",btw(ind,1070,3990)),
        ("irest","Works at a restaurant or bar",isin(ind,8680,8690)),
        ("ipub","Works in public administration",btw(ind,9370,9590)),
        ("iwar","Works in transportation or warehousing",btw(ind,6070,6390)),
        ("ifin","Works in finance or insurance",btw(ind,6871,6992)),
        ("ipro","Works in professional or technical services",btw(ind,7270,7490))]:
        add("job_"+id, "job", lab, emp & m)
    add("cow_self", "employer", "Is self-employed", emp & isin(cow, 6, 7))
    add("cow_gov", "employer", "Works for a government", emp & isin(cow, 3, 4, 5))
    add("cow_loc", "employer", "Works for a local government", emp & (cow == 3))
    add("cow_npo", "employer", "Works for a private nonprofit", emp & (cow == 2))
    add("cow_priv", "employer", "Works for a private for-profit company", emp & (cow == 1))
    add("hr_50", "hours", "Usually works 50 or more hours a week", emp & (hrs >= 50))
    add("hr_60", "hours", "Usually works 60 or more hours a week", emp & (hrs >= 60))
    add("hr_40", "hours", "Usually works exactly 40 hours a week", emp & (hrs == 40))
    add("hr_ft", "hours", "Usually works 35 or more hours a week", emp & (hrs >= 35))
    add("hr_41", "hours", "Usually works more than 40 hours a week", emp & (hrs > 40))
    add("hr_pt", "hours", "Usually works under 35 hours a week", emp & (hrs < 35))
    add("hr_20", "hours", "Usually works 20 hours a week or less", emp & (hrs <= 20))
    jw, jt, dep = d.JWTRNS.values, d.JWMNP.values, d.JWDP.values
    add("com_home", "commute", "Usually works from home", jw == 11)
    add("com_solo", "commute", "Usually drives to work alone", (jw == 1) & (d.JWRIP.values == 1))
    add("com_pool", "commute", "Usually carpools to work", (jw == 1) & (d.JWRIP.values >= 2))
    add("com_pub", "commute", "Usually takes public transit to work", isin(jw, 2, 3, 4, 5, 6))
    add("com_walk", "commute", "Usually walks to work", jw == 10)
    add("com_45", "ctime", "Commutes 45 minutes or more each way", jt >= 45)
    add("com_60", "ctime", "Commutes an hour or more each way", jt >= 60)
    add("com_10", "ctime", "Commutes under 10 minutes each way", jt < 10)
    add("com_20", "ctime", "Commutes under 20 minutes each way", jt < 20)
    add("com_30", "ctime", "Commutes 30 minutes or more each way", jt >= 30)
    add("com_15", "ctime", "Commutes 15 minutes or more each way", jt >= 15)
    add("dep_6", "leave", "Leaves for work between midnight and 6 a.m.", dep <= 30)
    add("dep_5", "leave", "Leaves for work between midnight and 5 a.m.", dep <= 18)
    add("dep_7", "leave", "Leaves for work between 7 and 8 a.m.", btw(dep, 43, 54))
    add("dep_8", "leave", "Leaves for work between midnight and 8 a.m.", dep <= 54)
    add("dep_9", "leave", "Leaves for work between 9 a.m. and midnight", dep >= 67)
    add("dep_12", "leave", "Leaves for work between noon and midnight", dep >= 91)

    # --- money. Dollar amounts are brought to 2024 dollars with the survey's own factor.
    adj = d.ADJINC.values.astype("float64") / 1e6
    pi, hi = d.PINCP.values * adj, d.HINCP.values * adj
    add("inc_100", "income", "Has a personal income of $100,000 or more", pi >= 100_000)
    add("inc_150", "income", "Has a personal income of $150,000 or more", pi >= 150_000)
    add("inc_200", "income", "Has a personal income of $200,000 or more", pi >= 200_000)
    add("inc_75", "income", "Has a personal income of $75,000 or more", pi >= 75_000)
    add("inc_50", "income", "Has a personal income of $50,000 or more", pi >= 50_000)
    add("inc_25", "income", "Has a personal income of $25,000 or more", pi >= 25_000)
    add("inc_50_75", "income", "Has a personal income of $50,000 to $75,000", (pi >= 50_000) & (pi < 75_000))
    add("inc_25_50", "income", "Has a personal income of $25,000 to $50,000", (pi >= 25_000) & (pi < 50_000))
    add("inc_u25", "income", "Is 25 or older with a personal income under $25,000", (a >= 25) & (pi < 25_000))
    add("hinc_100", "hincome", "Has household income of $100,000 or more", hi >= 100_000)
    add("hinc_150", "hincome", "Has household income of $150,000 or more", hi >= 150_000)
    add("hinc_200", "hincome", "Has household income of $200,000 or more", hi >= 200_000)
    add("hinc_250", "hincome", "Has household income of $250,000 or more", hi >= 250_000)
    add("hinc_u50", "hincome", "Has household income under $50,000", hh & (hi < 50_000))
    add("hinc_50_100", "hincome", "Has household income of $50,000 to $100,000", (hi >= 50_000) & (hi < 100_000))
    add("ret_ss", "retire", "Receives Social Security income", d.SSP.values > 0)
    add("ret_pen", "retire", "Receives a pension or other retirement income", d.RETP.values > 0)
    add("ret_int", "invest", "Has interest, dividend or rental income", d.INTP.values > 0)
    add("ins_care", "insure", "Is covered by Medicare", d.HINS3.values == 1)
    add("ins_emp", "insure", "Has health insurance through an employer or union", d.HINS1.values == 1)
    add("ins_own", "insure", "Has health insurance bought directly from an insurer", d.HINS2.values == 1)
    add("ins_mil", "insure", "Is covered by TRICARE or other military health care", d.HINS5.values == 1)

    # --- home
    ten, b, yb, bd = d.TEN.values, d.BLD.values, d.YRBLT.values, d.BDSP.values
    add("ten_rent", "tenure", "Lives in a rented home", ten == 3)
    add("ten_mort", "tenure", "Lives in a home owned with a mortgage or loan", ten == 1)
    add("ten_free", "tenure", "Lives in a home owned free and clear", ten == 2)
    add("ten_own", "tenure", "Lives in a home someone there owns", isin(ten, 1, 2))
    add("bld_det", "building", "Lives in a detached house", b == 2)
    add("bld_att", "building", "Lives in a townhouse or other attached house", b == 3)
    add("bld_apt", "building", "Lives in an apartment", btw(b, 4, 9))
    add("bld_50", "building", "Lives in a building with 50 or more apartments", b == 9)
    add("bld_20", "building", "Lives in a building with 20 or more apartments", isin(b, 8, 9))
    add("bld_mob", "building", "Lives in a mobile home", b == 1)
    add("bld_24", "building", "Lives in a building with two to four apartments", isin(b, 4, 5))
    add("bld_share", "building", "Lives in a townhouse, apartment or other attached home", btw(b, 3, 9))
    add("yr_40", "built", "Lives in a home built before 1940", yb == 1939)
    add("yr_60", "built", "Lives in a home built before 1960", yb <= 1959)
    add("yr_70s", "built", "Lives in a home built in the 1970s", yb == 1970)
    add("yr_90s", "built", "Lives in a home built in the 1990s", yb == 1990)
    add("yr_10", "built", "Lives in a home built since 2010", yb >= 2010)
    add("yr_20", "built", "Lives in a home built since 2020", yb >= 2020)
    add("yr_00", "built", "Lives in a home built since 2000", yb >= 2000)
    add("yr_80", "built", "Lives in a home built before 1980", yb <= 1970)
    add("bd_5", "beds", "Lives in a home with five or more bedrooms", bd >= 5)
    add("bd_4", "beds", "Lives in a home with exactly four bedrooms", bd == 4)
    add("bd_2", "beds", "Lives in a home with exactly two bedrooms", bd == 2)
    add("bd_1", "beds", "Lives in a one-bedroom home or a studio", bd <= 1)
    add("bd_3", "beds", "Lives in a home with exactly three bedrooms", bd == 3)
    add("bd_4p", "beds", "Lives in a home with four or more bedrooms", bd >= 4)
    mv = d.MV.values
    add("mv_1", "tenancy", "Household moved into its home in the past year", mv == 1)
    add("mv_20", "tenancy", "Household moved in 20 or more years ago", mv >= 6)
    add("mv_30", "tenancy", "Household moved in 30 or more years ago", mv == 7)
    add("mv_10", "tenancy", "Household moved in 10 to 19 years ago", mv == 5)
    add("mv_10p", "tenancy", "Household moved in 10 or more years ago", mv >= 5)
    add("mv_u5", "tenancy", "Household moved in less than five years ago", isin(mv, 1, 2, 3))
    v, r = d.VALP.values, d.RNTP.values
    own = isin(ten, 1, 2)
    add("val_1m", "cost", "Lives in an owned home worth $1 million or more", own & (v >= 1_000_000))
    add("val_500", "cost", "Lives in an owned home worth $500,000 or more", own & (v >= 500_000))
    add("val_300", "cost", "Lives in an owned home worth $300,000 or more", own & (v >= 300_000))
    add("val_u200", "cost", "Lives in an owned home worth under $200,000", own & (v < 200_000))
    add("rent_2k", "cost", "Lives in a home rented for $2,000 or more a month", (ten == 3) & (r >= 2000))
    add("rent_1k", "cost", "Lives in a home rented for under $1,000 a month", (ten == 3) & (r < 1000))
    ve = d.VEH.values
    add("veh_0", "vehicles", "Lives in a household with no vehicle", ve == 0)
    add("veh_1", "vehicles", "Lives in a household with one vehicle", ve == 1)
    add("veh_2", "vehicles", "Lives in a household with two vehicles", ve == 2)
    add("veh_3p", "vehicles", "Lives in a household with three or more vehicles", ve >= 3)
    add("veh_01", "vehicles", "Lives in a household with one vehicle or none", ve <= 1)
    add("veh_4p", "vehicles", "Lives in a household with four or more vehicles", ve >= 4)
    hf = d.HFL.values
    add("heat_gas", "heat", "Lives in a home heated by utility gas", hf == 1)
    add("heat_el", "heat", "Lives in a home heated by electricity", hf == 3)
    add("heat_prop", "heat", "Lives in a home heated by propane or bottled gas", hf == 2)
    add("heat_oil", "heat", "Lives in a home heated by fuel oil or kerosene", hf == 4)
    add("lot_1", "lot", "Lives in a house on an acre or more", isin(d.ACR.values, 2, 3))
    add("lot_10", "lot", "Lives in a house on 10 acres or more", d.ACR.values == 3)
    e = d.ELEP.values
    add("el_200", "power", "Has household electric bills of $200 or more a month", e >= 200)
    add("el_300", "power", "Has household electric bills of $300 or more a month", e >= 300)
    add("dev_nopc", "devices", "Lives in a home with no laptop or desktop computer", d.LAPTOP.values == 2)
    add("dev_notab", "devices", "Lives in a home with no tablet computer", d.TABLET.values == 2)

    # --- moving and service
    mig, ms, pob = d.MIG.values, d.MIGSP.values, d.POBP.values
    add("mig_any", "moved", "Lived at a different address a year ago", isin(mig, 2, 3))
    add("mig_st", "moved", "Lived in a different state a year ago", (mig == 3) & (ms <= 56) & (ms != st))
    add("born_here", "birth", "Lives in the state where they were born", pob == st)
    add("born_else", "birth", "Was born in a different state than they live in", (pob <= 56) & (pob != st))
    add("vet", "service", "Served on active duty in the past", d.MIL.values == 2)
    # A trait below 2% nationally would nearly always end the game in one pick.
    w = d.PWGTP.values.astype("float64"); tot = w.sum()
    return [t for t in T if w[t[3]].sum() / tot >= 0.02]
