# data/: the version-keyed row store (repo-only, never shipped)

Every version-dependent GUI fact lives here exactly once. `scripts/gen.py` folds the rows into one
card per UI era (`references/eras/*.md`), and `scripts/lint.py` uses the rows' `symbols` to reject
code blocks that use a symbol outside its valid range. Edit rows, run `python -I scripts/gen.py`,
then `python -I scripts/lint.py`, and commit rows and cards together.

- `eras.toml`: the cards. One per expert band, except that band A splits at 1.20.2.
- `rows/<area>.toml`: `[[row]]` tables. The file split is only for editing; the generator merges them.

## Row fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique, dotted (`screen.render.extract`). Never reuse an id for a different fact. |
| `subsystem` | yes | Card section; one of the keys of `SUBSYSTEMS` in `scripts/gen.py`. |
| `member` | yes | What the fact is about (a method, class, field, file key or concept), short. |
| `loader` | no | `vanilla` (default), `fabric`, `neoforge` or `forge`. Use `vanilla` for Mojang code shared by every loader. |
| `since` | yes | First MC version the fact holds on (inclusive), from `VERSIONS` in `gen.py`. 26.x is tracked per minor (`26.1`). Loader-only versions (NF 21.0, fabric-api 0.116.0) go in `note`; `since` is the first MC version with that loader build. |
| `until` | no | First MC version the fact **no longer** holds on (exclusive). Omit if it still holds on 26.4. |
| `kind` | no | `state` (default: "on these versions X is Y"), `change` (a one-off event shown only in the arriving section of the era containing `since`), `gotcha` (listed under the era's gotchas) or `unverified` (listed under *Could not verify*). |
| `value` | one of value/code | Markdown for the table cell, one line. For `state`, the signature or value on this range. |
| `before` | no | For a `state` row: overrides the auto-found predecessor in the "Arriving here" table. Use it when the old form has no row of its own. |
| `code` | one of value/code | An idiom snippet valid on the **whole** `[since, until)` range for `loader`. The generator labels its fence with the era range. |
| `lang` | no | Fence language for `code` (default `java`; `json`, `jsonc`, `toml`, `properties`, `text`). |
| `silent` | no | `true` if code compiles but behaves wrong across the boundary. Silent rows sort first. |
| `conf` | yes | `★★★` (javap / decompiled jar, official javadoc, maven metadata), `★★` (official blog, primer, changelog), `★` (community or inferred). |
| `note` | no | Short qualifier appended to the cell. |
| `source` | no | Where the fact was verified (jar version, primer, PR). Not rendered. |
| `symbols` | no | Identifiers this row asserts are **valid** on its whole range (and loader, if not vanilla). The lint takes a symbol's valid set as the union over all rows that list it, so list a symbol only on rows where it really exists. |

## Modelling rules

- A signature change is two `state` rows with the same `subsystem`, `member` and `loader`: the old one
  ends where the new one starts (`until` = the new `since`). The card's "Arriving here" table pairs them.
- Do not write version ranges into `value` text ("1.21.6+: …"); split the row instead. Cards already
  say *(from X)* or *(until X)* when a row starts or ends inside an era.
- A `code` snippet must compile on every version and loader in its range. If it doesn't, split it.
- Prefer one row per member per range over wide multi-fact rows; cards stay greppable.
