# n2d - the 2D figure spec (`*.n2d.json`)

The 2D kit for new courses. A figure is written as **words and data only**: the things in it, how they connect, and
what happens at each step. It never has positions, sizes, rates, delays or state names. The figure lays itself out in
whatever box it gets (the projector, the tablet, full screen), with type sized for the back of the room, and the deck's
Next walks its steps. Open `demos.html` to see every form and scene step by step. `scripts/test_n2d.py` walks them all.

The old 2D kit is gone: a course that still names a `.kit2d.json` figure converts it once with
`scripts/kit2d_to_n2d.py` (the build refuses it and names the command), then finishes what the starter's `"_todo"` lists.
**Every new 2D drawing is n2d, ship's plant included.** A line of plant parts (tank, pump, cooler, valve, engine) is a
`path`; a loop that comes round again (a cooling circuit) is a `cycle` of its parts; the pump line and the fuel-gas
system are scenes; a curve measured over time is a `chart` (2-4 lines) or `amounts` (1-3). The older figure kit
(`../kit/`, `sNN.kit.json`) only renders courses built with it: the build refuses a new `.kit.json` figure unless its
build-sheet entry says why it is kept (`"legacy_kit": "<why>"`).

## Who decides what

1. **Code picks the figure** from the slide's own words (`scripts/figure_plan.py`, run by `--init-build`). The result
   is one of the fourteen forms below, a named scene, a real photo, the task screen, or no figure. The build sheet's `"_brief"`
   says which one and why. A starter `sNN.n2d.json` is written with one step a line and `"_todo"` naming what to fill in.
2. **The writer fills in** the starter: the things, their names, and what each step does. Delete `"_todo"` when done.
3. **The check refuses** what a form cannot hold (`scripts/n2d_check.py`, run by the compile). It gives the reason, for
   example "8 things; a path holds at most 7". Change the words: nothing is ever shrunk to fit.

A real photograph comes first wherever a camera can show the thing (L52). A figure is for what a camera cannot show:
what flows, what fails, what a wall stops, a change measured over time, a procedure's order.

## The rules every figure keeps

- `"say"`: the one point the figure makes, in one sentence. It is the screen reader's text and the walk review's
  purpose.
- **Things are pictures, never boxes.** `"is"` names a thing from the library (`things.json`, drawn by `n2d-things.js`):
  sensor, controller, screen, pc, laptop, server, switch, router, firewall, wifi, vsat, satellite, constellation, mast,
  office, globe, malware, engine, gnss, gyro, radar, ais, ecdis, conning, socket, person, manager, sponsor, attendant,
  permit, padlock, fan, detector, manhole, document, change, plan, calendar, check, tester, cable, pump, valve,
  three_way, cooler, tank, ship, barometer, battery (a bank of cells, + and - posts), dial_gauge, terminal_box,
  type_plate, stop_button (red mushroom head), start_button (green flat cap), wind. Everyday words work too ("gas detector", "project manager",
  "thermostatic valve", "HT cooler"). **A thing the library lacks is
  added to it**: draw it once in `n2d-things.js` and name it in `things.json`, and every course can then use it.
- **Short words.** A name is at most 3 words. A tag is at most 4. An action (`steps`) is at most 4. The picture
  carries the rest.
- **Steps:** 1 to 7. Step 1 is what the slide shows on arrival. Each step names the slide's `"line"` it goes with (a
  number, or a list), and the deck lights that line. `"tag": {thing: "words"}` puts an amber note on a thing for that
  step only. Tags place themselves clear of the things and their names.
- Colour: `"tone"` on a thing, zone or option (blue, teal, violet, orange, rose, slate, green, red, navy). Leave it
  out and the kit picks. Amber always means "now".
- **The steps walk the figure in its reading order** while the slide's lines are read: a path from its start to its
  end, zones left to right, layers from the bottom up, a timeline in time order, a cycle stage by stage (back to the
  first stage after the last is the loop), a tree the whole then each part left to right, a matrix row by row, a gantt
  task by task, a chart and amounts left to right along time, a screen callout by callout. A count a step sets
  (`"show"`, `"upto"`) never falls. A step that goes back to an earlier thing says why in `"back"` (up to 10 words,
  for example `"back": "The source fails"`), or the check refuses it - the narration never jumps firewall, PC, end.
- **The slide's lines are lit in their order**: the first step lights line 1, and no step lights a line before one an
  earlier step lit. Two steps on one line are fine. A step's `"line"` is the slide's own line number, counted from 1
  over all its lines in script order - it never starts again in a block, a table row group or a column.
- **A put-in-order slide** (its lines are shuffled on purpose and the trainees put them in order; the steps then reveal
  the right order) says so at the top of the figure: `"order": "shuffled"`. Neither the line order nor the figure's
  reading order is then checked; every other check still is. No other `"order"` value is taken.
- **A refused figure stops the build** with its reason, and its slot shows the refusal: a slide never loses its figure
  quietly.
- A count a step sets (`"show"`, `"upto"`): the steps before the first one that sets it show that same count.
- Steps in the forms below name things by their `"id"`.

## The forms

### path - real things in order, something travelling between them

```json
{"form": "path", "say": "An engine reading travels from the sensor to the office ashore.",
 "things": [{"id": "s", "is": "sensor", "name": "Oil temp sensor"}, {"id": "c", "is": "controller", "name": "Local controller"},
            {"id": "a", "is": "screen", "name": "Alarm system"}, {"id": "f", "is": "firewall", "name": "Firewall"},
            {"id": "o", "is": "office", "name": "Office ashore"}],
 "links": ["s>c>a>f>o"],
 "steps": [{"line": 1, "go": "s>c"}, {"line": 2, "go": "c>a", "tag": {"a": "Screens and alarms"}}, {"line": 4, "go": "a>f>o"}]}
```

- 2 to 7 things. `"links"`: chains `"a>b>c"`, with a word on a link as `"d>p:Yes"`. A thing `"is": "decision"` is a
  diamond, and `"hidden": true` keeps a thing out of sight until a step `"add"`s it.
- Per step: `"go"` sends something along a chain (or a list of chains) and the links light up. `"fail"`: a thing stops,
  and code marks everything it feeds. `"cut"`: a link breaks, and code marks every thing that can no longer reach the
  end. `"wrong"`: a link that should not exist, drawn red. `"bug"`: malware travels a chain and marks what it reaches.
  `"mark"` rings a thing. `"clear": true` starts a new story on the same drawing. The thing a `"go"` arrives at is
  ringed, so every step that sends something shows a new place.
- Without `"links"`, the links are the chains the steps `"go"` along; with them, a step's `"go"` must follow a link.
- Layout: things in columns by their order; a long chain folds into two rows; in a tall narrow box (or with no link at
  all) the things stand in one column, each name beside its picture, never under the next; a link that skips a column is routed
  clear of the thing between. Links that arrive at the same side of a thing join before it: one line on from the
  join and one arrowhead, its point on the thing's circle. A cut's ✖ sits on its own link, as near the middle as it
  can, clear of every thing, name and word.

### zones - places kept apart, the things in them, what a wall stops

```json
{"form": "zones", "hull": true, "wall": "Firewall", "say": "Walls between the networks keep malware out of the engine control.",
 "zones": [{"id": "ot", "name": "OT", "tone": "orange", "things": [{"is": "engine", "name": "Main engine"}]},
           {"id": "it", "name": "Office IT", "tone": "blue", "things": [{"is": "pc", "name": "Office PC"}]},
           {"id": "crew", "name": "Crew Wi-Fi", "tone": "violet", "things": [{"is": "laptop", "name": "Crew laptop"}]}],
 "steps": [{"line": 1}, {"line": 1, "bug": "crew"}, {"line": 2, "walls": true}, {"line": 3, "bug": "crew"}]}
```

- 2 to 4 zones, up to 3 things each. `"hull": true` draws them as a ship's compartments, and `"wall"` names the
  bulkheads.
- Per step: `"walls": true / false` raises or lowers them. `"bug": zone` starts malware there: with the walls down it
  spreads to every zone, with them up it stays and the wall says "Stopped". `"mark"` rings a zone. Without walls,
  zones are named groups with real examples in them, for example IT, OT and IoT.

### steps - a procedure, one action at a time

```json
{"form": "steps", "tone": "teal", "say": "Nobody enters before the permit, isolation, ventilation, an air test and an attendant.",
 "steps": [{"line": 1, "is": "permit", "do": "Permit signed"}, {"line": 2, "is": "padlock", "do": "Isolate the space"},
           {"line": 3, "is": "detector", "do": "Test the air", "read": "O₂ 21 %"}, {"line": 4, "is": "attendant", "do": "Attendant at the entrance"}]}
```

- 2 to 7 actions. Each step is one action: a large picture, the action in 4 words or less, and a reading when there
  is one (up to 14 characters). A rail shows every action, with the done ones ticked.

### options - two or three choices, rated and raced

```json
{"form": "options", "say": "Far from land only satellites reach; a low orbit answers faster.",
 "options": [{"is": "satellite", "name": "GEO satellite"}, {"is": "constellation", "name": "LEO satellites"}, {"is": "mast", "name": "Mobile mast"}],
 "qualities": [{"name": "Reach", "values": [3, 3, 1], "words": ["Wide", "Wide", "Near coast"]},
               {"name": "Delay", "values": [3, 1, 1], "low": true, "words": ["Longer", "Shorter", "Short"]}],
 "steps": [{"line": 1, "show": 1}, {"line": 2, "show": 2, "race": 1}, {"line": 3, "show": 2, "pick": 2, "tag": {"2": "Only near land"}}]}
```

- 2 or 3 options and 1 to 3 qualities. A value is 0 to 3, taken from the slide's own words. `"low": true` means less is
  better. The pips always show "better", with a note under the quality's name.
- Per step: `"show": k` shows the first k qualities. `"race": k` races the options on quality k. `"pick": i` rings
  option i, and `"tag"` uses option numbers from 0.

### amounts - measured numbers, the change measured by code

```json
{"form": "amounts", "say": "The faster the pressure falls in three hours, the stronger the wind to expect.",
 "x": {"name": "Time", "unit": "h"}, "y": {"name": "Pressure", "unit": "hPa"},
 "series": [{"name": "Pressure", "pts": [[0, 1013], [3, 1012], [6, 1009], [9, 1003], [12, 997]]}],
 "scale": {"name": "Fall in 3 hours", "bands": [{"to": 1.5, "name": "Slowly"}, {"to": 3.5, "name": "Falling"}, {"to": 6, "name": "Quickly"}, {"to": 99, "name": "Very rapidly"}]},
 "steps": [{"line": 1, "upto": 3}, {"line": 2, "upto": 9, "span": [6, 9]}, {"line": 3, "upto": 12, "span": [9, 12], "tag": "Expect strong wind"}]}
```

- 1 to 3 series of 2 to 24 measured points from the course's sources (never made up). `"limit": {"value", "name"}`
  draws a limit line.
- Per step: `"upto": x` draws the line on to x, with the value read out large. `"span": [x1, x2]` measures the change
  and writes it, for example "−6 hPa in 3 h", and the `"scale"` (up to 5 bands) points at where it falls.
  `"tag"` adds a few words.

### layers - things stacked, each resting on the one below

```json
{"form": "layers", "say": "Each layer works only while the one below it works.",
 "layers": [{"id": "hw", "is": "server", "name": "Hardware", "note": "Server, disks"}, {"id": "os", "is": "pc", "name": "Operating system"},
            {"id": "app", "is": "screen", "name": "Program"}, {"id": "rep", "is": "document", "name": "Report"}],
 "steps": [{"line": 1, "show": 1}, {"line": 1, "show": 4}, {"line": 2, "go": "down"}, {"line": 3, "fail": "os", "tag": {"os": "Update failed"}}]}
```

- 2 to 6 layers, written from the bottom up. Each has a name, a `"note"` of up to 4 words (a real example) and,
  where a picture helps, `"is"`. The note shares its band with the name: two short lines in under half the band's
  width, and at six layers a band is about a sixth of the figure's height, so 4 words is what holds. The rest goes in
  the slide's line or a step's `"tag"`.
- Per step: `"show": k` builds the first k layers. `"go": "up" / "down"` sends something through the stack, lighting
  each layer as it passes. `"fail"`: that layer stops, and code marks every layer above it as lost. `"mark"` rings a
  layer, `"clear": true` lifts the failures.

### timeline - events on a time axis, the time between them measured by code

```json
{"form": "timeline", "say": "The malware ran unseen for almost two hours.",
 "events": [{"id": "open", "at": "08:10", "is": "document", "name": "Attachment opened"}, {"id": "enc", "at": "09:30", "is": "malware", "name": "Files encrypted"},
            {"id": "alarm", "at": "10:05", "is": "screen", "name": "Alarm raised"}],
 "steps": [{"line": 1, "upto": 1}, {"line": 2, "upto": 2}, {"line": 3, "upto": 3, "gap": ["open", "alarm"]}]}
```

- 2 to 8 events in the order they happened. `"at"` is when, in 12 characters or less: `14:20`, `2026-03-02` (shown as
  "2 Mar"), `Day 3`, `Week 2`, or a number with the figure's `"unit"`. Times code can read are drawn to scale (events
  too close are spread apart so their words never meet); plain words are spaced evenly. `"is"` gives an event a
  picture.
- Per step: `"upto": k` shows the first k events and runs the line on to the last. `"gap": [a, b]` measures the time
  between two events and writes it, for example "1 h 55 min". `"mark"` rings an event.

### cycle - stages in a loop that repeats

```json
{"form": "cycle", "say": "Improvement is a loop: plan, do, check, act, and round again.", "centre": "Every month",
 "stages": [{"id": "plan", "is": "plan", "name": "Plan"}, {"id": "do", "is": "person", "name": "Do"},
            {"id": "check", "is": "check", "name": "Check"}, {"id": "act", "is": "change", "name": "Act"}],
 "steps": [{"line": 1, "at": "plan"}, {"line": 2, "at": "do"}, {"line": 3, "at": "check"}, {"line": 4, "at": "act"}, {"line": 4, "round": true}]}
```

- 3 to 6 stages clockwise from the top, each a picture and a name. `"centre"`: what repeats, in 3 words or less.
- Per step: `"at"` rings the stage reached, and the token travels there from the stage before. `"round": true` runs a
  whole lap. `"mark"` rings a stage.

### tree - a whole broken into its parts, and theirs

```json
{"form": "tree", "say": "A work breakdown splits the whole into packages that add up.", "unit": "days",
 "root": {"name": "Dry-dock refit", "is": "ship", "parts": [
   {"id": "hull", "name": "Hull", "is": "tank", "parts": [{"name": "Blast hull", "value": 3}, {"name": "Paint hull", "value": 4}]},
   {"id": "eng", "name": "Engine", "is": "engine", "parts": [{"name": "Overhaul", "value": 6}, {"name": "Test run", "value": 1}]}]},
 "steps": [{"line": 1, "show": 1}, {"line": 2, "show": 2}, {"line": 3, "show": 3}, {"line": 4, "sum": true}]}
```

- 3 levels at most: the whole, 2 to 5 parts under it, and up to 4 parts under each. Parts are named; `"is"` gives a
  part a picture, `"id"` names it for a step when two share a name. `"value"` (a number from the source) with the
  figure's `"unit"` goes on the lowest parts.
- Per step: `"show": 1 / 2 / 3` shows that many levels. `"sum": true`: code adds the values up and writes each
  part's total and the whole's. `"mark"` rings a part.

### matrix - a grid of two scales, cells marked or things placed in them

```json
{"form": "matrix", "say": "Likelihood times impact places each risk; a control moves it.", "x": "Impact", "y": "Likelihood", "heat": true,
 "cols": ["Minor", "Serious", "Severe"], "rows": ["Likely", "Possible", "Rare"],
 "items": [{"id": "ph", "name": "Phishing", "at": ["Severe", "Likely"]}],
 "steps": [{"line": 1}, {"line": 2, "show": "ph"}, {"line": 3, "move": {"ph": ["Severe", "Rare"]}, "tag": {"ph": "After training"}}]}
```

- 2 to 5 rows and 2 to 5 columns, with `"x"` and `"y"` naming the two scales. Either `"cells"` (a list for each row,
  each cell at most 2 short words: R, A, C, I; Read, Write) or up to 8 `"items"`, each placed `"at"` [column, row] by
  name or by number from 1, at most 2 in a cell. `"heat": true` colours the cells from green to red, the first row
  and the last column the highest (likelihood x impact).
- Per step: `"show"` brings items in (once any step shows, the rest wait). `"move"` slides an item to another cell.
  `"row"`, `"col"` (numbers from 1) and `"cell"` light a row, a column or a cell. `"mark"` rings an item.

### gantt - tasks on a calendar; code works out the dates, the float and the critical path

```json
{"form": "gantt", "say": "Code works out the dates, the float and the critical path.", "start": "2026-03-02",
 "tasks": [{"id": "dock", "name": "Dock the ship", "days": 1}, {"id": "paint", "name": "Paint hull", "days": 4, "after": "dock"},
           {"id": "valve", "name": "Overhaul valves", "days": 3, "after": "dock"}, {"id": "trial", "name": "Sea trials", "milestone": true, "after": ["paint", "valve"]}],
 "steps": [{"line": 1, "upto": 3}, {"line": 2, "upto": 4}, {"line": 3, "critical": true}, {"line": 4, "delay": {"valve": 5}, "tag": {"valve": "Parts late"}}]}
```

- 2 to 8 tasks, each with its `"days"` and what it comes `"after"` (one task or a list); `"milestone": true` is a
  point in time, `"from": n` a fixed earliest start. The writer never writes a date for a task: code works out each
  start and finish, each task's float and the critical path. `"start"` (2026-03-02) puts dates and weekdays on the
  calendar with the weekends shaded; `"unit": "week"` counts weeks. The whole plan fits in 42 days or weeks.
- Per step: `"upto": k` draws the first k bars. `"critical": true` turns the critical path red and shows each other
  task's float, dashed. `"delay": {task: days}` makes a task longer: code moves everything after it, and the end
  line says how far it moved ("Ends 10 Mar (+2 d)"). `"mark"` rings a bar.

### chart - 2 to 4 measured lines over time, a limit and a legend

```json
{"form": "chart", "say": "Spent above earned means over budget.", "x": {"name": "Week"}, "y": {"name": "Cost", "unit": "k€"},
 "limit": {"value": 100, "name": "Budget"},
 "series": [{"id": "pv", "name": "Planned value", "short": "PV", "pts": [[0, 0], [4, 48], [8, 100]]},
            {"id": "ev", "name": "Earned value", "short": "EV", "pts": [[0, 0], [5, 48]]}, {"id": "ac", "name": "Actual cost", "short": "AC", "pts": [[0, 0], [5, 58]]}],
 "steps": [{"line": 1, "show": 1}, {"line": 2, "show": 2}, {"line": 3, "show": 3, "gap": ["ev", "ac", 5]}]}
```

- 2 to 4 series of 2 to 24 measured points from the course's sources (one series is the amounts form). Each line
  has its own colour and dash, named in the legend; `"short"` is a one-word name for the measured gap.
  `"limit": {"value", "name"}` draws a limit line.
- Per step: `"show": k` shows the first k lines. `"upto": x` draws them on to x. `"gap": [a, b, x]` measures a minus
  b at x and writes it, for example "EV − AC = −10 k€". `"tag"` adds a few words. A line once drawn to a point stays
  drawn there, and a step that repeats the one before (same `"show"`, same `"upto"`, no `"gap"`, no `"tag"`) draws the line
  it is on to its end - so every stop changes the picture. The limit's name stands past the line's right end.
  A `"tag"` stands beside the last shown line's point at the step's `"upto"` (the line's end when the step has none), so
  give `"upto"` to tag an earlier point; every pill stays inside the plot, clear of the limit line, the lines and each other.

### screen - a real screenshot or screen photo, its parts numbered and lit one by one

```json
{"form": "screen", "say": "A bridge console: two radars and the ECDIS between them.",
 "img": "assets/img/m01_ecdis_bridge.jpg", "credit": "Michael Krahe, CC BY-SA 4.0, Wikimedia Commons",
 "callouts": [{"at": [0.3, 0.38], "name": "Radar", "note": "Ships and coast"}, {"at": [0.57, 0.3], "name": "ECDIS", "box": [0.47, 0.17, 0.68, 0.43]}],
 "steps": [{"line": 1, "show": 1}, {"line": 2, "show": 2}]}
```

- `"img"`: a real screenshot or photo of the screen (never a drawing of one), in the module's assets, with its
  `"credit"` when the licence asks for one. 1 to 6 callouts, each `"at"` [across, down] on the picture from 0 to 1, a
  name and an optional `"note"` of up to 4 words; two callouts closer than a tenth of the picture are refused.
  `"box"` [left, top, right, bottom] outlines the part when it is lit.
- The numbers sit on the picture and the names in a list beside it (under it in a tall box). Per step: `"show": k`
  shows the first k callouts and lights the k-th; `"mark": k` lights callout k. `"tag"` puts a note by the lit one.

### map - where each part sits on the ship, and its real photo beside it

```json
{"form": "map", "map": "lng_ferry", "say": "Where each part of the LNG fuel system sits, and what it looks like.",
 "spots": [{"at": "bunker", "name": "Bunkering station", "note": "Road tanker, quay side", "img": "assets/img/m01_bunkering.jpg",
            "credit": "Tholme, CC BY-SA 4.0, Wikimedia Commons", "box": [0.56, 0.53, 0.84, 0.82]},
           {"at": "gvu", "name": "Gas valve unit", "take": "The enclosure door and its signs, then the valves inside"}],
 "steps": [{"line": 1}, {"line": 2, "mark": 1}, {"line": 3, "mark": 2}]}
```

- The ship is drawn once in the kit as a side elevation, the map of where things are: `"map": "lng_ferry"` (parts
  `bunker`, `tank`, `tcs`, `prep`, `gvu`, `pipe`, `engine`, `vent`). A ship the kit lacks is drawn once in `n2d.js`
  (`MAPS`) and every course can then use it.
- `"map": "motor_ship"`: a generic motor ship, the engine room and aft spaces in side elevation (parts `bridge`,
  `emergency` generator room, `ecr` engine control room, `steering` gear room, `engine` the main engine, `purifier` room,
  `boiler` space, `gensets` the auxiliary generators).
- 2 to 8 `"spots"`, numbered in their order: `"at"` the part of the map, a `"name"`, an optional `"note"` of up to 4
  words, and **either** a real photo of that part (`"img"` in the module's assets with its record, `"credit"`, and `"box"`
  [left, top, right, bottom] round the part, 0 to 1) **or** `"take"`: what the photo still to take shows, up to 14 words.
  A spot shows a web photo, else a generated picture (the build notes it; a person checks it), else "Photo to take" in the
  photo's place; the build lists every `"take"` in `PHOTOS_TO_TAKE.md`.
- The map takes the room first, its numbers on lines to their parts; the panel beside it (under it in a tall box)
  lists the numbered names on a step that marks no spot, and shows the marked spot's photo, its number on the box.
  Per step: `"mark": k` lights spot k on the map and shows its photo; a step with no `"mark"` is the overview. A tap on
  a number or a name shows that spot until Next.
- The same spec is the trainee task "tap where it sits" (`where_it_sits`): the build sheet names the map as the
  question's `"figure"` and the task page draws it with `"tap": true` (added by `task_pages.py`, never written by hand) -
  no numbers, the map alone until the right part is tapped, then its photo or "Photo to take" beside it.

## The scenes - one real system with named slots

- **`pump_line`**: two tanks and the line between them, cut open. Set `"from"` and `"to"` to `{"name", "level"}`, and
  `"parts"` to a list from `filter`, `pump`, `gauge` and `valve`. `"names"` can rename parts, for example
  `{"valve": "Discharge valve"}`, and `"liquid": "water"` makes it water. Per step: `"pump": "on" / "off"` and
  `"valve": "open" / "shut"`. Code works out the flow, the pressure on the gauge and the tank levels. A `"tag"` keyed by
  part (pump, gauge, valve) hangs from the top.
- **`fuel_gas`**: the fuel's path on a gas-fuelled ship - the LNG tank cut open at its level, the tank connection
  space round its end (tank valve, vaporiser), the gas valve unit (two block valves, the bleed between them), the
  engine, and with `"parts"` the `vent` mast, the `bunker` station and the gas `detector`s. `"names"` renames any of
  bunker, tank, tcs, gvu, engine, vent; `"level"` is the tank's level. Per step: `"flow": "engine" / "bunker" / "none"`,
  `"valve": "open" / "shut"`, `"leak": "tcs" / "engine" / false`, `"esd": true` (the shutdown), `"vent": true` (the
  relief valve lifts). Code works out the rest: liquid then gas moving through the line, the block valves shut with a
  bar, the engine running or stopped, the gas between the blocks bleeding to the mast, the detector by the leak
  alarming. A `"tag"` keyed by part hangs from the top.
- **`crossing`**: two power-driven vessels crossing (COLREG). Set `"own"` and `"other"` to `{"name"}`. Per step,
  `"show"` is `"start"`, `"bearing"` (the steady bearing as parallel lines), `"lights"` (the sidelights, give way and
  stand on) or `"alter"` (own ship alters to starboard and passes astern).

A slide whose subject needs a scene the kit lacks gets a new scene, made once in `n2d.js` with a card in `demos.html`,
the same way a thing is added to the library.

## When no form fits - a custom figure

A slide that plans a drawing (a schematic, cutaway, technical drawing, chart, comparison, an animation or an
interactive diagram) that no form or scene fits is not left without one: code routes it to `custom` and the factory
draws a custom figure for it (`compile/GUIDE.md`, "Custom figures") - one offline file whose steps light the slide's
lines in their order and walk the drawing in its reading order, with `"why"` and `"why_text"`, real things as
pictures. The brief names the likely reason (a cutaway: mechanism; an animation: sequence; a chart: quantity-change).
When two slides need the same kind of custom figure, `figure_plan.py` says so ("NEW FORM?"): drawn twice, it is made
once as a new form here, and every course can then use it.

## A module's systems, drawn once

A module that shows the same system on several slides draws it once, in `working_claude\figures\MNN\worlds.n2d.json`:

```json
{"bridge": {"things": [{"id": "gnss", "is": "gnss", "name": "GNSS"}, {"id": "gy", "is": "gyro", "name": "Gyro compass"},
                       {"id": "rd", "is": "radar", "name": "Radar / ARPA"}, {"id": "ec", "is": "ecdis", "name": "ECDIS"}],
            "links": ["gnss>rd", "gnss>ec", "gy>rd", "gy>ec"]}}
```

A slide then names it and says only what happens: `{"form": "path", "world": "bridge", "say": "...",
"steps": [{"line": 2, "fail": "gy"}]}`. It may add its own `"things"` and `"links"`. The bridge looks the same on every
slide, so the trainee learns it once. Two slides drawing the same system is not a repeat: it is the point.

## Where it goes

The build sheet names the spec as the slide's figure, `"s14": {"figure": "s14.n2d.json"}`, with the file in
`working_claude\figures\MNN\`. The compile joins in the world, runs the check, and writes
`<div class="fill fig n2d-fig lt-light"><div class="n2d-stage" data-n2d="#n2-s14"></div><script type="application/json" id="n2-s14">...`,
then ships `n2d.css`, `n2d-things.js` and `n2d.js`. In the deck, Next and Back walk the steps. A true / false or
scenario slide walks the drawing before its answer. The fit gate runs `N2D.audit` at every step: no words over words,
none cut at the edge.

Alone: `N2D.mount(element, spec)` returns the figure, with `go(n)`, `next()`, `prev()` and `idle()`.
