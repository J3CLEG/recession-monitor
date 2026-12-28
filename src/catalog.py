"""Series catalog for the Recession Monitor.

Each entry: key -> (FRED id, label, group, unit, change mode, decimals, scale, source, bad direction)
  unit:  pct | pp | k (thousands of people) | m (millions) | idx | hrs | wks | ratio | usd | bn | units
  mode:  diff  -> compare in points (rates, spreads, diffusion indexes)
         pct   -> compare in percent (levels)
  bad:   up | down | none   (which direction is the unfavorable one, for coloring)
All series are official releases mirrored by FRED (St. Louis Fed).
"""
BLS_H = "BLS household survey (CPS)"
BLS_E = "BLS payroll survey (CES)"
BLS_J = "BLS JOLTS"
BLS_L = "BLS local area unemployment (LAUS)"
DOL = "Dept. of Labor weekly claims"
FED = "Federal Reserve Board"
TSY = "Federal Reserve H.15"

S = {
 # ---------- leading ----------
 "yc_10y3m": ("T10Y3M", "Yield curve: 10-year minus 3-month", "leading", "pp", "diff", 2, 1, TSY, "down"),
 "yc_10y2y": ("T10Y2Y", "Yield curve: 10-year minus 2-year", "leading", "pp", "diff", 2, 1, TSY, "down"),
 "claims": ("ICSA", "Initial jobless claims (weekly)", "leading", "k", "pct", 0, .001, DOL, "up"),
 "claims4": ("IC4WSA", "Initial claims, 4-week average", "leading", "k", "pct", 0, .001, DOL, "up"),
 "cont_claims": ("CCSA", "Continuing claims", "leading", "k", "pct", 0, .001, DOL, "up"),
 "permits": ("PERMIT", "Building permits (annual rate)", "leading", "k", "pct", 0, 1, "Census Bureau", "down"),
 "starts": ("HOUST", "Housing starts (annual rate)", "leading", "k", "pct", 0, 1, "Census Bureau", "down"),
 "mfg_hours": ("AWHMAN", "Factory workweek (production workers)", "leading", "hrs", "diff", 1, 1, BLS_E, "down"),
 "temp_help": ("TEMPHELPS", "Temp-help jobs", "leading", "k", "pct", 0, 1, BLS_E, "down"),
 "sentiment": ("UMCSENT", "Consumer sentiment (U. Michigan)", "leading", "idx", "diff", 1, 1, "University of Michigan", "down"),
 "capex_orders": ("NEWORDER", "Core capital goods orders", "leading", "bn", "pct", 1, .001, "Census Bureau", "down"),
 "durables": ("DGORDER", "Durable goods orders", "leading", "bn", "pct", 1, .001, "Census Bureau", "down"),
 "hy_spread": ("BAMLH0A0HYM2", "High-yield credit spread", "leading", "pp", "diff", 2, 1, "ICE BofA", "up"),
 "bbb_spread": ("BAMLC0A4CBBB", "BBB credit spread", "stress", "pp", "diff", 2, 1, "ICE BofA", "up"),
 "nfci": ("NFCI", "Financial conditions (Chicago Fed)", "leading", "idx", "diff", 2, 1, "Chicago Fed", "up"),
 "sp500": ("SP500", "S&P 500", "leading", "idx", "pct", 0, 1, "S&P Dow Jones Indices", "down"),
 "sloos": ("DRTSCILM", "Banks tightening business-loan standards (net %)", "leading", "pct", "diff", 1, 1, FED + " loan officer survey", "up"),
 "openings": ("JTSJOL", "Job openings", "leading", "k", "pct", 0, 1, BLS_J, "down"),
 "quits": ("JTSQUR", "Quits rate", "leading", "pct", "diff", 1, 1, BLS_J, "down"),
 "hires": ("JTSHIR", "Hires rate", "leading", "pct", "diff", 1, 1, BLS_J, "down"),
 "layoffs": ("JTSLDR", "Layoffs rate", "leading", "pct", "diff", 1, 1, BLS_J, "up"),
 "philly": ("GACDFSA066MSFRBPHI", "Philadelphia Fed factory index", "leading", "idx", "diff", 1, 1, "Philadelphia Fed", "down"),
 "philly_orders": ("NOCDFSA066MSFRBPHI", "Philadelphia Fed new orders", "leading", "idx", "diff", 1, 1, "Philadelphia Fed", "down"),
 "philly_emp": ("NECDFSA066MSFRBPHI", "Philadelphia Fed employment", "leading", "idx", "diff", 1, 1, "Philadelphia Fed", "down"),
 "empire": ("GACDISA066MSFRBNY", "Empire State factory index (NY Fed)", "leading", "idx", "diff", 1, 1, "New York Fed", "down"),
 "dallas": ("BACTSAMFRBDAL", "Dallas Fed factory index", "leading", "idx", "diff", 1, 1, "Dallas Fed", "down"),
 "kc_lmci": ("FRBKCLMCIM", "KC Fed labor market momentum", "leading", "idx", "diff", 2, 1, "Kansas City Fed", "down"),
 "vehicles": ("TOTALSA", "Vehicle sales (annual rate)", "leading", "m", "pct", 1, 1, "BEA", "down"),
 # ---------- coincident ----------
 "payrolls": ("PAYEMS", "Nonfarm payrolls", "coincident", "k", "pct", 0, 1, BLS_E, "down"),
 "indpro": ("INDPRO", "Industrial production", "coincident", "idx", "pct", 1, 1, FED, "down"),
 "real_income": ("W875RX1", "Real income excluding transfers", "coincident", "bn", "pct", 0, 1, "BEA", "down"),
 "real_sales": ("CMRMTSPL", "Real business sales", "coincident", "bn", "pct", 0, .001, "BEA / Census", "down"),
 "real_retail": ("RRSFS", "Real retail sales", "coincident", "bn", "pct", 1, .001, "Census / St. Louis Fed", "down"),
 "real_pce": ("PCEC96", "Real consumer spending", "coincident", "bn", "pct", 0, 1, "BEA", "down"),
 "gdp": ("GDPC1", "Real GDP (quarterly)", "coincident", "bn", "pct", 0, 1, "BEA", "down"),
 "gdi": ("A261RX1Q020SBEA", "Real gross domestic income (quarterly)", "coincident", "bn", "pct", 0, 1, "BEA", "down"),
 "gdpnow": ("GDPNOW", "GDPNow estimate (annualized)", "coincident", "pct", "diff", 1, 1, "Atlanta Fed", "down"),
 "sahm": ("SAHMREALTIME", "Sahm rule (real time)", "coincident", "pp", "diff", 2, 1, "Claudia Sahm / St. Louis Fed", "up"),
 "cp_prob": ("RECPROUSM156N", "Recession probability (Chauvet-Piger)", "coincident", "pct", "diff", 1, 1, "Chauvet & Piger", "up"),
 "cfnai": ("CFNAI", "Chicago Fed National Activity Index", "coincident", "idx", "diff", 2, 1, "Chicago Fed", "down"),
 "cfnai3": ("CFNAIMA3", "Chicago Fed activity index, 3-month avg", "coincident", "idx", "diff", 2, 1, "Chicago Fed", "down"),
 "hours_index": ("AWHI", "Total hours worked index", "coincident", "idx", "pct", 1, 1, BLS_E, "down"),
 "adp": ("ADPMNUSNERSA", "ADP private payrolls", "coincident", "k", "pct", 0, .001, "ADP Research", "down"),
 "usrec": ("USREC", "NBER recession months", "meta", "idx", "diff", 0, 1, "NBER", "none"),
 # ---------- lagging ----------
 "unrate": ("UNRATE", "Unemployment rate (U-3)", "lagging", "pct", "diff", 1, 1, BLS_H, "up"),
 "dur_mean": ("UEMPMEAN", "Average weeks unemployed", "lagging", "wks", "diff", 1, 1, BLS_H, "up"),
 "dur_median": ("UEMPMED", "Median weeks unemployed", "lagging", "wks", "diff", 1, 1, BLS_H, "up"),
 "inv_sales": ("ISRATIO", "Inventory-to-sales ratio", "lagging", "ratio", "diff", 2, 1, "Census Bureau", "up"),
 "ulc": ("ULCNFB", "Unit labor costs (quarterly)", "lagging", "idx", "pct", 1, 1, "BLS productivity", "up"),
 "ci_loans": ("BUSLOANS", "Business loans outstanding", "lagging", "bn", "pct", 0, 1, FED, "down"),
 # ---------- stress ----------
 "cc_delinq": ("DRCCLACBS", "Credit card delinquency rate", "stress", "pct", "diff", 2, 1, FED, "up"),
 "cons_delinq": ("DRCLACBS", "Consumer loan delinquency rate", "stress", "pct", "diff", 2, 1, FED, "up"),
 "mtg_delinq": ("DRSFRMACBS", "Mortgage delinquency rate", "stress", "pct", "diff", 2, 1, FED, "up"),
 "biz_delinq": ("DRBLACBS", "Business loan delinquency rate", "stress", "pct", "diff", 2, 1, FED, "up"),
 "cc_chargeoff": ("CORCCACBS", "Credit card charge-off rate", "stress", "pct", "diff", 2, 1, FED, "up"),
 "debt_service": ("TDSP", "Household debt service (% of income)", "stress", "pct", "diff", 2, 1, FED, "up"),
 "saving": ("PSAVERT", "Personal saving rate", "stress", "pct", "diff", 1, 1, "BEA", "down"),
 "mortgage_rate": ("MORTGAGE30US", "30-year mortgage rate", "stress", "pct", "diff", 2, 1, "Freddie Mac", "up"),
 "fed_funds": ("DFF", "Fed funds rate", "meta", "pct", "diff", 2, 1, FED, "none"),
 "ust10": ("DGS10", "10-year Treasury yield", "meta", "pct", "diff", 2, 1, TSY, "none"),
 "ust3m": ("DGS3MO", "3-month Treasury yield", "meta", "pct", "diff", 2, 1, TSY, "none"),
 "cpi": ("CPIAUCSL", "CPI (seasonally adjusted)", "meta", "idx", "pct", 1, 1, "BLS CPI", "none"),
 # ---------- labor: rates ----------
 "u1": ("U1RATE", "U-1: unemployed 15 weeks or longer", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 "u2": ("U2RATE", "U-2: job losers", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 "u4": ("U4RATE", "U-4: adds discouraged workers", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 "u5": ("U5RATE", "U-5: adds all marginally attached", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 "u6": ("U6RATE", "U-6: adds involuntary part-time", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 "part": ("CIVPART", "Labor force participation rate", "labor", "pct", "diff", 1, 1, BLS_H, "down"),
 "part_prime": ("LNS11300060", "Participation rate, ages 25-54", "labor", "pct", "diff", 1, 1, BLS_H, "down"),
 "epop": ("EMRATIO", "Employment-to-population ratio", "labor", "pct", "diff", 1, 1, BLS_H, "down"),
 "epop_prime": ("LNS12300060", "Employment-to-population, ages 25-54", "labor", "pct", "diff", 1, 1, BLS_H, "down"),
 "u_prime": ("LNS14000060", "Unemployment rate, ages 25-54", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 # reasons
 "perm_losers": ("LNS13026638", "Permanent job losers", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 "job_losers": ("LNS13023621", "All job losers", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 "temp_layoff": ("LNS13023653", "On temporary layoff", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 "job_leavers": ("LNS13023705", "Quit their job (job leavers)", "labor", "k", "pct", 0, 1, BLS_H, "none"),
 "reentrants": ("LNS13023557", "Re-entrants to the labor force", "labor", "k", "pct", 0, 1, BLS_H, "none"),
 "new_entrants": ("LNS13023569", "New entrants", "labor", "k", "pct", 0, 1, BLS_H, "none"),
 # duration
 "u_27plus": ("UEMP27OV", "Unemployed 27 weeks or longer", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 "u_lt5": ("UEMPLT5", "Unemployed under 5 weeks", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 # levels
 "unemployed": ("UNEMPLOY", "Unemployed people", "labor", "k", "pct", 0, 1, BLS_H, "up"),
 "employed": ("CE16OV", "Employed people (household survey)", "labor", "k", "pct", 0, 1, BLS_H, "down"),
 "labor_force": ("CLF16OV", "Labor force", "labor", "k", "pct", 0, 1, BLS_H, "down"),
 "population": ("CNP16OV", "Working-age population (16+)", "meta", "k", "pct", 0, 1, BLS_H, "none"),
 "full_time": ("LNS12500000", "Full-time workers", "labor", "k", "pct", 0, 1, BLS_H, "down"),
 "part_time": ("LNS12600000", "Part-time workers", "labor", "k", "pct", 0, 1, BLS_H, "none"),
 "multi_job": ("LNS12026620", "Multiple jobholders (% of employed)", "labor", "pct", "diff", 1, 1, BLS_H, "up"),
 # slack
 "pter": ("LNS12032194", "Part-time for economic reasons", "slack", "k", "pct", 0, 1, BLS_H, "up"),
 "nilf": ("LNS15000000", "Not in the labor force", "slack", "k", "pct", 0, 1, BLS_H, "up"),
 "nilf_want": ("NILFWJN", "Not in labor force, want a job now", "slack", "k", "pct", 0, 1, BLS_H, "up"),
 "marginal": ("LNU05026642", "Marginally attached (not seas. adj.)", "slack", "k", "pct", 0, 1, BLS_H, "up"),
 "discouraged": ("LNU05026645", "Discouraged workers (not seas. adj.)", "slack", "k", "pct", 0, 1, BLS_H, "up"),
 # flows
 "f_ue": ("LNS17100000", "Unemployed to employed", "flows", "k", "pct", 0, 1, BLS_H, "down"),
 "f_un": ("LNS17900000", "Unemployed to out of labor force", "flows", "k", "pct", 0, 1, BLS_H, "up"),
 "f_eu": ("LNS17400000", "Employed to unemployed", "flows", "k", "pct", 0, 1, BLS_H, "up"),
 "f_en": ("LNS17800000", "Employed to out of labor force", "flows", "k", "pct", 0, 1, BLS_H, "up"),
 "f_ne": ("LNS17200000", "Out of labor force to employed", "flows", "k", "pct", 0, 1, BLS_H, "down"),
 "f_nu": ("LNS17600000", "Out of labor force to unemployed", "flows", "k", "pct", 0, 1, BLS_H, "none"),
 # demographics
 "u_black": ("LNS14000006", "Black or African American", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_white": ("LNS14000003", "White", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_hisp": ("LNS14000009", "Hispanic or Latino", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_asian": ("LNS14032183", "Asian", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_teen": ("LNS14000012", "Ages 16-19", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_young": ("LNS14024887", "Ages 16-24", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_lths": ("LNS14027659", "No high school diploma", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_hs": ("LNS14027660", "High school, no college", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_some": ("LNS14027689", "Some college or associate", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 "u_ba": ("LNS14027662", "Bachelor's degree or higher", "demo", "pct", "diff", 1, 1, BLS_H, "up"),
 # wages & hours
 "ahe": ("CES0500000003", "Average hourly earnings", "wages", "usd", "pct", 2, 1, BLS_E, "none"),
 "ahe_prod": ("AHETPI", "Hourly earnings, non-supervisory", "wages", "usd", "pct", 2, 1, BLS_E, "none"),
 "weekly_earn": ("CES0500000011", "Average weekly earnings", "wages", "usd", "pct", 0, 1, BLS_E, "none"),
 "hours": ("AWHAETP", "Average workweek, all private", "wages", "hrs", "diff", 1, 1, BLS_E, "down"),
 # industries
 "i_mining": ("USMINE", "Mining and logging", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_constr": ("USCONS", "Construction", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_mfg": ("MANEMP", "Manufacturing", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_wholesale": ("USWTRADE", "Wholesale trade", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_retail": ("USTRADE", "Retail trade", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_transport": ("CES4300000001", "Transportation and warehousing", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_info": ("USINFO", "Information", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_finance": ("USFIRE", "Financial activities", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_prof": ("USPBS", "Professional and business services", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_edhealth": ("USEHS", "Private education and health", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_leisure": ("USLAH", "Leisure and hospitality", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_other": ("USSERV", "Other services", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_govt": ("USGOVT", "Government", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "i_federal": ("CES9091000001", "Federal government", "industry", "k", "pct", 0, 1, BLS_E, "down"),
 "payrolls_nsa": ("PAYNSA", "Nonfarm payrolls, not seasonally adjusted", "meta", "k", "pct", 0, 1, BLS_E, "none"),
 # local
 "nc_ur": ("NCUR", "North Carolina unemployment rate", "local", "pct", "diff", 1, 1, BLS_L, "up"),
 "nc_jobs": ("NCNA", "North Carolina payroll jobs", "local", "k", "pct", 1, 1, BLS_E + ", state", "down"),
 "nc_lf": ("NCLF", "North Carolina labor force", "local", "k", "pct", 0, .001, BLS_L, "down"),
 "nc_claims": ("NCICLAIMS", "NC initial jobless claims (weekly)", "local", "units", "pct", 0, 1, DOL, "up"),
 "nc_cont": ("NCCCLAIMS", "NC continuing claims", "local", "units", "pct", 0, 1, DOL, "up"),
 "clt_ur": ("CHAR737UR", "Charlotte metro unemployment rate", "local", "pct", "diff", 1, 1, BLS_L, "up"),
 "clt_jobs": ("CHAR737NA", "Charlotte metro payroll jobs", "local", "k", "pct", 1, 1, BLS_E + ", metro", "down"),
 "meck_ur": ("NCMECK9URN", "Mecklenburg County unemployment (not seas. adj.)", "local", "pct", "diff", 1, 1, BLS_L, "up"),
}

STATES = {"AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California","CO":"Colorado","CT":"Connecticut","DE":"Delaware","DC":"District of Columbia","FL":"Florida","GA":"Georgia","HI":"Hawaii","ID":"Idaho","IL":"Illinois","IN":"Indiana","IA":"Iowa","KS":"Kansas","KY":"Kentucky","LA":"Louisiana","ME":"Maine","MD":"Maryland","MA":"Massachusetts","MI":"Michigan","MN":"Minnesota","MS":"Mississippi","MO":"Missouri","MT":"Montana","NE":"Nebraska","NV":"Nevada","NH":"New Hampshire","NJ":"New Jersey","NM":"New Mexico","NY":"New York","NC":"North Carolina","ND":"North Dakota","OH":"Ohio","OK":"Oklahoma","OR":"Oregon","PA":"Pennsylvania","RI":"Rhode Island","SC":"South Carolina","SD":"South Dakota","TN":"Tennessee","TX":"Texas","UT":"Utah","VT":"Vermont","VA":"Virginia","WA":"Washington","WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming"}
