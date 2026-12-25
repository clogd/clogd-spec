# Spans

Profile: **Spans**, requires Fields. It adds span blocks (`[name]`, `[name{…}]`, `[{…}]`) after a target and in vetoes. An implementation without this profile reports span blocks as `E_UNSUPPORTED`; a sink with a span block in a veto is not built.

## Span blocks

A span block `[…]` tests the spans around a record, as in tracing’s `EnvFilter`. It comes after the target’s names and before a field block, and both must match: `app[request{user=5}]{action=save}=debug` passes records of `app` inside a `request` span with `user=5` whose own field `action` is `save`.

| Block | Matches when |
| --- | --- |
| `[name]` | the record is inside a span named `name` |
| `[name{f=v}]` | the record is inside a span named `name` whose fields match |
| `[{f=v}]` | the record is inside any span whose fields match |

- A span name is a name or a quoted string and MAY be a glob (`req*`). It cannot contain `=`, `~` or `|`: `[foo=bar]` and `[request|job]` are `E_INVALID_FIELD_BLOCK`. For “this span or that one”, write two rules.
- A span filter tests every span around the record, innermost first; one matching span is enough. Inside its braces, field names refer to that span’s fields, with the same filters and dotted paths as record fields.
- Span fields are tested only in span blocks, and record fields only in field blocks. `{user=5}` never matches a `user` that only a span has, and `[{user=5}]` never matches the record’s own `user`. This is the meaning `[{…}]` has in `RUST_LOG`.
- In rule selection, a span block counts as one filter plus one for each filter in its braces.
- Span filters work in vetoes too: `![health_check]` drops everything inside a `health_check` span.

**Where spans come from.** The adapter supplies the spans around a record, innermost first, each with a name and fields: Rust from `tracing`, OpenTelemetry-based adapters from the current span and its attributes. Adapters for loggers without spans MAY derive spans from record data, for example from a field set in code; how is implementation-defined, and such data is then a span, not a record field. The core asks the adapter for span names and for single span fields by depth, innermost first, so fields are read only when a filter tests them. Without spans, every span block fails.
