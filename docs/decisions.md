# Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-11-03 | Built from scratch (no code/content from other projects) | Developer request |
| 2026-11-03 | C++ only for online (EOS); all gameplay in Blueprint | Developer request; VibeUE is strongest at BP authoring |
| 2026-11-03 | Online service: EOS, listen server | Developer request |
| 2026-11-03 | Rope movement = BP pendulum on CharacterMovement, client-authoritative (`bServerAcceptClientAuthoritativePosition`, `bIgnoreClientMovementErrorChecksAndCorrection`) | BP custom movement cannot join CMC prediction; co-op has no cheating concern. Must be validated in 2-player test (P1) |
| 2026-11-03 | W/S = rope winch (shorten/lengthen) | Proposed by AI, accepted ("whatever is most useful") |
| ~~2026-11-03~~ | ~~Camera faces facade; edge-pan when tool nears screen edge; hold RMB for free look~~ | Superseded below |
| 2026-11-03 | Cleaning: low-res grid per glass panel (gameplay + replication) + render-target mask (visuals); replicate brush strokes, not textures | Cheap to replicate; GPU readback avoided |
| 2026-11-03 | Gondola: kinematic level base, sway only on visual mesh | Physics-rotating platforms jitter in MP |
| 2026-11-03 | Project path `C:\Dev\Unreal\WindowCleaning` | MSVC breaks on `Ö` in user-profile path |
| 2026-11-03 | Cleaning net flow: owner predicts → Server RPC (reliable) authoritative → Multicast (unreliable) cosmetic replay | Responsive locally, server owns grid + money; cosmetic loss acceptable |
| 2026-11-03 | Vendored VibeUE patched locally (custom event RPC flags in build_graph) | No other scripted way to set RPC flags; editor tooling, not gameplay C++ |
| 2026-11-03 | User does all play-testing; AI only compiles/static-checks | Developer request |
| 2026-11-03 | Mouse = camera look; hold LMB scrubs where the crosshair meets the glass (within arm reach) | Developer: always staring at the glass was annoying |
| ~~2026-11-03~~ | ~~Rope attachment: 8 hooks on the gondola~~ | Superseded below |
| 2026-11-03 | Each player's hook is a trolley on a closed roof rail around all 4 faces; A/D drives it, body swings after it; server assigns a free trolley on join | Developer: A/D must move what I hang from, and all 4 faces must be reachable |
| 2026-11-03 | Tower is square with glass on all 4 faces | Developer request |
| 2026-11-03 | Gondola = vertical lift + shop. The roof rail ring rides with it (everyone's hook moves with the gondola) | Developer choice |
| 2026-11-03 | Anyone on the gondola can hold UP/DOWN on its panel; opposite presses cancel; server-simulated | Developer choice |
| 2026-11-03 | E near the gondola boards it (walk on the platform); panel and shop screen are inside; E again returns to the rope | Developer choice |
| 2026-11-03 | Shop = on-screen menu opened from the gondola screen | Developer choice |
| 2026-11-03 | Shop: a tool is bought by and for the buyer (from the shared pool); tools replace each other in DT order | Developer choice |
| 2026-11-03 | Upgrades: Trolley, Winch, Push (per buyer) and Gondola speed (team-wide), 3 levels each | Developer chose the four; per-buyer vs team split proposed by AI |
| 2026-11-03 | Provisional tool table: Sponge 0/12cm/0.6, Small squeegee 400/15/1.0, Large 1500/25/1.0, Double 4000/25/1.8, Rotating brush 9000/30/2.5 | Developer approved draft |
| 2026-11-03 | (AI, pending review) Squeegees clean a horizontal blade strip: Radius = half blade length, new Thickness column (3 cm; double-headed 6 cm); sponge/brush stay round | Developer away; keeps the approved Radius/Price/Power numbers |
| 2026-11-03 | (AI, pending review) Cleaning amount per stroke = Power x min(1, distance moved / tool thickness) — one full pass of a squeegee = Power | Same feel as the sponge rule, works for thin blades |
| 2026-11-03 | City on the ground, cloud deck, tower pierces the clouds; environment meshes modelled in OpenSCAD | Developer request |
| 2026-11-03 | (AI, pending review) Work zone at 3.8 km, cloud deck 1.5-3.5 km, tower crown + 150 m mast, 3.2 km city square of seeded 100 m blocks | Developer asked for 'very high above the clouds'; exact numbers are AI choices |
| 2026-11-03 | The shift starts on the street at the tower entrance; the gondola waits there and the team rises with it, floor by floor; the whole building is to be cleaned and the game should be long | Developer request |
| 2026-11-03 | The rope rig (rail + hooks) is part of the gondola and rises with it | Developer request |
| 2026-11-03 | Players joining after the team has boarded spawn inside the gondola | Developer choice |
| 2026-11-03 | (AI, pending review) Rope only from a gondola at least 6 m up (`RopeMinHeight`); E in the parked gondola steps out to the street; entrance portal left of the gondola, podium removed | Needed so ropes never hang below the street |
| 2026-11-03 | Glass cleaning visuals: textured dirt layer (streaks, water spots, bottom grime) wiped by soft brush stamps into a 4x finer mask; ragged edges and wipe smears on half-clean areas; aluminium curtain-wall frames around panes | Developer: "flat plane on glass" looked bad; method chosen by AI (gameplay grid unchanged) |
| 2026-11-03 | City = New York on Manhattan's real plan (1811 grid, real avenue spacing, Broadway diagonal, older downtown grids, Central Park, rivers, bridges, boroughs) generated as Nanite glTF tiles by `Tools/city/build_city.py` | Developer request |
| 2026-11-03 | (AI, pending review) No visible city edge: 3D boroughs to 9 km, then a procedural city-texture ground to 150 km, ocean to the south, haze | Developer asked for a solution; this is the AI's choice |
| 2026-11-03 | (AI, pending review) Tower placed on 42nd St / 6th Ave (Bryant Park next door), facing west onto 6th Ave | AI choice inside the Manhattan layout |
| 2026-11-03 | Art direction: toony and smooth, not realistic (cel shading, ink outlines, saturated pastel palette, round trees) | Developer request |
| 2026-11-03 | (AI, pending review) Toon done as a post-process (cel bands + outlines) over standard lit materials; band thresholds / ink width are material parameters | Lets every existing asset go toon at once |
| 2026-11-03 | (AI, pending review) Street traffic is cosmetic and local per machine (not replicated): players may see different car positions | Zero network cost; cars do not affect gameplay |
| 2026-11-03 | (AI, pending review) Interior mapping is procedural (no textures) with a toon palette | Matches the toon direction; can be swapped for painted room atlases later |
| 2026-11-03 | Tower height halved to ~1.9 km | Developer request |
| 2026-11-03 | One pane per structural bay (column every joint, beam every floor) | Developer request |
| 2026-11-03 | Look: realistic lighting + ink outlines only (cel shading dropped) | Developer request |
| 2026-11-03 | Cloud deck below the roof (0.6-1.6 km); inside it the facade stays visible (clear bubble around the camera) | Developer request; bubble size AI choice (30 m clear, 120 m fade) |
| 2026-11-03 | First five floors = lobby: plain glazing, no fake rooms; grand skyscraper entrance | Developer request; design + name 'SKYLINE TOWER' are AI choices (pending review) |
| 2026-11-03 | Whole tower is cleanable: panes streamed around the gondola (62 m below the rail .. 4 rows above), touched panes saved/restored; sections = 8 floors x half a face | Developer request; streaming window sizes are AI choices |
| 2026-11-03 | Gondola: R/F held = up/down from anywhere on it; hold E 1 s to leave; tool rests lower right, only on the glass while scrubbing | Developer: kept leaving by accident, tool in the screen centre was annoying; key choice AI (pending review) |

- 2026-11-03: Visual target changed to a Fortnite-like stylized look (developer: "oyunun görünüşünün fortnite gibi görünmesi lazım"). Bright saturated colours, sun/shade contrast, soft rim, white puffy clouds; no outlines, no cel bands. Implemented as shared material function + lighting/post grade (L1).
- 2026-11-03: Clouds are stylized toon mesh clouds (developer: "bulutları da stylized toonish bir bulut yapar msn"), replacing the volumetric deck; same layout rule (deck below the roof, glass visible inside).
- 2026-11-08: Online = Epic Online Services only (developer: "eos kullanalım ama steame çıkıcak oyun sadece epiğin online servisini kullanalım"); the game ships on Steam. (AI, pending review) Implementation: UE Online Services v2 with the EOS Game Services backend (OnlineServicesEOSGS: EOS Connect, no Epic account needed), EOS lobbies/sessions + EOS P2P net driver (no port forwarding). Login: Steam session ticket -> EOS Connect for release (needs the Steam App ID + Steamworks Web API key in the EOS portal), EOS Device ID for development before the Steam page exists. Joining by a short session code + session list, since EOS Connect has no friend list (Steam-overlay invites would use Steam's service; open question for the developer). Developer has no EOS Developer Portal product yet.
- 2026-11-09: Falling (developer choices): causes = wind gusts + ropes of two players tangling; on a fall a backup safety line catches the player some floors lower (dangling, cannot clean); rescue = the team lowers the gondola to that height and takes the player in. Top priority before any of that (developer: "ip fiziğine daha da odaklanalım en önemlisi bu, daha smooth olmalı ip hareketleri"): smoother rope movement. Rope wear / snapping from hard pushes was not chosen.
- 2026-11-09: Falling details (developer): wind gusts are safe while your feet are on the glass, dangerous while swinging in the air (no extra key); the backup line catches ~6 floors (24 m) lower; the dangling player presses E once the gondola is close; no money penalty, only lost time. (AI, pending review) The backup line hangs from a fixed height on the building (the hook's height at the fall), because the hooks ride the gondola: lowering it would lower the fallen player too. The fallen player can still slide sideways slowly (A/D, `FallSideMult`) to reach the gondola's side; cannot winch or clean.
