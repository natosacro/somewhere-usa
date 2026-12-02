# Somewhere, USA

**▶ Play it: https://natosacro.github.io/somewhere-usa/**

On your phone, open that link, then add it to your home screen
(iPhone: Share > Add to Home Screen; Android: menu > Install app).

Discover America one spin at a time. Every 18 hours you can spin and land on a random
place in the 50 states + DC: a big city, a small town or an unincorporated crossroads.
Each spin shows the place's population, county and state, a pin on the map, and a
button to open it in Google Maps. Past spins go into a searchable travel log; click an
entry to see its details again. The log is saved in the browser.

Settings (gear, top-right corner): demo mode runs three spins in a row (a big city, a town, an
unincorporated community) without touching your log or spin timer; after the third spin the
shield turns into the exit button. The Notifications switch turns spin-ready notifications on or
off. The round red RESET button clears the log after a confirmation (notifications stay as set).
Trivia: while you wait for the next spin, answer a US geography question (4 choices) to win 2
extra spins. You get 2 questions a day (up to 4 extra spins); if you miss one, the second question
is still there for the next 2. Bonus spins don't reset the 18-hour timer. Questions never repeat:
`trivia.json` holds about 3,000 (capitals, which state or county a city is in, borders, biggest
city, farthest north/south/east/west, and hand-written facts), built by `tools/build_trivia.py`.
In the demo, one easy question after the 3 spins wins a bonus demo spin.

After a spin, the red map pin in the green sign opens the place in Google Maps.

Notifications: phones freeze web apps in the background, so the app books its reminder with
ntfy.sh. Turn on "Phone push" in Settings, install the free ntfy app, and subscribe to the private
code shown there. After each regular spin the app schedules a push for the moment the next spin is
ready, so it arrives even when the app is closed. "In-app alert" pops up only while the app is open.
As a backup, "Add alarm to calendar" downloads an event with an alarm (or use Google Calendar).

Backup: Settings > Backup shares or copies a link that holds your travel log, trivia history and
push code (packed into the part after `#`, which never leaves your phone). Keep it in Notes or email
it to yourself. On a new phone, open the link, or paste it under "Restore from a backup link" (on an
iPhone, use paste inside the installed app: links open in Safari, which has separate storage). A
red dot on the gear means 10+ new places since your last backup.

Holidays: the eagle wears a Santa hat and scarf from December 1 to 24; from 6 pm on Christmas Eve
through Christmas Day, Santa's sleigh flies instead (on Christmas morning, until noon, the Star of
Bethlehem from the opening screen shrinks into the eagle's spot instead), and on Thanksgiving a turkey does. December 1-25
also brings snow and a Santa hat on the shield. Opening the app on Christmas Day shows "Christ is
born!", on Easter Sunday "Christ is risen!" (the cross then shrinks into the eagle's spot for the day), and on the 4th of July fireworks. Preview with `?fx=xmas`,
`santa`, `turkey`, `christmas` (morning), `christmas-afternoon`, `easter` or `july4` at the end of the address.

## Run it on a computer (for developers)

It's a static site. Serve the folder with any web server (the page loads its data with
`fetch`, so opening the file directly won't work):

```bash
python3 -m http.server 8000
```

## Install it on your phone

The app is published with GitHub Pages (Settings > Pages > Branch `main`, folder `/ (root)`).
Open its address on your phone, then:

- iPhone (Safari): Share > Add to Home Screen.
- Android (Chrome): menu > Install app (or Add to Home screen).

It opens full screen with the flag-filled USA icon. Your travel log is stored on that phone.

## Data

- 183,791 places: every populated place in the USGS Geographic Names Information System
  (GNIS, `PopulatedPlaces_National.txt`) for the 50 states + DC, plus 1,609 Census places
  missing from it.
- 30,008 GNIS places were matched to a 2020 Census place (incorporated place or
  census-designated place) by state, name and distance, and carry its 2020 population
  (PL 94-171 redistricting data). The rest show "Population not counted": the Census
  doesn't publish a separate count for them.
- Counties come from GNIS, or for added Census places from Census county boundaries.
  Time zones come from the nearest GeoNames town.
- `places/NNN.json`: shuffled chunks of 2,000 rows
  `[name, state, county, population|null, lat, lon, mapX, mapY, tzIndex, type, rankInState]`.
  `demo.json` holds the demo candidates (cities of 300,000+, a sample of towns and of
  unincorporated communities). `meta.json` has totals; `map.json` has state outlines (Albers USA) and the time-zone list.

To rebuild: `tools/fetch_census_pop.sh <State_Folder> <st>` downloads one state's Census
population (run it for each state), then `tools/build_data.py <PopulatedPlaces_National.txt>`
(needs `shapely`) writes the files.
