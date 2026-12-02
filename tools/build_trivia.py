#!/usr/bin/env python3
"""Builds trivia.json: US geography questions for the bonus-spin quiz.

Every question has 4 options, the right one first (the app shuffles them).
Categories mix hand-written facts with questions generated from the place data
(capitals, which state a city is in, which county, borders, biggest city,
farthest north/south/east/west). Run from the repo root: python3 tools/build_trivia.py
"""
import json, glob, random, math, hashlib, re

rng = random.Random(1776)
rows = [r for f in sorted(glob.glob('places/*.json')) for r in json.load(open(f))]
NAMES = json.load(open('map.json'))['states']
STATES = [s for s in NAMES if s != 'DC']

def clean(r):
    n = r[0]
    if n.startswith('Urban '): n = n[6:]
    if '/' in n: n = n.split('/')[0]
    if '-' in n and r[9] == 'c':
        a, b = n.split('-', 1)
        cty = r[2].replace(' County', '')
        if 'County' in b or b.split()[0] in cty: n = a
    return n.strip()

# incorporated places with a population, one per (name, state)
cities = {}
for r in rows:
    if r[3] and (r[9] in 'ctvbm' or r[1] == 'HI') and r[1] in STATES:
        k = (clean(r), r[1])
        if k not in cities or cities[k][3] < r[3]:
            cities[k] = [k[0]] + r[1:]
cities = list(cities.values())
names_in = {}  # every place name (any kind) per state, to avoid ambiguous answers
for r in rows:
    names_in.setdefault(r[1], set()).add(clean(r).lower())

def km(a, b, c, d):
    p = math.pi / 180
    return 6371 * math.acos(min(1, math.sin(a*p)*math.sin(c*p) + math.cos(a*p)*math.cos(c*p)*math.cos((b-d)*p)))

cen = {}
for st in STATES:
    pts = [(r[4], r[5]) for r in rows if r[1] == st]
    cen[st] = (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
near = {s: sorted((t for t in STATES if t != s), key=lambda t: km(*cen[s], *cen[t])) for s in STATES}

ADJ = dict(l.split(':') for l in '''AL:FL GA MS TN|AK:|AZ:CA CO NM NV UT|AR:LA MO MS OK TN TX|CA:AZ NV OR|CO:AZ KS NE NM OK UT WY|CT:MA NY RI|DE:MD NJ PA|FL:AL GA|GA:AL FL NC SC TN|HI:|ID:MT NV OR UT WA WY|IL:IA IN KY MO WI|IN:IL KY MI OH|IA:IL MN MO NE SD WI|KS:CO MO NE OK|KY:IL IN MO OH TN VA WV|LA:AR MS TX|ME:NH|MD:DE PA VA WV|MA:CT NH NY RI VT|MI:IN OH WI|MN:IA ND SD WI|MS:AL AR LA TN|MO:AR IA IL KS KY NE OK TN|MT:ID ND SD WY|NE:CO IA KS MO SD WY|NV:AZ CA ID OR UT|NH:MA ME VT|NJ:DE NY PA|NM:AZ CO OK TX|NY:CT MA NJ PA VT|NC:GA SC TN VA|ND:MN MT SD|OH:IN KY MI PA WV|OK:AR CO KS MO NM TX|OR:CA ID NV WA|PA:DE MD NJ NY OH WV|RI:CT MA|SC:GA NC|SD:IA MN MT ND NE WY|TN:AL AR GA KY MO MS NC VA|TX:AR LA NM OK|UT:AZ CO ID NV WY|VT:MA NH NY|VA:KY MD NC TN WV|WA:ID OR|WV:KY MD OH PA VA|WI:IA IL MI MN|WY:CO ID MT NE SD UT'''.split('|'))
ADJ = {k: set(v.split()) for k, v in ADJ.items()}
for a in ADJ:
    for b in ADJ[a]: assert a in ADJ[b], (a, b)
# corner or water-only contacts: never used as a "doesn't border" answer
FUZZY = {frozenset(p) for p in [('AZ','CO'),('NM','UT'),('MN','MI'),('NY','RI'),('IL','MI')]}

CAP = dict(l.split(':') for l in 'AL:Montgomery|AK:Juneau|AZ:Phoenix|AR:Little Rock|CA:Sacramento|CO:Denver|CT:Hartford|DE:Dover|FL:Tallahassee|GA:Atlanta|HI:Honolulu|ID:Boise|IL:Springfield|IN:Indianapolis|IA:Des Moines|KS:Topeka|KY:Frankfort|LA:Baton Rouge|ME:Augusta|MD:Annapolis|MA:Boston|MI:Lansing|MN:St. Paul|MS:Jackson|MO:Jefferson City|MT:Helena|NE:Lincoln|NV:Carson City|NH:Concord|NJ:Trenton|NM:Santa Fe|NY:Albany|NC:Raleigh|ND:Bismarck|OH:Columbus|OK:Oklahoma City|OR:Salem|PA:Harrisburg|RI:Providence|SC:Columbia|SD:Pierre|TN:Nashville|TX:Austin|UT:Salt Lake City|VT:Montpelier|VA:Richmond|WA:Olympia|WV:Charleston|WI:Madison|WY:Cheyenne'.split('|'))

out = {}
def add(cat, q, opts, note=''):
    assert len(opts) == 4 and len(set(opts)) == 4, (q, opts)
    qid = hashlib.sha1((q + '|' + '|'.join(sorted(opts))).encode()).hexdigest()[:10]
    out.setdefault(cat, {})[qid] = [qid, q, opts, note]

by_state = {}
for c in cities: by_state.setdefault(c[1], []).append(c)
for st in by_state: by_state[st].sort(key=lambda c: -c[3])
SN = lambda s: NAMES[s]

# capitals: distractors are the state's biggest other cities
for st in STATES:
    cap = CAP[st]
    others = [c[0] for c in by_state[st] if c[0] != cap and cap not in c[0]][:3]
    if len(others) == 3:
        add('capital', 'What is the capital of ' + SN(st) + '?', [cap] + others, cap + ' is the capital of ' + SN(st) + '.')

# which state is this city in (name must not exist in the other three states)
for c in cities:
    if not 40000 <= c[3] <= 400000: continue
    n, st = c[0], c[1]
    pool = [s for s in near[st][:7] if n.lower() not in names_in.get(s, set())]
    if len(pool) < 3: continue
    d = rng.sample(pool, 3)
    add('state', 'Which state is ' + n + ' in?', [SN(st)] + [SN(s) for s in d], n + ' is in ' + c[2] + ', ' + SN(st) + '.')

# which county (distractor counties at least 60 km away, so a city that spills over a line can't be right twice)
cc = {}
for r in rows:
    if r[1] in STATES and r[2]:
        cc.setdefault((r[1], r[2]), []).append((r[4], r[5]))
cc = {k: (sum(p[0] for p in v)/len(v), sum(p[1] for p in v)/len(v)) for k, v in cc.items() if len(v) >= 3}
for c in cities:
    if not 50000 <= c[3] <= 300000: continue
    n, st, cty = c[0], c[1], c[2]
    if not re.search(r' (County|Parish|Borough)$', cty) or n.split()[0] in cty: continue
    cands = sorted([k[1] for k in cc if k[0] == st and k[1] != cty and re.search(r' (County|Parish|Borough)$', k[1])
                    and km(c[4], c[5], *cc[k]) >= 60], key=lambda k: km(c[4], c[5], *cc[(st, k)]))[:9]
    if len(cands) < 3: continue
    add('county', 'Which county is ' + n + ', ' + SN(st) + ' in?', [cty] + rng.sample(cands, 3), n + ' is in ' + cty + '.')

# borders
for st in STATES:
    if not ADJ[st]: continue
    non = [s for s in near[st][:10] if s not in ADJ[st] and frozenset((s, st)) not in FUZZY]
    for nb in sorted(ADJ[st]):
        if len(non) >= 3:
            add('border', 'Which of these states borders ' + SN(st) + '?', [SN(nb)] + [SN(s) for s in rng.sample(non[:6], 3)],
                SN(st) + ' borders ' + ', '.join(SN(s) for s in sorted(ADJ[st], key=SN)) + '.')
    if len(ADJ[st]) >= 3 and non:
        for x in non[:2]:
            add('border', 'Which of these states does NOT border ' + SN(st) + '?', [SN(x)] + [SN(s) for s in rng.sample(sorted(ADJ[st]), 3)],
                SN(st) + ' borders ' + ', '.join(SN(s) for s in sorted(ADJ[st], key=SN)) + '.')

# biggest city among four in the same state
fmt = lambda n: f'{n:,}'
for st in STATES:
    L = [c for c in by_state.get(st, []) if 25000 <= c[3] <= 1000000]
    for _ in range(12):
        if len(L) < 6: break
        four = sorted(rng.sample(L[:40], 4), key=lambda c: -c[3])
        if four[0][3] < four[1][3] * 1.3: continue
        add('biggest', 'Which of these ' + SN(st) + ' cities has the most people?', [c[0] for c in four],
            ', '.join(c[0] + ' ' + fmt(c[3]) for c in four) + ' (2020 Census).')

# farthest north / south / east / west among four big cities in different states
bigc = [c for c in cities if c[3] >= 150000]
DIRS = [('north', lambda c: c[4]), ('south', lambda c: -c[4]), ('east', lambda c: c[5]), ('west', lambda c: -c[5])]
for _ in range(1500):
    four = rng.sample(bigc, 4)
    if len({c[1] for c in four}) < 4: continue
    word, f = rng.choice(DIRS)
    four.sort(key=f, reverse=True)
    if f(four[0]) - f(four[1]) < 1.5: continue
    add('compass', 'Which of these cities is farthest ' + word + '?', [c[0] + ', ' + c[1] for c in four],
        four[0][0] + ', ' + SN(four[0][1]) + ' is the farthest ' + word + '.')

FACTS = '''Which river forms most of the border between Texas and Mexico?|Rio Grande|Colorado River|Pecos River|Red River
What is the highest peak in the contiguous United States?|Mount Whitney|Mount Elbert|Mount Rainier|Pikes Peak
North America's highest peak, Denali, is in which state?|Alaska|Washington|Colorado|Montana
The lowest point in North America is in which national park?|Death Valley|Joshua Tree|Grand Canyon|Great Basin
Which state has the longest coastline?|Alaska|Florida|California|Hawaii
Which is the only state that borders just one other state?|Maine|Florida|Rhode Island|Washington
Which of these states does NOT meet at the Four Corners?|Nevada|Utah|Colorado|New Mexico
Which Great Lake lies entirely within the United States?|Lake Michigan|Lake Superior|Lake Huron|Lake Erie
Which is the largest of the contiguous 48 states by area?|Texas|California|Montana|New Mexico
Which is the smallest state by area?|Rhode Island|Delaware|Connecticut|New Jersey
Tennessee and Missouri each border how many states?|8|6|7|9
The Mississippi River begins at which lake?|Lake Itasca|Leech Lake|Lake of the Woods|Red Lake
Which is the longest river in the United States?|Missouri River|Ohio River|Rio Grande|Columbia River
Mount Rushmore is in which state?|South Dakota|North Dakota|Wyoming|Montana
Most of Yellowstone National Park is in which state?|Wyoming|Montana|Idaho|Colorado
Chesapeake Bay is shared by which two states?|Maryland and Virginia|Delaware and New Jersey|Virginia and North Carolina|Maryland and Delaware
Lake Tahoe is shared by which two states?|California and Nevada|Nevada and Utah|Oregon and California|Idaho and Nevada
The Columbia River forms much of the border between which two states?|Washington and Oregon|Oregon and Idaho|Washington and Idaho|Idaho and Montana
The Ohio River flows into which river?|Mississippi River|Missouri River|Tennessee River|Arkansas River
Which of these state capitals is farthest north?|Juneau|Bismarck|Augusta|Olympia
Which of these state capitals is farthest east?|Augusta, Maine|Boston|Concord|Providence
The Okefenokee Swamp is mostly in which state?|Georgia|Florida|South Carolina|Alabama
Hoover Dam sits on the border of which two states?|Nevada and Arizona|Arizona and California|Nevada and Utah|Arizona and Utah
Crater Lake, the deepest lake in the US, is in which state?|Oregon|Washington|Idaho|California
Which state calls itself the "Land of 10,000 Lakes"?|Minnesota|Wisconsin|Michigan|Maine
The Mason-Dixon line mainly separates Pennsylvania from which state?|Maryland|Delaware|Virginia|West Virginia
Which of these states does NOT have a panhandle?|Kansas|Oklahoma|Idaho|Nebraska
The Appalachian Trail's southern end is in which state?|Georgia|North Carolina|Tennessee|Alabama
The Appalachian Trail's northern end is in which state?|Maine|New Hampshire|Vermont|New York
Which city sits where the Allegheny and Monongahela rivers meet?|Pittsburgh|Cincinnati|Wheeling|Erie
Glacier National Park is in which state?|Montana|Alaska|Wyoming|Washington
Pikes Peak is in which state?|Colorado|Wyoming|Utah|New Mexico
Which state had the fewest people in the 2020 Census?|Wyoming|Vermont|Alaska|North Dakota
After California and Texas, which state has the most people (2020 Census)?|Florida|New York|Pennsylvania|Illinois
Which of these state capitals is on the Missouri River?|Bismarck|Lincoln|Topeka|Des Moines
Cape Hatteras is in which state?|North Carolina|Virginia|South Carolina|Massachusetts
The Black Hills are mostly in which state?|South Dakota|Wyoming|Montana|North Dakota
The geographic center of the contiguous 48 states is in which state?|Kansas|Nebraska|Missouri|Oklahoma
The geographic center of all 50 states is in which state?|South Dakota|North Dakota|Kansas|Nebraska
The northernmost point of the contiguous 48 states is in which state?|Minnesota|Maine|Washington|North Dakota
The southernmost point of the 50 states is in which state?|Hawaii|Florida|Texas|Louisiana
Which river carved the Grand Canyon?|Colorado River|Green River|Snake River|Gila River
The Snake River flows into which river?|Columbia River|Missouri River|Colorado River|Yellowstone River
Lake Okeechobee is in which state?|Florida|Georgia|Louisiana|Alabama
The Mojave Desert is mostly in which state?|California|Nevada|Arizona|Utah
Puget Sound is in which state?|Washington|Oregon|Alaska|California
Which state has the most counties?|Texas|Georgia|Kentucky|Virginia
In Louisiana, counties are called what?|Parishes|Boroughs|Townships|Districts
In Alaska, the county-level divisions are called what?|Boroughs|Parishes|Districts|Townships
Which of these states has an Atlantic coastline?|Georgia|Alabama|Vermont|Pennsylvania
Acadia National Park is in which state?|Maine|Vermont|New Hampshire|Massachusetts
Great Smoky Mountains National Park straddles which two states?|Tennessee and North Carolina|Virginia and West Virginia|Kentucky and Tennessee|Georgia and North Carolina
Badlands National Park is in which state?|South Dakota|North Dakota|Montana|Nebraska
Zion National Park is in which state?|Utah|Arizona|Nevada|Colorado
Mount St. Helens is in which state?|Washington|Oregon|Idaho|California
Which is the deepest of the Great Lakes?|Lake Superior|Lake Michigan|Lake Ontario|Lake Huron
Which is the shallowest of the Great Lakes?|Lake Erie|Lake Ontario|Lake Huron|Lake Michigan
Which state is NOT part of the Delmarva Peninsula?|New Jersey|Delaware|Maryland|Virginia
Washington, D.C. sits on which river?|Potomac River|James River|Susquehanna River|Delaware River
Which state has the most Great Lakes shoreline?|Michigan|Wisconsin|New York|Ohio
Which of these states borders both Canada and the Pacific Ocean?|Washington|Oregon|Idaho|Montana
Which of these states touches Lake Erie?|Ohio|Indiana|Illinois|Wisconsin
The Mississippi River does NOT touch which of these states?|Indiana|Iowa|Tennessee|Arkansas
Which mountain range runs along the California-Nevada border?|Sierra Nevada|Cascade Range|Rocky Mountains|Coast Ranges
Lake Mead was formed by which dam?|Hoover Dam|Glen Canyon Dam|Grand Coulee Dam|Davis Dam
Lake Powell is mostly in which state?|Utah|Arizona|Nevada|Colorado
The Continental Divide does NOT cross which of these states?|Utah|Montana|Colorado|New Mexico
The Outer Banks are in which state?|North Carolina|South Carolina|Virginia|Maryland
What is the largest island in Hawaii?|Hawaii (the Big Island)|Maui|Oahu|Kauai
Honolulu is on which Hawaiian island?|Oahu|Maui|Kauai|Hawaii (the Big Island)
What is the largest city in Alaska?|Anchorage|Fairbanks|Juneau|Sitka
The Delaware River forms the western border of which state?|New Jersey|Connecticut|Maryland|Delaware
Which river forms the Indiana-Kentucky border?|Ohio River|Wabash River|Tennessee River|Cumberland River
Which river forms much of the Oklahoma-Texas border?|Red River|Canadian River|Arkansas River|Brazos River
Lake Champlain lies mostly between which two states?|Vermont and New York|New Hampshire and Vermont|New York and Pennsylvania|Maine and New Hampshire
Which state is the Great Salt Lake in?|Utah|Nevada|Idaho|Wyoming
The Everglades are in which state?|Florida|Louisiana|Georgia|Mississippi
Which state is shaped like a mitten?|Michigan|Wisconsin|Ohio|Indiana
Which of these states is entirely in the Mountain Time Zone?|Colorado|Idaho|Oregon|Nevada
The Rio Grande begins in which state?|Colorado|New Mexico|Texas|Wyoming
Which of these states does the Missouri River flow through?|Montana|Minnesota|Wisconsin|Colorado
Which is the most populous city in Texas?|Houston|San Antonio|Dallas|Austin
Which city is known as the "Gateway to the West" for its arch?|St. Louis|Kansas City|Omaha|Denver
Which state is home to the Sawtooth Mountains and the city of Boise?|Idaho|Montana|Oregon|Wyoming'''
for l in FACTS.split('\n'):
    p = l.split('|')
    add('fact', p[0], p[1:], '')

data = {k: list(v.values()) for k, v in out.items()}
json.dump(data, open('trivia.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print({k: len(v) for k, v in data.items()}, sum(len(v) for v in data.values()))
