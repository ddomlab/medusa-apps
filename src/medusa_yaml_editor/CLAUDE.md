# MEDUSA YAML Editor — Developer Briefing

## What is this?

You are building a GUI tool for editing YAML experiment files for **MEDUSA**, an automated laboratory chemistry platform that controls syringe pumps, hotplates, valves, and relay-controlled gas lines to run multi-day polymerization experiments. The GUI allows a researcher to compose an experiment visually rather than hand-editing YAML.

The output of this tool is a `.yaml` file that is executed by `MedusaYAML.py`, a Python interpreter that drives the hardware. The GUI does not interact with hardware directly — it only reads and writes YAML files.

---

## Files you need

- **`medusa_yaml_schema.yaml`** — the schema this GUI is built against. It defines every field the YAML supports: name, type, visibility (`required` / `optional` / `hidden`), default values, units, and allowed values for enums. Read this carefully before building any form component.
- **`example_experiment.yaml`** — a working example YAML to use as a reference and for testing load/save round-trips.

---

## YAML structure

A valid experiment YAML has exactly three top-level keys:

### `metadata`
Flat key-value configuration for the experiment. Contains the experiment name, hardware graph filename (`graph_layout`, a bare filename resolved against the MEDUSA `graphs/` directory), log file path, transfer ordering preference, and **global transfer parameter defaults** (draw speed, flush count, etc.). These defaults cascade down to treatments unless overridden.

### `experiment`
An ordered list of **stages**. Each stage has a name (`stage:`), a time offset from t=0 (`at:`, formatted as `XhYmZs` e.g. `24h`, `1h30m`), and an ordered list of **actions**. Stages are executed chronologically; the interpreter sleeps between them.

### `treatments`
A list of experimental conditions. Each treatment defines its vials (either via `vial_prefix` + `num_replicates`, or an explicit `vials` list), optional transfer parameter overrides, and a list of **stage entries** — which stages it participates in and with what source/volume.

---

## Key concepts for the GUI

### Transfer parameter inheritance
Transfer parameters (`draw_speed`, `dispense_speed`, `flush_count`, `flush_volume`, `flush_speed`, `flush_source`, `gas_flush`, `liquid_flush`, `pump_id`) exist at two levels:

1. **`metadata`** — global defaults, applied to everything
2. **`treatment`** — overrides globals for all stages in that treatment

The schema marks these as `default: inherited` at the treatment level. The GUI should show the user what value will actually be used (resolved from the chain), with a visual indicator that it is inherited vs explicitly set.

One-off `transfer` actions in a stage also accept these overrides, resolved the same way (from metadata globals, since they are not treatment-owned).

### Action types
Each stage contains an ordered list of actions. The action type is determined by the `action:` field. Each type has its own parameter set, enumerated in the schema under `actions:`. The supported types are:

- `execute_treatment` — no parameters; dispatches transfers to all active treatments at this stage
- `heat_stir` — `hotplate` (vessel node ID), `temp`, `rpm`
- `transfer` — explicit one-off transfer with `source`, `destination`, `volume_mL`, and optional transfer param overrides
- `slack_alert` — `message`
- `manual_intervention` — `message`; pauses execution and waits for keyboard input
- `await_command` — optional `command_file`, `poll_interval`; enters a live loop polling the command file and executing actions appended to it
- `exit_await_command` — no parameters; ends a live command loop when appended to the command file (silent no-op as a plan action)
- `exchange_atmosphere` — TBD, render as disabled/greyed out
- `gas_connection` — TBD, render as disabled/greyed out

### Vial definition
Treatments define vials one of two ways — these are mutually exclusive:
- **Auto-generate**: `vial_prefix: "100Vial"` + `num_replicates: 3` → `100Vial1`, `100Vial2`, `100Vial3`
- **Explicit list**: `vials: ["9055Vial1", "CustomVial"]`

The GUI should offer a toggle between these two modes.

### Stage cross-references
Treatment stage entries reference stages by name (the `stage:` field must match a stage name defined in `experiment`). The GUI should enforce this — the stage name field in a treatment entry should be a dropdown populated from the stages defined in the experiment section, not a free-text field.

### `at:` time format
Stage offsets use the format `XhYmZs` where each component is optional (e.g. `0h`, `24h`, `1h30m`, `90m`, `1h30m45s`). The GUI should provide a structured input (separate h/m/s fields) that serialises to this format.

---

## Suggested UI layout

The experiment has three clearly distinct sections that map naturally to a **three-panel or tabbed layout**:

1. **Metadata panel** — flat form, mostly text inputs and dropdowns
2. **Experiment (stages) panel** — a vertical timeline of stages; each stage is an accordion/card containing an ordered list of action cards. Actions should be reorderable (drag or up/down buttons) and addable/removable.
3. **Treatments panel** — a list of treatment cards; each card contains the vial definition, optional transfer overrides, and a list of stage participation entries.

A **live YAML preview** pane is strongly recommended — show the serialised output as the user edits, so they can verify what will be written to disk.

Load and save buttons should read/write `.yaml` files directly.

---

## Style

All frontends for this project follow a **brutalist UI style guide**: monospace font (Roboto Mono), heavy 2-3px solid borders, solid offset box-shadows (never blurred), no rounded corners, no gradients, high contrast black/white with semantic accent colours. Refer to the project styleguide for exact CSS values.

---

## What the GUI does NOT need to do

- Execute experiments or communicate with hardware
- Validate that node IDs (vessel names, hotplate names) exist in the graph JSON — that is the interpreter's job
- Handle the `dry_run` flag — that is a CLI concern, not a YAML authoring concern
- Support the compiled output format — that is generated by the interpreter, not authored

---

## Known schema gaps to be aware of

- `exchange_atmosphere` and `gas_connection` action parameters are TBD — render them as stubs with a "not yet implemented" label
- `flush_volume` / `flush_speed` are tracked and exposed in the YAML but are not yet fully wired through to hardware in the interpreter (there is a TODO in `MedusaYAML.py`) — they should still be editable in the GUI
- The `hotplate` field in `heat_stir` is semantically a vessel node ID (the interpreter looks up the connected hotplate automatically via the graph), not a hotplate node ID directly — the label in the GUI should reflect this
