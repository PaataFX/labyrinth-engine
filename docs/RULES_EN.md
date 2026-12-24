# Labyrinth Rules — Canonical English Model

This document is an English implementation model derived only from `sources/raw/MEGA DUNGEON.docx`.
Georgian remains the source-language record. English identifiers are canonical for software use.

## Project-Specific Terminology

The following names are project-specific terms, not official D&D names:

- `room`
- `room type`
- `puzzle`
- `combat`
- `rest`
- `corridor`
- `exit`
- `modifier`
- `submodifier`
- `environment modifier`
- `trap modifier`
- `size modifier`
- `door marking`
- `back color`
- `symbol brightness`
- `sector`
- `tick-tock`
- `party split`
- `coin`

Official D&D terms used by the source, such as `Short Rest`, `Long Rest`, `Resistance`,
`Advantage`, `Disadvantage`, `Saving Throw`, `Concentration`, `AOE`, `Hit Points`, `CR`,
`Spell Slot`, `Exhaustion`, `Grappled`, `Restrained`, `Blinded`, `Paralyzed`, and
`Incorporeal`, remain in their standard D&D form.

## Labyrinth Structure

The labyrinth is an unstable, magic-affected pocket dimension below the prison. Rooms are
normally connected by doors, rather than by ordinary corridors.

Normal room exit counts:

- Most rooms: 1 exit
- Less common: 2 exits
- Rare: 0 exits
- Corridor: exactly 3 or 4 exits

## Main Room Types

- `puzzle`
- `combat`
- `rest`
- `corridor`
- `exit`

### Puzzle Subtypes

- `mechanism`
- `logic`
- `code_recognition`
- `complex_puzzle`

`complex_puzzle` cannot be used as a modifier on another room type.

### Combat Subtypes

- `duel`
- `ambush`
- `waves`
- `coin`
- `boss`

`boss` may appear only in rooms whose main type is `combat`; it may not be added as a modifier.

`boss` exists only in rooms whose main type is `combat`.

### Rest Subtypes

- `food_and_drink`
- `rest`
- `healing`
- `preparation`
- `treasure`
- `library`

### Exit Subtypes

- `outside_city`
- `city_underneath`
- `above_in_prison`
- `prison_arena`

## Door Markings

Each door marking has five properties:

1. `shape`: background or surface containing the marking.
2. `symbol`: the room's main type.
3. `back_color`: reset or persistence state.
4. `symbol_brightness`: magic and rule state.
5. `other_symbols`: modifiers and submodifiers.

## Symbol Brightness

- `dim`: the base labyrinth rule is active; occurs in at least 90% of cases.
- `full`: the magic restriction is fully removed.
- `flickering`: an individual exception applies, such as anti-magic or an item/element restriction.

## Modifier Categories

### General Modifiers

- `npc`
- `illusion`
- `deal`

`deal` may appear with combat room subtypes; it is independent of the combat subtype and does not
automatically conflict with them.

### Environment Modifiers

Only one environment modifier may be active in a room:

- `safe_environment`
- `minor_hazard`
- `dangerous_environment`
- `overhead_entry`
- `liquid`
- `tiers`
- `restricted_space`
- `anomaly`

### Trap Modifiers

- `tick_tock`
- `hidden_trigger`
- `bait`
- `party_split`

### Size Modifiers

Only one size modifier may be active:

- `small`: radius at most 64 metres.
- `medium`: radius greater than 64 metres and at most 180 metres.
- `large`: radius greater than 180 metres.

## Back Colors

- `blue`: resettable. Reset occurs only when the entire party exits through the same door and closes it.
- `green`: persistent/one-time. It applies to `rest` rooms and selected special rooms.
- `red`: locked. The rear door closes on entry and reopens only after the room condition is fulfilled.

`sanctuary` is normalized as a synonym for the `healing` rest subtype. The exact scope of green
rooms outside that subtype remains unresolved and must not be inferred by the validator.

## Parallel Door Blocking

- Entering a `combat` or `puzzle` door closes the room's other doors.
- Entering a `corridor` or `rest` door does not close the room's other doors.
- Remaining doors reopen after active completion or after a real attempt followed by retreat.
- After retreat from an attempted `combat` or `puzzle` room, all doors in the room reopen.

`corridor` may be used as a main-type modifier. It retains the corridor rule of 3–4 exits.

## Room Isolation

Monsters, traps, and items cannot normally leave their room. Rare exceptions are source-defined.

## Main-Type Blacklists

### Exit

`exit` blocks every subtype and modifier, including environment and size modifiers.

### Rest

`rest` blocks negative/dangerous modifiers and combat subtypes:

- `minor_hazard`
- `dangerous_environment`
- `ambush`
- `waves`
- `boss`
- `duel`
- `coin`
- `tick_tock`
- `hidden_trigger`
- `bait`
- `party_split`
- `anomaly`
- `illusion`
- `overhead_entry`

### Corridor

`corridor` blocks `boss`, `duel`, `waves`, `ambush`, `coin`, `tick_tock`, `party_split`,
and every `rest` subtype.

### Puzzle

`puzzle` blocks `duel`, `ambush`, `waves`, `coin`, and `boss`.

### Combat

`combat` allows `rest` subtypes unless the active combat subtype itself forbids them.

## Mutual Blockers

- Environment: `safe_environment`, `minor_hazard`, and `dangerous_environment` mutually block one another.
- Size: `small`, `medium`, and `large` mutually block one another.
- `boss` blocks `duel`, `ambush`, `waves`, and `coin`.
- `duel` blocks `ambush`, `waves`, `coin`, `boss`, and every `rest` subtype.

## Canonical Data Rules

- Every English category and value uses a stable lowercase identifier.
- Georgian text remains the retained source text.
- Every generated catalog record includes source filename, paragraph index, and source SHA-256 checksum.
- Only source-corrected content is active.
- The original DOCX files remain unchanged.