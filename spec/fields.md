# Fields

Profile: **Fields**, requires Core. It adds a field block after a target (`app{uid=1}=debug`) and in vetoes (`!{type=deprecation}`, `!app{uid=1}`). An implementation without this profile reports every field block as `E_UNSUPPORTED` (see Profiles in the Introduction chapter).

## Field blocks

A field block `{…}` follows the target’s names and tests the record’s own fields. Its filters are separated by `,` and must all match. A target without names applies to every channel: `{request_id=abc}=debug`. With the Spans profile a span block may come first, and both must match: `app[request{user=5}]{action=save}=debug` (see the Spans chapter). The order is fixed: names, then `[…]`, then `{…}`, each block at most once; anything else is `E_INVALID_FIELD_BLOCK`.

| Filter | Matches when |
| --- | --- |
| `{f}` / `{!f}` | `f` is present (not null, not `''`) / absent |
| `{f=a\|b*}` | `f` is present and equals one of the values, globs allowed |
| `{f!=a\|b*}` | `f` is present and matches none of the values |
| `{f=500..599\|304}` | a range among the values: `f` is a number, or a string holding one, from min to max, both included; with `!=` it is outside every value |
| `{f=~"re"}` | `f` is present and the regex matches, unanchored |
| `{f!~"re"}` | `f` is present and the regex doesn’t match |
| `{f>=n}` (also `>`, `<`, `<=`) | `f` is a number, or a string holding one, and compares to the number `n` as written |
| `{?f op v}` | as `{f op v}`, or `f` is missing; works with `=`, `!=`, `=~`, `!~`, `<`, `<=`, `>`, `>=` |

- A missing field (null or `''`) fails every comparison unless the filter has `?`. A present but non-scalar field always fails. Only `{!f}` matches absence on its own.
- `?` is local to its filter: in `{a=1, ?f!=x}`, `a=1` must still match. `?f` without a comparison, `!?f` and `?!f` are errors.
- Booleans compare as `true` / `false`; numbers as their decimal string.
- `<`, `<=`, `>` and `>=` compare numbers, never text: `{status>=500}`, `{duration_ms>1000}`. The value after the operator is a number (an optional `-`, digits, an optional `.` and digits), else `E_INVALID_FIELD_FILTER`. A field that is not a number, or a string holding one, never matches; booleans are not numbers.
- A value `min..max` of two numbers, in the number format above, is a numeric range, both ends included: `{status=500..599}`, `{duration_ms=0.5..2.5}`. It is one value among others (`{status=200..299|304}`) and only matches a number, or a string holding one; booleans are not numbers. With `!=` a filter passes when no value matches, so `{duration_ms!=0..1000}` passes a field that is not a number. A range with `min` above `max` is `E_INVALID_FIELD_FILTER`. A quoted value is always text (`{v="500..599"}`), and so is a bare value whose ends are not both numbers (`{ver=1.2..3a}`). A range counts as one filter in rule selection, where `{status>=500, status<=599}` counts as two.
- A field name is always one of the record’s own fields, as the adapter exposes them; no name is reserved. The channel, level, message and template are not fields: rules, vetoes and patterns reach them. Adapters SHOULD document the fields they expose, and MAY expose the message, level or channel as ordinary fields under names of their own. Span fields are tested only in span blocks. Dotted paths dig into nested maps. Implementations MAY define namespaced paths (such as `context.x`) for libraries that keep fields in several places.
- `|` goes between values (`{env=acc|prod}`) and between target names (`a|b{f=1}`), not between blocks: `{a=1}|{b=2}` is `E_INVALID_FIELD_BLOCK`. For “this block or that one”, write two rules (`{a=1}=debug, {b=2}=debug`), two vetoes, or a group.
- Groups multiply out: an outer block is ANDed with every member’s blocks.
- Regular expressions follow the rules under Regular expressions in the Core chapter.

## Vetoes with blocks

A veto (see Vetoes in the Core chapter) MAY hold a span block, a field block or both, after its optional channel names: `!{type=deprecation}`, `!app{uid=1}`, `![health_check]`, `![request]{status>=500}`. It drops the records that match all of it. The filters keep their semantics, including `?`. A span block in a veto needs the Spans profile. Without the profile a veto’s block needs, the veto is `E_UNSUPPORTED`, and its sink is not built (see What errors do in the Reference chapter).
