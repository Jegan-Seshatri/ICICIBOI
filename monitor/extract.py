"""Rule-based extraction for news items: state, district, amount, stage, sector, banking levers.

Every field is a guess from the headline and summary, so each item is stored as
"unverified" with a confidence score. Unknown fields are left as None, never invented.
"""
import re

STATES = {
    "Andhra Pradesh": ["andhra pradesh", "andhra", "visakhapatnam", "vizag", "anakapalli", "vizianagaram", "srikakulam",
                       "kakinada", "rajahmundry", "eluru", "vijayawada", "amaravati", "guntur", "ongole", "prakasam", "nellore",
                       "tirupati", "sri city", "chittoor", "kurnool", "anantapur", "anantapuram", "kadapa", "ramayapatnam", "krishnapatnam"],
    "Telangana": ["telangana", "hyderabad", "secunderabad", "warangal", "karimnagar", "nizamabad", "khammam", "sangareddy",
                  "zaheerabad", "mahabubnagar", "medak", "nalgonda", "siddipet", "rangareddy", "genome valley"],
    "Tamil Nadu": ["tamil nadu", "chennai", "coimbatore", "hosur", "krishnagiri", "tiruppur", "tirupur", "madurai", "salem",
                   "tiruchirappalli", "trichy", "thoothukudi", "tuticorin", "tirunelveli", "kancheepuram", "kanchipuram",
                   "sriperumbudur", "ranipet", "vellore", "dharmapuri", "erode", "chengalpattu", "oragadam", "nanguneri"],
    "Karnataka": ["karnataka", "bengaluru", "bangalore", "mysuru", "mysore", "mangaluru", "mangalore", "hubballi", "hubli",
                  "dharwad", "belagavi", "belgaum", "tumakuru", "tumkur", "kolar", "chikkaballapura", "gowribidanur",
                  "ballari", "bellary", "kalaburagi", "vijayapura", "hassan", "shivamogga", "davanagere"],
    "Kerala": ["kerala", "kochi", "cochin", "thiruvananthapuram", "trivandrum", "vizhinjam", "kozhikode", "calicut",
               "thrissur", "kannur", "kollam", "palakkad", "alappuzha", "malappuram", "kasaragod"],
    "Puducherry": ["puducherry", "pondicherry", "karaikal", "yanam"],
}
# Places that name a district (used as the "district" field); others fall back to "Statewide".
DISTRICT_OF = {
    "visakhapatnam": "Visakhapatnam", "vizag": "Visakhapatnam", "anakapalli": "Anakapalli", "vizianagaram": "Vizianagaram",
    "srikakulam": "Srikakulam", "kakinada": "Kakinada", "vijayawada": "NTR (Vijayawada)", "guntur": "Guntur",
    "prakasam": "Prakasam", "ongole": "Prakasam", "nellore": "Nellore", "ramayapatnam": "Nellore", "krishnapatnam": "Nellore",
    "tirupati": "Tirupati", "sri city": "Tirupati", "chittoor": "Chittoor", "kurnool": "Kurnool", "anantapur": "Anantapur",
    "anantapuram": "Anantapur", "kadapa": "Kadapa",
    "hyderabad": "Hyderabad", "secunderabad": "Hyderabad", "warangal": "Warangal", "karimnagar": "Karimnagar",
    "nizamabad": "Nizamabad", "khammam": "Khammam", "sangareddy": "Sangareddy", "zaheerabad": "Sangareddy",
    "mahabubnagar": "Mahabubnagar", "medak": "Medak", "nalgonda": "Nalgonda", "siddipet": "Siddipet",
    "rangareddy": "Rangareddy", "genome valley": "Medchal-Malkajgiri",
    "chennai": "Chennai", "coimbatore": "Coimbatore", "hosur": "Krishnagiri", "krishnagiri": "Krishnagiri",
    "tiruppur": "Tiruppur", "tirupur": "Tiruppur", "madurai": "Madurai", "salem": "Salem", "trichy": "Tiruchirappalli",
    "tiruchirappalli": "Tiruchirappalli", "thoothukudi": "Thoothukudi", "tuticorin": "Thoothukudi",
    "tirunelveli": "Tirunelveli", "nanguneri": "Tirunelveli", "kancheepuram": "Kancheepuram", "kanchipuram": "Kancheepuram",
    "sriperumbudur": "Kancheepuram", "oragadam": "Kancheepuram", "ranipet": "Ranipet", "vellore": "Vellore",
    "dharmapuri": "Dharmapuri", "erode": "Erode", "chengalpattu": "Chengalpattu",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "mysuru": "Mysuru", "mysore": "Mysuru", "mangaluru": "Dakshina Kannada",
    "mangalore": "Dakshina Kannada", "hubballi": "Dharwad", "hubli": "Dharwad", "dharwad": "Dharwad",
    "belagavi": "Belagavi", "belgaum": "Belagavi", "tumakuru": "Tumakuru", "tumkur": "Tumakuru", "kolar": "Kolar",
    "chikkaballapura": "Chikkaballapura", "gowribidanur": "Chikkaballapura", "ballari": "Ballari", "bellary": "Ballari",
    "kalaburagi": "Kalaburagi", "vijayapura": "Vijayapura", "hassan": "Hassan", "shivamogga": "Shivamogga",
    "davanagere": "Davanagere",
    "kochi": "Ernakulam", "cochin": "Ernakulam", "thiruvananthapuram": "Thiruvananthapuram",
    "trivandrum": "Thiruvananthapuram", "vizhinjam": "Thiruvananthapuram", "kozhikode": "Kozhikode",
    "calicut": "Kozhikode", "thrissur": "Thrissur", "kannur": "Kannur", "kollam": "Kollam", "palakkad": "Palakkad",
    "alappuzha": "Alappuzha", "malappuram": "Malappuram", "kasaragod": "Kasaragod",
    "puducherry": "Puducherry", "pondicherry": "Puducherry", "karaikal": "Karaikal", "yanam": "Yanam",
}

# Order matters: later, more advanced stages win when several match.
STAGE_RULES = [
    ("announced", r"\b(mou|memorandum|signs|signed|announc|proposes|proposed|plans to|to invest|to set up|eyes)\w*"),
    ("approved", r"\b(approv|clears|cleared|nod|sanction|slbc|shlcc|slswcc|sipb|cabinet)\w*"),
    ("land", r"\b(land allot|allots land|allotted|acres allotted|land acquisition)\w*"),
    ("tendering", r"\b(tender|bids invited|invites bids|rfp|epc contract|awarded|bags order|wins order)\w*"),
    ("construction", r"\b(foundation stone|bhoomi puja|ground-?breaking|construction begins|work begins|under construction|lays foundation)\w*"),
    ("operational", r"\b(inaugurat|commences production|starts production|commissioned|begins operations|rolls out first|opens)\w*"),
]

SECTORS = [
    ("Automobiles and components", r"\b(auto|automobile|automotive|vehicle|ev |electric vehicle|two-wheeler|car plant|tyre)"),
    ("Electronics and semiconductors", r"\b(electronic|semiconductor|chip|display|smartphone|osat|pcb)"),
    ("Pharma and life sciences", r"\b(pharma|drug|api |vaccine|biotech|life science|medical device)"),
    ("Data centres and IT", r"\b(data cent|data center|gcc|global capability|it park|software|ai hub|cloud)"),
    ("Energy and green hydrogen", r"\b(solar|wind|renewable|green hydrogen|power plant|battery|energy|refiner|petrochem|gas)"),
    ("Steel and metals", r"\b(steel|alumin|metal|copper|zinc)"),
    ("Textiles and apparel", r"\b(textile|garment|apparel|yarn|spinning)"),
    ("Ports and logistics", r"\b(port|logistic|warehous|shipping|container|shipbuild)"),
    ("Food processing", r"\b(food|dairy|seafood|aqua|beverage)"),
    ("Aerospace and defence", r"\b(aerospace|aircraft|defence|defense|drone)"),
    ("Building materials", r"\b(glass|cement|tiles|paint|ceramic)"),
    ("Healthcare", r"\b(hospital|healthcare|medical college)"),
    ("Hospitality and tourism", r"\b(hotel|resort|tourism)"),
    ("Infrastructure", r"\b(highway|road|metro|airport|bridge|railway|smart city|industrial park|corridor)"),
]

# Sector -> likely banking levers (ids match the dashboard's LEVERS). These are hypotheses.
SECTOR_LEVERS = {
    "Automobiles and components": ["project", "vendors", "employees", "trade", "ancillary"],
    "Electronics and semiconductors": ["project", "trade", "employees", "vendors"],
    "Pharma and life sciences": ["trade", "employees", "vendors", "project"],
    "Data centres and IT": ["employees", "project", "contractors", "vendors"],
    "Energy and green hydrogen": ["project", "contractors", "vendors", "trade"],
    "Steel and metals": ["project", "contractors", "vendors", "trade", "employees"],
    "Textiles and apparel": ["msme", "trade", "employees"],
    "Ports and logistics": ["project", "trade", "vendors", "msme"],
    "Food processing": ["msme", "trade", "employees"],
    "Aerospace and defence": ["project", "trade", "employees", "vendors"],
    "Healthcare": ["employees", "vendors", "project"],
    "Building materials": ["project", "trade", "vendors", "employees"],
    "Hospitality and tourism": ["msme", "employees", "project"],
    "Infrastructure": ["contractors", "project", "vendors"],
}

NOISE = re.compile(r"\b(sensex|nifty|share price|shares (rise|fall|jump|surge)|stock|ipo|q[1-4] (results|profit)|quarterly results|dividend|mutual fund|gold price|petrol price|cricket|film|movie|election|poll)\b", re.I)
SIGNAL = re.compile(r"\b(invest|plant|factory|facility|unit|mou|expan|park|project|crore|capacity|hub|campus|manufactur|tender|order|jobs)\w*", re.I)

AMOUNT = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(lakh\s*crore|lakh-crore|crore|cr\b|bn|billion)?", re.I)
USD = re.compile(r"(?:\$|usd|us\$)\s*([\d,]+(?:\.\d+)?)\s*(billion|bn|million|mn)", re.I)


def norm_title(t):
    t = re.sub(r"\s+-\s+[^-]{2,60}$", "", t or "")  # drop " - Publisher"
    return re.sub(r"[^a-z0-9 ]", " ", t.lower())


def tokens(t):
    stop = {"the", "a", "an", "of", "in", "to", "for", "and", "on", "at", "with", "by", "rs", "crore", "cr", "its", "as", "from", "is", "be"}
    return {w for w in norm_title(t).split() if len(w) > 2 and w not in stop}


def similar(a, b):
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def amount_crore(text):
    """Largest rupee amount mentioned, in crore. USD amounts are not converted (returned separately)."""
    best = None
    for num, unit in AMOUNT.findall(text):
        try:
            v = float(num.replace(",", ""))
        except ValueError:
            continue
        u = (unit or "").lower().replace("-", " ")
        if "lakh" in u:
            v *= 100000
        elif u in ("bn", "billion"):
            v *= 100  # 1 billion rupees = 100 crore
        elif u in ("crore", "cr"):
            pass
        else:
            continue  # bare rupee amounts without a unit are usually small or ambiguous
        best = v if best is None else max(best, v)
    usd = None
    m = USD.search(text)
    if m:
        usd = f"${m.group(1)} {m.group(2)}"
    return (round(best) if best else None), usd


def extract(title, summary, query_state=None):
    text = f"{title}. {summary or ''}"
    low = text.lower()
    if NOISE.search(low) or not SIGNAL.search(low):
        return None
    state, district, hits = None, None, 0
    for st, words in STATES.items():
        for w in words:
            if re.search(r"\b" + re.escape(w) + r"\b", low):
                if state is None:
                    state = st
                hits += 1
                if district is None and w in DISTRICT_OF and st == state:
                    district = DISTRICT_OF[w]
    if state is None:
        state = query_state
    if state is None:
        return None
    stage = None
    for s, pat in STAGE_RULES:
        if re.search(pat, low):
            stage = s
    sector = next((name for name, pat in SECTORS if re.search(pat, low)), None)
    inv, usd = amount_crore(text)
    conf = 0.3 + (0.2 if hits else 0) + (0.2 if inv else 0) + (0.15 if stage else 0) + (0.15 if sector else 0)
    return {
        "state": state,
        "district": district or "Statewide",
        "stage": stage or "announced",
        "stage_guessed": stage is None,
        "inv": inv,
        "usd": usd,
        "sector": sector or "Other",
        "levers": SECTOR_LEVERS.get(sector, ["project", "employees"]),
        "confidence": round(min(conf, 1.0), 2),
    }
