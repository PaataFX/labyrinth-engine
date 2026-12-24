# labyrinth-engine

ლაბირინთის სისტემის სამუშაო რეპოზიტორი.

## საქაღალდეების სტრუქტურა

- `sources/raw/` — პირველადი ლაბირინთის DOCX წყაროები:
  - `MEGA DUNGEON.docx`
  - `Room_options.docx`
- `sources/campaign/` — კამპანიის/არცის დამატებითი DOCX წყაროები.
- `data/normalized/` — DOCX-ებიდან ამოღებული Markdown/JSON მონაცემები.
- `data/generated/` — გენერატორის მიერ შექმნილი სექტორები, ოთახები და DM ბარათები.
- `scripts/` — კონვერტაცია, ვალიდაცია და გენერაციის ხელსაწყოები.
- `maps/` — ლაბირინთის გრაფები და რუქები.
- `docs/` — ტექნიკური დოკუმენტაცია.
- `archives/` — კამპანიისა და პერსონაჟების გვერდითი არქივები.

## სიმართლის წყაროები

ლაბირინთის წესებისა და ოთახების კატალოგის მთავარი წყაროებია მხოლოდ:

1. `sources/raw/MEGA DUNGEON.docx`
2. `sources/raw/Room_options.docx`

`sources/campaign/`-ისა და `archives/`-ის ფაილები ლაბირინთის წესებისთვის არ გამოიყენება.

## English canonical model

For English-first AI work, use:

- `docs/RULES_EN.md` for canonical English rules.
- `data/english/taxonomy.json` for stable English identifiers.
- `data/english/room_options.json` for catalog records.
- `data/rules.json` for machine-readable Blacklists and bounds.
- `data/schemas/` for room, sector, and room-option schemas.
- `data/schemas/session_state.schema.json` for saved session room state.
- `data/room_options_catalog.json` for the canonical catalog copy.

Georgian source text is retained as `source_text`. Official D&D terms are preserved only when they
already appear in the source; project-specific terms use the canonical English schema.

## Validation

Export and validate the normalized model:

```bash
python3 scripts/export_docx.py
python3 scripts/export_english.py
python3 scripts/validate_labyrinth.py
python3 -m unittest discover -s tests -v
```

## Weighted generation

The first hierarchical generator reads `data/generation_config.json`, then:

1. chooses a weighted main room type;
2. chooses a weighted subtype for puzzle, combat, or rest rooms;
3. chooses at most one environment/trap/general modifier according to source rules;
4. chooses exactly one size;
5. chooses an exit count and door state;
6. draws a catalog option from a shuffled, non-repeating deck;
7. validates the room before writing it.

Generate seeded sectors and Markdown DM cards:

```bash
python3 scripts/generate_labyrinth.py --sector-count 2 --room-count 8 --seed 2026
```

Generated files are written to `data/generated/`. The weights are data, not code, so they can be
adjusted without changing the generator.

Generated sectors are graph-validated as part of creation and by the validation command:

```bash
python3 scripts/validate_labyrinth.py
```

Graph validation checks room references, duplicate edges, and the exact match between declared
room exit counts and bidirectional graph degree.

## Session room state

Initialize a playable session state for a generated sector:

```bash
python3 scripts/session_state.py init --sector sector-0001 --party-size 4 --output data/generated/session.json
```

Available transitions:

```bash
python3 scripts/session_state.py enter --sector sector-0001 --room room-0001-0001 --door door-a --state data/generated/session.json
python3 scripts/session_state.py complete --sector sector-0001 --room room-0001-0001 --state data/generated/session.json
python3 scripts/session_state.py leave --sector sector-0001 --room room-0001-0001 --target room-0001-0002 --direction forward --state data/generated/session.json
python3 scripts/session_state.py show --state data/generated/session.json
```

Use `--full-party` with `leave --direction same` for the blue-room reset trigger.

## Local visual interface

The primary viewing interface is a browser screen controlled by the DM:

```bash
python3 scripts/serve_web.py
```

On Windows, double-click `launch_labyrinth.bat` or run:

```powershell
.\launch_labyrinth.ps1
```

The interface opens at `http://127.0.0.1:4173/web/`.

It includes:

- a sector graph
- room selection
- transparent SVG room visuals
- DM-only room details
- enter, complete, and leave controls
- Player View mode for screen sharing
- a reveal/hide control for the shared room visual

## Transparent visual assets

Visual assets are generated as transparent SVG layers:

```bash
python3 scripts/build_visual_assets.py
python3 scripts/generate_labyrinth.py --sector-count 1 --room-count 12 --seed 2026 --output data/generated
python3 scripts/compose_room_visual.py --sector sector-0001 --output data/generated/visuals
```

- `assets/manifest.json` — asset IDs and files.
- `assets/svg/forms/` — editable door/background forms.
- `assets/svg/main-symbols/` — main room type symbols.
- `assets/svg/subtypes/` — subtype symbols.
- `assets/svg/modifiers/` — modifier and size symbols.
- `assets/preview.html` — asset preview.
- `data/generated/visuals/` — composed room SVGs.

All assets are transparent and black-on-transparent. Recoloring, glow, shadows, textures, and
brightness presentation can be added in an image editor or later CSS layer. Flickering is represented
by SVG animation for the `flickering` door state.

## DOCX კონვერტაცია

ორივე პირველადი ლაბირინთის DOCX წყაროს Markdown-სა და JSON-ში გადააქცევს:

```bash
python3 scripts/export_docx.py
```

რეზულტატი იწერება `data/normalized/` საქაღალდეში. კონვერტაციის სტატუსი და წყაროების
checksum-ები ინახება `data/normalized/conversion_report.json` ფაილში.
