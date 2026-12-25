# Patterns

Profile: **Patterns**, requires Core only. It adds pattern items (`~P`, `!~P`), directive patterns (`T~P=level`), Rust’s `/regex` suffix and the include and exclude variables (`LOG_[<SINK>_]INCLUDE[_<NAME>]`, `LOG_[<SINK>_]EXCLUDE[_<NAME>]`, listed with the other variables in the Core chapter). An implementation without this profile reports them as `E_UNSUPPORTED`; a sink whose exclude it cannot honour is not built.

## Patterns

A pattern is a regular expression matched against the record’s template (see Regular expressions in the Core chapter). The template is the message before placeholders are filled in, as the logging library keeps it: an adapter MUST give the format string when the library keeps one, and otherwise the template is the final message. It is not a field: no field filter reads it, and no record field stands in for it. A pattern is written `~P` (matches) or `!~P` (does not match). `P` is quoted (`"…"`) or bare. A bare pattern ends at whitespace or at any of `~ / : = , ; | [ ] { } "`; a pattern that contains one of these is quoted. Where the pattern stands decides what it does.

**Why the template.** A pattern matches the template, never the interpolated message, for two reasons. The template is written by developers, while the message carries values from outside (paths, user names, headers): an exclude on the message would let anyone who can get matching text into a logged value drop their own records, from an audit sink too. And one pattern catches every occurrence of one event, whatever values fill it in. Matching the interpolated message is left open (see Open decisions in the Reference chapter); an adapter MAY expose the message as an ordinary field, which a field filter then reads by the name the adapter gives it. What a pattern sees:

```bash
# logger->info('{method} {path}', ['method' => 'GET', 'path' => '/health'])
LOG_STDERR='info, !~"^GET /health"'           # passes: the template is "{method} {path}"
LOG_STDERR='info, !~"^\{method\} \{path\}$"'  # dropped
```

Where a logging library keeps no format string, the template is the message (see Patterns above). There, patterns read interpolated values too, so a sink that must not lose records to input SHOULD NOT rely on excludes. Each adapter states which one it gives.

**Pattern items.** At the start of an item, a pattern applies to the whole sink:

- `!~P` is a veto: it drops records whose template matches `P`, the same as one exclude variable.
- All `~P` items in the sink’s directives join the sink’s include veto, together with its include variables: a record must match at least one of them. Includes from a `*:` section and from the sink’s own section are therefore OR’d.
- Pattern items carry no level (`~P=level` is `E_INVALID_ITEM`) and MUST NOT appear in `LOG_LEVEL`.
- Pattern items MAY appear in group definitions; `@name` adds them to the directive that references the group. Full vetoes `![…]` stay forbidden there (`E_VETO_IN_GROUP`).

**Directive patterns.** Directly after a target and its blocks, a pattern narrows that directive: `T{f=v}~P=level` applies only to records of `T` with `f=v` whose template matches `P`, and `T!~P=level` only to those whose template does not. A directive pattern selects records for the rule; it never drops them by itself. Several patterns on one directive are AND’d, and each counts as one filter in rule selection. `T~P=off` drops matching records of `T` only, where the item `!~P` drops them from the whole sink.

**Rust `/regex` suffix.** For compatibility with `RUST_LOG`, a directive MAY end with `/` and a regex: everything after the first `/` outside quotes, brackets and braces, up to the end of the directive (in a single-variable configuration, the next `;`), trimmed and taken literally. It is the same as a final item `~"regex"`. Channel names therefore never contain `/`. A regex with `;`, or one that should apply next to other pattern items, is written as `~"…"`.

```bash
LOG_GROUP_NOISE='!~"^Health check", !~"^Solr ping"'
LOG='stderr: info, @noise, !~"^Deprecated", user~"^Login"=warning, runtime~"^Notice"=off;
     sentry: error, ~"(?i)payment|checkout", ~"^Order \d+ failed"'

# A RUST_LOG value pasted as is: the same as info, hyper=warn, ~"^GET /api"
LOG_STDERR='info,hyper=warn/^GET /api'
```
