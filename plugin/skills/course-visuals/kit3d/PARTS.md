# 3D kit - the parts, and how to add one

Every part takes `id`, `type`, `at` [x, y, z] (metres), `rot` (degrees round the vertical), `scale`, `flip` ("x" a
mirror image), `name`, `pick`, `mat` (a palette name) or `color`. The same `id` on several entries is ONE part built
of all of them (a space with its pipes and valves). Sub-parts get the id `<id>_<sub>` unless the spec names them:
`"subs": {"inner": "inner"}`. States are `<id>.<state>`, numbers 0..1.

**Palette** (`mat`): steel, steel_mid, steel_dark, steel_black, flange, pipe, hull, deck, side, floor, floor_dark,
wall, frame, trim, shell, tank, ring, saddle, insulation, barrier, membrane, stainless, gas (yellow natural gas),
cold (pale blue insulated LNG line), vapour, red, amber, yellow, green, rubber, engine, engine_dark, cover,
foundation, cabinet, panel, screen, accommodation, window, skin, overall, helmet, lng, glass.
Tints (hull spaces, panels): amber, green, blue, grey, red, violet - or any `#hex`.

## Primitives

| type | at | settings |
|---|---|---|
| `box` | centre | `size` [w, h, d], `opacity` |
| `cylinder` | centre | `r`, `len`, `axis` x / y / z, `open` |
| `sphere` | centre | `r` |

## Structures

| type | at | settings | made from |
|---|---|---|---|
| `hull` | its own origin: x as given, y = 0 bottom shell, z = 0 centre line | `x` [from, to], `half` (half breadth), `bottom`, `floor` (top of the double bottom), `top` (main deck); `spaces` [{`id`, `x` [a, b], `tint`, `floor`, `wall`}] - each a sub-part; `bulkheads` [{`x`, `hole` [y, r], `opacity`}] (default: one at every space boundary); `near` / `far` / `ends` wall opacities; `ribs` (spacing); `bottom_id`, `side_id` (the double bottom / the far side as sub-parts) | M01, M02 |
| `deck_plate` | deck top at the ship's side; z = 0 is the side, inboard -z | `size` [along, inboard], `thick`, `side` (depth of side plating, 3.2), `seams`, `rail` | M03, M07 |
| `room` | floor centre | `size` [w, h, d], `open` "front" / "front+right" ..., `roof`, `glass` ["right", "roof" ...], `frames` (spacing 0.6), `hole` [x0, z0, x1, z1] (a bilge well's opening) | M04, M05, M09 |
| `enclosure` | floor centre | `size`, `wall` (0.25), `floor`, `keep_frame` (its light outline stays when open), `open_opacity` (open, the walls stay as glass, 0.15 - still a space); state **open** fades the walls | M02 TCS |
| `panel` | centre | `size` [w, h] in the x-y plane, `tint`, `opacity` | |
| `accommodation` | base centre | `size` [w, h, d], `decks` (window rows) | M15 |
| `ship_hull` | the keel at the hull's middle: x along the ship (bow +x), y 0 = keel, z 0 = centre line | `len`, `beam` (len / 6.5), `depth` (beam * 0.6: the deck at the side - `"on": "H.deck"` stands a part there), `draft` (depth * 0.46), `rake`, `sheer`, `bulb`, `bilge`; colours `hull` / `boot` / `bottom` / `deck` (palette name or #hex); `acc` (false: none), `acc_x`, `acc_len`, `acc_beam`, `acc_h`, `acc_decks`, `funnel` | M01 ship slides |

## Tanks

| type | at | settings | made from |
|---|---|---|---|
| `tank_c` | axis centre, axis along x | `r`, `len` (cylindrical part), `head` (end depth, r/2), `rings` [x] or a count, `ring_t` (band thickness), `saddles` [x], `saddle_w`, `base` (floor y, local), `cut` (front half away), `fill` (0..1 of the diameter; sub-part **liquid**), `insulation` (thickness, seen at the cut), `dome`, `liquid_color` | M01, M02, M07 |
| `tank_sphere` | centre | `r`, `base`, `cut`, `fill` (sub-part **liquid**), `insulation`, `dome` | Moss |
| `moss_tank` | the tank's axis on the deck line | `r` (17.5), `sink` (0: equator at the deck), `seg` (48), `full`, `cover` colour via `mat` / `color`, `ring` | M01 s05 |
| `tank_prism` | centre, length along x | `size` [L, H, B], `chamfer`, `kind` "membrane" / "type_b" / "type_a" or `layers` [{`id`, `name`, `t`, `mat`}] from the inner hull inwards (each with an id is a sub-part), `hull` (inner hull plate 0.2), `cut` "end" (default: the section shows every layer) / "front" / false, `fill` (sub-part **liquid**) | containment |

## Piping

| type | at | settings | made from |
|---|---|---|---|
| `pipe` | the path's origin | `path` [[x, y, z] ...], `r` (0.15), `mat` pipe / gas / cold / steel, `flanges` "ends" or [point index], `bands` (ID band spacing), `end_cone` (a cone at the last point: it goes on), `supports` (the deck's height in the part's coordinates: a post and shoe under each level leg about every 3 m) | all |
| `pipe_dw` | the pipe's middle, along x | `len`, `r_in`, `r_out`, `collars` [x], `spacers` [x], `supports` [x] with `base` (y), `glands` [x]; sub-parts **inner**, **annulus**, **outer**; state **cut** slices the outer pipe open (closed, a tap on a sub-part is the whole pipe) | M01, M05, M09 |
| `valve` | on the pipe axis | `axis` x / z, `wheel` red / grey, `actuator` (a remote-operated valve), `scale`; state **shut** turns a grey wheel (or the actuator) red; `kind` "relief" - inlet below, outlet to the side, its bonnet lifts by `lift` (0.16) with state **open** | M01-M03, M06, M15 |
| `flange` | on the pipe axis | `r` (the pipe's), `axis`, `bolts` (8) | M03, M04 |
| `coupling` | on the pipe axis | `kind` "dry" / "breakaway", `r` (0.11), `axis` z / x | M03 |
| `hose` | the path's origin | `path`, `r` (0.13) | M03 |
| `vent_mast` | its foot | `h`, `r`, `stays` | M07, M15 |

## Equipment

| type | at | settings | made from |
|---|---|---|---|
| `vessel` | axis centre, along x | `r`, `len`, `base` (floor y) | M01 vaporiser |
| `cabinet` | base centre, door to +z | `size` [w, h, d], `band`, `screen` | M01 GVU |
| `engine` | foundation underside, centre | `n` cylinders, `exhaust` (height), `gas_rail`; turbocharger at +x (`flip` "x" for the other end) | M01, M05, M09 |
| `pump` | base centre | `r` | |
| `drip_tray` | base centre | `size` [w, d], `wall` | M03 |
| `esd_button` | its foot, facing +z | `h` | M03 |
| `detector` | where it is fixed | `face` down / up; state **alarm** (0.5 amber, 1 red) | M09 |
| `person` | between the feet, facing +z | `h`, `wear` | scale |
| `compressor_house` | base centre | `size` [w, h, d] (12, 5, 8): door and louvres face +z | M01 s09 |
| `air_intake` | centre, louvres to +z | `size` | M15 |

## Measures and effects

| type | at | settings | made from |
|---|---|---|---|
| `dimension` | origin of `a` and `b` | `a`, `b`, `tick` [half a tick], `text` (its value, a tag by itself), `ox`, `oy`, `color`, `white`, `r` | M02, M15 |
| `limit_box` | origin of `min` / `max` | `min`, `max`, `planes` {"z-": 0.07, "y-": 0.16}, `color`, `dash` | M02 |
| `zone` | centre | `level` 0 / 1 / 2, `shape` sphere / capsule / box, `r`, `half`, `axis`, `size`, `floor` (world y it stops at); state **on** (1) | M07, M15 |
| `gas` | the leak (or outlet) | `kind` rise / sink / spread / plume, `to` (height it rises to / falls to), `area` [x0, z0, x1, z1], `fuel` natural_gas (yellow, default) / cold_methane / propane / methanol / ammonia / hydrogen / vented (the hand-made M04 colours) or `color`, `n`, `dur`, `opacity`, `size` (a plume's: times larger), `wind` (plume), `delay` (seconds after on), `until` (fades away then) - two clouds in turn tell a fuel's story (cold methane sinks, then rises); state **on** plays it | M04, M05, M09, M15 |
| `arrow` | origin of `a` / `b` | `a`, `b`, `r`, `color`; state **on** | M15 wind |
| `flow` | the path's origin | `path`, `what` "liquid" (LNG, blue) / "gas" (the gas colour n2d uses) - else Amber, `spacing`, `speed`, `r`; state **on** - cones moving along the line | M01, M06 |

## Adding a part (L55, as the 2D kit)

The kit has no part for what the module needs? Make it a kit part from the first line - never a hand-written scene.

1. In the module's `assets/kit3d_parts.js` (loaded after kit3d.js):
   ```js
   KIT3D.define('reliquefaction_skid', function (k, p) {
     var m = k.mat(p.mat || 'steel');                 // the palette, a part's own copy (it can glow alone)
     k.box(2, 1.2, 1, m, 0, 0.6, 0);                  // box / cyl / ball / ring / seg / cone / run / tube / many / lines
     k.anchor('label', [0, 1.2, 0]);                  // where its label's dot goes
   }, {"family": "equipment", "at": "base centre", "about": "a reliquefaction skid"});
   ```
   The builder `k`: `mat(name | {color, rough, metal}, {opacity, double, clip, emissive})`, `basic(hex, opacity)`,
   `box`, `cyl(axis, r, len, mat, x, y, z, {open, seg, r2})`, `ball`, `ring(axis, R, r ...)`, `seg(a, b, r, mat)`,
   `cone(tip, dir, r, h, mat)`, `run(points, r, mat)`, `tube(points, r, mat)`, `many(geometry, mat, [positions])`,
   `lines(points, hex, {dash})`, `push(at, rot)` / `pop()`, `clip(normal, constant)` (a cut, `.set(c)` moves it),
   `state(name, v0, fn)`, `sub(id)` (a sub-part), `anchor(name, at)`, `label({text, at, tag})`, `anim(name, fn(t, on))`.
   Only the palette's colours; true sizes in metres; static pieces are merged by the kit, so a piece that moves or
   fades gets `{keep: true}`.
2. `python -I course-visuals/kit3d/scripts/check_kit3d.py spec <file> --parts <module>/assets/kit3d_parts.js`.
3. Once the module is complete, the part moves into `kit3d.js` (add it to the catalogue block too) and the operator
   is asked for the merge.

## Ships: `ship_hull`, `moss_tank`, `compressor_house`

`tank_c` also takes `seg` (72): fewer segments for a scene with many tanks (a Type C tank is about 8 000 triangles at 72, 2 500 at 32).

**The ship's proportions** come from the spherical-tank (Moss) LNG carrier of 125 000 m3 in the course's sources ("Understand LNG
Fire Hazards", p. 15, in the knowledge base): length 282.0 m, breadth 41.6 m (L/B 6.8), moulded depth 25.0 m (D/B 0.60), draught 11.5 m
(T/D 0.46), tank diameter 35 m (0.84 B), top of tank 37.7 m above the baseline. The hull's defaults are those ratios (beam = len / 6.5,
depth = 0.6 beam, draft = 0.46 depth). A smaller LPG / chemical ship in the same sources: 161.1 x 23.0 x 13.4 m (L/B 7, D/B 0.58); a
VLGC-sized one 248.9 x 43.8 m (the LCHS simulator ship). The bow, bulb, sheer and the accommodation block aft (about 8 % of the length, 0.7 B
wide, as tall as the hull is deep, funnel aft) were set against real photographs: Wikimedia Commons, EPS Gas Carrier vessel at Bullwell Bay
jetty (https://commons.wikimedia.org/wiki/File:EPS_Gas_Carrier_vessel_at_Bullwell_Bay_jetty_-_geograph.org.uk_-_7625729.jpg) and the
Category pages https://commons.wikimedia.org/wiki/Category:LNG_carriers and https://commons.wikimedia.org/wiki/Category:Gas_carriers.

The deck is flat at `depth` along the cargo area and rises only forward of 58 % of the length (the sheer, len * 0.012 at the stem).
The block's height is `acc_h` (the hull's depth) above the deck, plus the wheelhouse. A tank that stands on the deck: `at.y` = deck
height (`"on": "H.deck"` does it) and the part's own base.
## Gas-safe spaces, tank systems, safety and fire parts (batch 1)

Each has an example scene `examples/kit_<part>.kit3d.json`. Sub-parts are tapped and labelled alone (`<id>_<sub>`); states are 0..1.
Cutaways take `cut` (the front half away; `false` leaves them whole). Reference = the real picture the part was built from.

| type | at | settings | sub-parts / states | reference |
|---|---|---|---|---|
| `airlock` | floor centre | `size` [3.6, 2.7, 2.4]: two self-closing steel doors, closers, ports, sills, a pressure gauge and alarm panel outside each | `outer_door`, `inner_door`, `panel_out`, `panel_in`; `outer`, `inner` (door open), `alarm` | Gas Library kbga_0064 (airlock between the weather deck and a gas-safe space); IGC Code ch. 3 |
| `deckhouse_front` | base centre | `size` [14, 12.6, 22], `decks` 4, `setback` 5: cargo area at +x; no door or inlet on the forward bulkhead, side doors set back from it, intake with louvres, vent outlet | `front`, `doors`, `intake`, `vent`; `closed` (the intake's flap) | Wikimedia Commons, EPS Gas Carrier vessel at Bullwell Bay jetty (https://commons.wikimedia.org/wiki/File:EPS_Gas_Carrier_vessel_at_Bullwell_Bay_jetty_-_geograph.org.uk_-_7625729.jpg); IGC Code 3.2.4 |
| `tank_system` | keel on the centre line; look from +x (az 90) | `kind` membrane / semi_membrane / independent / integral, `size` [24, 16, 2.4], `fill`: a hold's section cut through hull, insulation, barrier and membrane; layers drawn several times thicker than true | `hull`, `insulation`, `barrier`, `membrane`, `tank`, `supports`, `liquid` | Gas Library tank_type_a_prismatic, tank_type_b_prismatic_spb, membrane_tank_mark3 (ICS Tanker Safety Guide, IMO Model Course 1.04) |
| `pilot_relief_valve` | inlet flange underside | `cut`, `lift`: main valve, seat, piston under the dome, pilot with spring and setter cap, sensing and dome lines | `open` | Gas Library kbga_0068, kbga_0369-0372 (IMO Model Course 1.04 p. 133; maker's pilot valve sections) |
| `fusible_plug` | the plug's seat | true size (6 cm: draw with `scale` 6), `wall`: hex head, taper thread, tapered fusible core, loop air line | `melt` | Wikimedia Commons Fusible plug, view 3.jpg (https://commons.wikimedia.org/wiki/File:Fusible_plug,_view_3.jpg), Fusible plug drawing.jpg |
| `extinguisher` | foot | `kind` powder / co2 / foam, `cut`: shell, fill, dip tube, valve head, lever, pin, hose, horn or nozzle, gauge | `use` | Wikimedia Commons Blythe House, Science Museum 14 - cut fire extinguishers (https://commons.wikimedia.org/wiki/File:Blythe_House,_Science_Museum_14_-_cut_fire_extinguishers.JPG) |
| `scupper_plug` | the opening in the deck's top | `w`, `d`, `r`, `cut`, `plugged`: deck, pipe overboard, spill coaming, rubber plug on its chain | `shut` (1 = plug in) | Wikimedia Commons Scuppers.jpg (https://commons.wikimedia.org/wiki/File:Scuppers.jpg) |
| `tank_internals` | the dome's centre line on the tank's crown | `r` 3.2, `len` 3.6: dome, pump column, sample tube, temperature tubes, spray line and header, stripping line, puddle-heat coil, sump | `dome`, `column`, `sample`, `temp`, `spray`, `stripping`, `puddle`, `sump` | Gas Library kbga_0066 (vapour header, stripping line, sump), kbga_0776 / kbga_0769 (LCHS LPG tanker dome), kbga_0077 |
| `water_spray_system` | header centre on the deck | `kind` line / ring, `len`, `r`, `h`, `n`: header, deluge valve, nozzles, posts, the spray | `on` | Gas Library kbga_0627, kbga_0542 (LCHS manifold with water spray), kbga_0308, kbga_0539 |
| `cargo_control_room` | floor centre | `size` [9, 3, 6]: mimic panel, cargo and valve consoles with screens and chairs, ESD panel, fire and gas cabinet, door | `mimic`, `console`, `esd`; `alarm` | Wikimedia Commons Managing cargo systems on an oil-chemical tanker.jpg (https://commons.wikimedia.org/wiki/File:Managing_cargo_systems_on_an_oil-chemical_tanker.jpg); Gas Library kbga_0525 |
| `inert_gas_generator` | the unit's base centre | `kind` flue (default) / dry_air: burner, combustion chamber, sprayers, demister, water seal, blower, cooler and dryer, check valves, oxygen analyser | `scrubber`, `burner`, `seal`, `blower`, `cooler`, `analyser` (dry_air: `compressor`, `towers`, `receiver`, `dewpoint`); `on` | Gas Library kbga_0081 (IMO Model Course 1.04 p. 149); Wikimedia Commons inert gas pipe on the tanker Algarve |
| `esd_shore_link` | the ship box's foot | `span` 6, `drop`: ship and shore boxes, electric umbilical, pneumatic hose, pendant | `ship_box`, `shore_box`, `cable`, `hose`, `pendant`; `trip` | Trelleborg ship-shore link, maker's page (https://www.trelleborg.com/marine-and-infrastructure/products-solutions-and-services/marine/ship-shore-links/ship-shore-link); SIGTTO ESD link |
| `foam_system` | the tank's base centre | `reach`, `rise`: concentrate tank (cut), pump, proportioner (venturi cut), foam monitor on a tower, applicator | `tank`, `pump`, `proportioner`, `monitor`, `applicator`; `on` | Gas Library kbga_0218 (foam system diagram), foam_system_discharge_test (Wikimedia Commons, US Navy 040310-N-3241H-065) |

## Cargo machinery, safety and fire parts (batch 2)

Same rules as batch 1. Cutaways take `cut` (false leaves them whole); `<id>.on` runs the moving ones. Each has `examples/kit_<part>.kit3d.json`; the part's still and reference are in the Gas Basic `kit_refs` folder.

| type | at | settings | sub-parts / states | reference |
|---|---|---|---|---|
| `deepwell_pump` | tank top's centre, y 0 | `depth` 5 (drawn short): motor, gland head, discharge column, line shaft with bearing spiders, three-stage pump, suction bell, sump, tank walls and the cargo | `motor`, `head`, `column`, `shaft`, `pump`; `on` | Gas Library kbga_0077 (deepwell pump drawing), kbga_0778 (render of a deepwell head) |
| `eductor` | driving axis, flow along +x | driving nozzle, suction chamber and branch, mixing throat, diffuser, with flow arrows | `nozzle`, `suction`, `throat`, `diffuser` | Gas Library kbga_0389 (H-type and Y-type eductor drawings) |
| `shell_tube_heater` | axis centre along x | tube bundle between tube sheets, baffles, lagged shell with steam inlet and condensate outlet, channel head with cargo nozzles and pass partition, return head | `shell`, `channel`, `return`, `tubes`, `baffles` | Gas Library kbga_0527 (cutaway of an LNG heater coil), kbga_0072 (cargo heater schematic); TEMA shell-and-tube layout |
| `reliquefaction_plant` | skid's centre, floor | 6.4 x 3.2 m skid: two-stage compressor and motor, intercooler, lagged condenser, receiver, expansion valve, lines, platform, handrails | `compressor`, `cooler`, `condenser`, `receiver` | Gas Library kbga_0860 (BOG compressor skid photo), kbga_0075 and kbga_0398 (reliquefaction cycle) |
| `recip_compressor` | crankcase floor centre, shaft along x | crankcase, shaft, flywheel, crossheads, two stages with pistons, rings, rods, head valves; the crank turns and the pistons move when on | `crankcase`, `pistons`; `on` | Gas Library kbga_0861 and kbga_0868 (cutaways of a reciprocating BOG compressor), kbga_0867 |
| `screw_compressor` | casing floor centre, rotors along x | male (4 lobes) and female (6 lobes) rotors on a helix, casing, suction and discharge ports, slide valve, motor, oil sump; the rotors turn when on | `casing`, `male`, `female`, `drive`, `oil`; `on` | Wikimedia Commons Screw compressor.jpg (https://commons.wikimedia.org/wiki/File:Screw_compressor.jpg, GEA unit), RotaryScrewCompressor.gif |
| `vacuum_relief_valve` | flange underside | flange, body, seat, spring-loaded disc opening inward, stem, flame screen, weather hood | `open` (disc in, air arrows) | Gas Library kbga_0373 and kbga_0070 (spring relief valve sections) arranged as a vacuum valve; no maker section of a vacuum valve in the library |
| `level_switch_set` | tank top's centre | `h` 3.4: float gauge, high-level alarm switch, independent overfill sensor in a cut-away tank | `gauge`, `high`, `overfill`; `level` (liquid and floats rise, lamps light) | Gas Library kbga_0292, kbga_0522, kbga_0524 |
| `boiler_gcu` | base centre | `kind` gcu (default): fan, burner, lined chamber with flame, dilution air, stack; `boiler`: firing front, furnace, steam over water drum, tube bank | `chamber`, `burner`, `air`; boiler: `drums`, `tubes`, `firing`; `on` | Gas Library kbga_0079; Wikimedia Commons Reed water tube boiler.jpg (https://commons.wikimedia.org/wiki/File:Reed_water_tube_boiler.jpg). Weak: no maker photo of a marine GCU found |
| `spectacle_blind` | pipe axis at the plate | `r` 0.3: figure-eight plate with ring end and disc end between two bolted flanges, handle | `shut` (0 ring in line, 1 disc in line) | Gas Library spectacle_blind_flange (photo, Wikimedia Commons), kbga_0357 |
| `vent_snuffer` | riser's foot | `h` 5: riser with outlet hood and flame, nozzle ring, supply line, quick-opening valve, nitrogen bottle bank | `riser`, `ring`, `valve`, `bank`; `snuff` | Built from the IGC Code 8.2 description of the nitrogen snuffing connection; Gas Library iacs_vent_mast_zones for the mast. Weak: no photo of a snuffer found |
| `dcp_installation` | vessel base centre | powder vessel cut open (powder, dip tube), nitrogen bottles, release valve, discharge line, deck monitor on a post, hose station | `vessel`, `bottles`, `monitor`, `hose`; `on` (powder level falls, monitor sprays) | Gas Library kbga_0220 and kbga_0219 (dry powder system illustration and P&ID) |

`moss_tank` stands as in the photographs: the dome as wide as 0.84 of the beam, the equator at the deck, a skirt ring where it meets the
deck, a band and the dome housing on top. `compressor_house` is the deck compressor room; it is a room, not a labelled box.

## Gas measuring instruments (batch 3)

The hand instruments are drawn ten times real size (`scale` 0.1 is true size) so the display reads; the cabinet is true size. Readings are
seven-segment digits and letters are strokes, so no texture is needed; states set the reading and the lamps. Each has
`examples/kit_<part>.kit3d.json`; the still and the reference are in the Gas Basic `kit_refs` folder.

| type | at | settings | sub-parts / states | reference |
|---|---|---|---|---|
| `oxygen_meter` | floor under the body | rubber-booted body, sensor head, display with % O2, low-oxygen lamps, sample hose and probe | `body`, `display`, `sensor`, `hose`; `reading` (20.9 to 5.0 %), `alarm` | Gas Library kbga_0431 (MSA Altair O2: body, sensor, display); hose and probe after Analytical Industries GPR-3500 / Servomex portable analysers (maker's pages) |
| `explosimeter` | floor under the body | yellow face plate with % LEL, sensor head with flame-arrester cap, aspirator bulb in the sample line, probe | `body`, `head`, `display`, `bulb`, `line`; `reading` (0 to 100 % LEL), `alarm`, `squeeze` | Gas Library combustible_gas_indicator_portable (Oldham EX2000 Explosimeter) |
| `multigas_detector` | floor under the body | personal four-gas detector: O2, LEL, H2S, CO fields, red lamps, slotted top, buttons, clip | `body`, `display`, `leds`, `inlet`, `clip`; `reading` (clean air to hazardous), `alarm` | Gas Library portable_multigas_detector (Industrial Scientific ITX, Wikimedia Commons) |
| `tankscope` | floor under the case | infrared HC-in-inert meter: display with % vol and bar, keys, handle, pump bay with a clear cover, long sample line with filter and weighted probe | `case`, `display`, `pump`, `line`; `reading` (0 to 5 % vol), `on` (pump turns) | Crowcon Gas-Pro TK / Tank-Pro maker's page https://keison.co.uk/crowcon-gas-pro-tk.shtml (dual IR, % vol, internal pump, line up to 30 m); no photo of the original Tankscope found |
| `gas_detection_panel` | floor under the cabinet | fixed cabinet: display, lamp per sample point, ALARM / FAULT lamps, point selector, keys, service bay with pump, sensor, solenoid valves, flame arresters, eight sample lines | `display`, `lamps`, `selector`, `pump`, `lines`; `point` (1..8), `alarm` (gas at point 3) | Gas Library kbga_0301 (gas detector console diagram: sensor, pump, solenoid valves, flame arresters, lamps, lines) |
| `detector_tube_set` | floor under the carton | carton with lid open on ten glass tubes, box label with gas and expiry date, bellows pump with a tube fitted, printed scale and stain | `box`, `label`, `tubes`, `pump`, `tube`; `squeeze`, `stain` | Gas Library detector_tubes_stains, draeger_accuro_pump_with_tube, detector_tube_reading_closeup |

## People, deck equipment, jetty and effects (batch 4)

The parts the Gas Basic scenes drew from boxes and cylinders. True size unless the row says otherwise; each stands on
the floor or on its own deck, support or base, and puts its label anchors on itself. Each has
`examples/kit_<part>.kit3d.json`; `scripts/test_kit3d_parts.py` builds every one of them in full and in lite light and
checks the warnings, the tablet budget (30,000 triangles, 60 draws for the part alone), the anchors and the footing.
Pipe colours follow ISO 14726 (`ISO14726` in kit3d.js: liquefied gas yellow ochre, fire main red). Reference photos and
their credits: Gas Basic `kit_refs\refs_batch4.md`.

| type | at | settings | sub-parts / states | reference |
|---|---|---|---|---|
| `worker` | between the feet | `h` 1.8, `pose` stand / reach / kneel, `color` (suit), `helmet`, `tool` radio, `gear` scba: boiler suit with reflective tape, boots with soles, gloves, hard hat | - | adult body proportions (EN ISO 7250); replaces `person` in new scenes |
| `scba_wearer` | between the feet | a `worker` in breathing apparatus: full-face mask with demand valve and head harness, back plate with the cylinder valve down, straps, belt, chest gauge on its hose; `cylinder` colour | `mask`, `set`, `gauge` | Wikimedia Commons A_Sailor_dons_a_self-contained_breathing_apparatus (US Navy, public domain); Drager rig front and back |
| `cargo_manifold` | deck under the middle flange, ship's side +z | `lines` "LVL", `spacing` 2, `h` 1.1, `rl` / `rv`, `deck`, `run` 4.4 (flange to header; under 4 the short form for a small deck: no spool, about 2.2 m at the least), `headers` (false: the lines come up through the deck): liquid header low, vapour header high, manifold ball valves with actuators and open / shut indicators, gauges, drain cocks, ochre bands, name plates, reducer spools, presentation flanges with blanks, drip tray with lip, rail | `liquid`, `vapour`, `valves`, `gauges`, `flanges`, `tray`; `shut`, `blank` | Wikimedia Commons Chassiron_pipes.jpg (presentation flanges); sea-man.org cargo handling (gas carrier crossover); OCIMF / SIGTTO manifold layout |
| `dew_point_meter` | floor under the body (10 times real size) | hand-held body, display in degrees C, keys, stainless sample cell, flow meter with float on brackets, sample hose with quick coupling | `body`, `display`, `cell`, `flowmeter`, `hose`; `reading` (+10 to -60 C), `flow` | Shaw SADP portable hygrometer (maker's image via Instrumart) |
| `jet_flame` | deck under the open flange | `len` 2.6, `h` 1.2, `r`, `dir`, `bend`, `smoke`: the line on its supports ends in the failed flange; three nested teardrops (core white-yellow, body orange, tip red-orange) that fade at their edges, licks over them, the flange face lit | `line`, `flame`; `on` (default 1; flickers) | weak: Wikimedia Commons Blow_Torch_(48075078078).jpg (Daniel Garcia, CC BY-SA 2.0); no free photo of a gas jet-fire test found |
| `oxygen_resuscitator` | floor under the case | case with the lid up (foam, instruction card), white medical oxygen cylinder in strap cradles, regulator with contents gauge and flow selector, oxygen tube, self-inflating bag with valves and reservoir, mask in its recess, six airways | `case`, `cylinder`, `regulator`, `bag`, `mask`, `airways`; `open`, `flow` | no photo found (Commons none, maker pages refused); built from the ship's medical oxygen kit contents |
| `tank_c_section` | floor under the tank | `r` 3, `len` 14, `insulation` 0.2, `level` 0.55, `cut` 0.45: opaque shell with a window showing the plate's thickness, cladding and insulation cut back, liquid at its level (see-through), pump column from the dome to the sump, dome, extruded saddles with hardwood chocks | `shell`, `insulation`, `saddles`, `dome`, `liquid`, `pump`; `level` | sea-man.org cargo tank design (Fig. 2 and 13: type C section, saddle detail) |
| `pressure_gauge` | floor under the gauge (scale it up) | `d` 0.15, `max` 10, `hi` / `lo` (set-point arcs), `h` 0.45: dial with figures and BAR, pointer, glass, needle valve with T handle, siphon, stub on a supported line | `dial`, `valve`, `line`; `reading` | Wikimedia Commons ENI_02324744_CHUBASCO_(07).jpg (S.J. de Waard, CC BY-SA 4.0) |
| `loading_arm` | jetty deck under the riser, reach +x | `reach` [11, 3], `h` 6.5, `l1` 8, `l2` 8.5: riser, base swivel, trunnion, inboard arm with tail beam and counterweight, pantograph sheaves and rod, outboard arm, triple swivel, ERC (two valves and the collar), QCDC with jaws | `riser`, `inboard`, `outboard`, `counterweight`, `coupler` | Wikimedia Commons Marine-loading-arm.jpg (Herve Cozanet, CC BY-SA 3.0) |
| `sea_surface` | the mean water level | `size` [60, 40], `swell` 0.25, `color`, `slick` [x, z, r]: open water with a low swell; an oil or chemical slick with its sheen | `slick` | replaces the flat blue box |
| `jetty` | deck top at its centre, face +z | `size` [30, 12], `piles` 8: concrete deck, yellow edge, piles, cone fenders with frontal panels and face pads, quick-release hooks and bollards, pipe rack with ochre-banded cargo lines, rail | `deck`, `fenders`, `hooks`, `pipes` | gas terminal jetties (Gas Library kbga_0183, kbga_0514) |
| `fire_monitor` | base centre | `kind` post / tower, `h`, `aim` [yaw, pitch], `throw` 10: monitor with swivel, handwheel, barrel, nozzle, tiller; tower with platform, rail and ladder | `base`, `monitor`, `jet`; `on` (water arc) | Wikimedia Commons Cologne_Germany_Fixed-fire-fighting-monitor-01.jpg; ENI_02324744 tanker deck monitor |
| `hydrant_station` | deck under the hydrant | fire main on supports, hydrant globe valve with handwheel and instantaneous outlet, hose box on legs with door open ("FIRE HOSE"), flaked hose, nozzle on its hook | `main`, `hydrant`, `box`, `hose`, `nozzle`; `open` | Wikimedia Commons Bc_rueckreise_061_spirit_of_vancouver_island_feuer_schlauch_kasten.png (Achim Hering, CC BY 3.0) |
| `eyewash_shower` | platform centre | platform, stanchion, rose with stay-open valve, pull rod and triangle, eyewash bowl with sprays and push flag, green sign | `shower`, `handle`, `eyewash`, `sign`; `on` (water) | Wikimedia Commons ENI_02324744_CHUBASCO_(15).jpg (S.J. de Waard, CC BY-SA 4.0) |
| `rescue_tripod` | manhole centre on the deck | `h` 2.3: 600 mm manhole with bolted flange and its cover swung open, telescopic legs with feet and chain, head pulley, winch with crank, wire into the hole | `hatch`, `tripod`, `winch`, `line` | Wikimedia Commons Extraction_Tripod_(33726654415).jpg (Georgia National Guard, CC BY 2.0) |
| `flange_leak` | deck under the joint | `kind` liquid / gas, `h` 1.0, `r`, `color`: line on supports, bolted flange pair with a weeping gasket; drips into the tray and a pool; gas: frost crust, frozen drips, white vapour | `line`, `flange`, `drips`, `tray`; `on` | - |
| `lifeboat` | deck under the boat's middle, side +z | `len` 7.5, `beam` 2.6: totally enclosed boat (hull, orange canopy, fendering, windows, hatch, steering position, rudder and shroud), release hooks, davit arms with sheaves, cradles, falls, winch | `boat`, `davit`, `falls`, `hooks` | Wikimedia Commons Le_tanker_Ametysth_(6).JPG (Jean-Pierre Bazard, CC BY-SA 3.0) |
