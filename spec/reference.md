# Reference

Diagnostics, conformance vectors, examples, known ambiguities and open decisions for all profiles.

## Diagnostics

Diagnostics carry a stable code, the variable and the offending text. Messages are implementation-defined; codes are normative.

### What errors do

A configuration with an error (an `E_` diagnostic, `E_UNSUPPORTED` included) MUST be refused by default: the implementation reports every diagnostic and builds no sink, for example by throwing. Warnings (`W_`) never refuse a configuration. Implementations MAY offer two other modes, chosen in code or deployment configuration and never by a variable under the prefix:

- **Block:** what is invalid is dropped with its diagnostic, but a sink is not built when it would lose a filter that keeps records out: a veto, a pattern item, the `/regex` suffix, or an include or exclude variable. A global include or exclude variable stops every sink. Other errors only drop what they are about.
- **Drop:** what is invalid is dropped with its diagnostic, and every sink is built.

Refusing suits a configuration read at startup: a refused configuration stops a rollout, and running processes keep the configuration they have. Where the configuration is read per request without a health check, Block keeps one typo from failing every request. In every mode, a refused configuration and a sink that is not built MUST be reported somewhere that does not depend on the logging being configured, such as standard error.

| Code | Raised when | Effect |
| --- | --- | --- |
| `E_UNBALANCED` | Brackets or quotes don’t balance | Parse what can be parsed |
| `E_MISSING_SEPARATOR` | A line break inside a name, channel or unquoted value, or a top-level `:` followed by whitespace or the end of an item (usually a missing `;`) | Item dropped |
| `E_UNKNOWN_LEVEL` | A bare lead word, the level after `=`, or `LOG_LEVEL` is not a known level name; also an unknown name in a level range | Item or variable dropped |
| `E_INVALID_LEVEL_RANGE` | A level range `min..max` has an empty end, `off`, or a max below its min | Item dropped |
| `E_INVALID_ITEM` | An empty target, a veto or pattern item with a level, or a channel name that is quoted only in part or empty (`x"a"`, `""`) | Item dropped |
| `E_EMPTY_NAME` | An empty name between `\|` | Name dropped |
| `E_UNKNOWN_GROUP` | `@name` has no definition | Reference dropped |
| `E_RECURSIVE_GROUP` | A group contains itself, directly or indirectly | Reference dropped |
| `E_VETO_IN_GROUP` | A group definition contains a full veto (pattern items are allowed) | Item dropped |
| `E_INVALID_FIELD_BLOCK` | A block is out of place or malformed: not `name[span]{fields}` in that order, empty, `|` between blocks (`{a=1}\|{b=2}`, `[a\|b]`), or a span block that holds a field filter instead of a span name (`[foo=bar]`: write `{foo=bar}`) | Item dropped |
| `E_INVALID_FIELD_FILTER` | Malformed filter, `?f` without comparison, `!?f`, `!f=x`, a comparison with a value that is not a number (`status>=high`) | Item dropped |
| `E_INVALID_REGEX` | Pattern doesn’t compile, or leaves the RE2-compatible subset (default dialect only) | Item dropped; pattern variable ignored |
| `E_UNSUPPORTED` | An item, block or variable needs a profile the implementation does not implement (a field block without Fields, a pattern without Patterns, a span block without Spans) | Item or variable dropped; when it is a veto, a pattern item or an include or exclude variable, the sink is not built |
| `E_SECTION_NO_KEY` | A `LOG` section has no `:` | Section dropped |
| `E_SECTION_EMPTY_KEY` | An empty key in a section | Section dropped |
| `E_SECTION_MIXED_KEYS` | A section mixes sink and group keys | Section dropped |
| `E_RESERVED_SINK` | A sink is named `sinks`, `context`, `level`, `group`, `include`, `exclude` or `clogd`, or its name starts with `include_` or `exclude_` | Sink skipped |
| `E_INVALID_NAME` | A sink, group, context or level name is not ASCII letters and digits, starting with a letter, with single - or \_ between them | Sink or section skipped; group reference dropped; no context |
| `W_UNKNOWN_SINK` | An active sink isn’t provided by the implementation | Sink skipped |
| `W_UNKNOWN_VARIABLE` | Opt-in lint only: a variable under the prefix that nothing reads | Reported by the lint; never during normal configuration |
| `W_NONPORTABLE_REGEX` | Opt-in lint only, in the native dialect: a pattern outside the RE2-compatible subset | Reported by the lint; never during normal configuration |

## Conformance

An implementation conforms to a profile when it passes the shared test vectors of that profile and of the profiles it requires, for the spec version it declares. Vectors are written in YAML and published as JSON (see Files, JSON and the schema); each gives a profile, an environment, a sink, records and the expected outcome. A runner skips vectors whose profile the implementation does not declare, and runs the vectors that set `implements` only against implementations that declare exactly those profiles.

The vectors are in [`conformance/vectors/`](../conformance/vectors/), one YAML file per profile with the built JSON next to it. A vector looks like this:

```yaml
- name: group levels with post-filter
  profile: core
  env:
    LOG_SINKS: "file"
    LOG_GROUP_AUDIT: "info, user, content=notice"
    LOG_FILE: "off, @audit, content=off"
  sink: file
  cases:
    - { channel: user,    level: info,      expect: true }
    - { channel: content, level: emergency, expect: false }
    - { channel: runtime, level: error,     expect: false }
```

Every vector sets `profile` (`core`, `fields`, `patterns` or `spans`). A vector MAY also set `implements` (the exact profiles the implementation must declare; for testing `E_UNSUPPORTED`), `context` (no context when absent) and `separator` (flat channels when absent), `on_error` (`throw`, `block` or `drop`; `throw` when absent, so a vector with an error and no `on_error` expects the configuration to be refused, with exactly its diagnostics), list `sinks` to check the active set, or give `message`, `template`, `fields` and `spans` (innermost first, each a `name` with optional `fields`) for records.

A runner also checks, for every vector, that loading each configuration export (`effective`, `expanded` and `compact`, see From a map, and back) again with the same settings gives the same active sinks, the same directives per sink and per group, and the same diagnostics. `expanded` and `compact` are written from what was parsed, so a `LOG` section without a usable key (`E_SECTION_*`) and an invalid `LOG_LEVEL` leave nothing behind there; those diagnostics are left out of the comparison for those two configuration exports. For a refused configuration, the configuration exports are made from the same variables loaded with `drop`, and each must be refused with the same diagnostics, apart from those left out.

### Files, JSON and the schema

The vectors live in the spec’s own repository, `clogd/clogd-spec`, and are published with each spec version as packages that hold only the JSON files, the schema and the grammar: `clogd/spec` on Packagist, `@clogd/spec` on npm, the `clogd-spec` crate, the `clogd-spec` Python package, the Go module `github.com/clogd/clogd-spec` and the Java artifact `io.github.clogd:clogd-spec`. Each has the same API: the list of vector files, the vector files as JSON text in name order, the schema and the grammar. A runner pins one of them, or reads a checkout of the repository. The vectors are written in YAML, one file per profile, and published as JSON. People edit the YAML, which keeps directives readable and allows comments. Runners read only the JSON, which every language parses the same way without a YAML library.

The [README](../README.md#this-repository) shows the repository layout.

- YAML 1.1 parsers read a bare `off`, `on`, `yes` or `no` as a boolean, so the lint rejects a boolean anywhere but `expect` and record `fields`: quote such values.
- `conformance/build.py` writes the JSON; `conformance/build.py --check` fails in CI when a JSON file is missing or differs from its YAML, when the lint finds a boolean, or when a vector breaks the schema.
- The schema rejects unknown keys, so a typo such as `expects:` fails instead of being ignored.
- Every file in `conformance/vectors/` is a vector file; the schema sits one level up, as `conformance/schema.json`.

The schema is [`conformance/schema.json`](../conformance/schema.json) and the build script [`conformance/build.py`](../conformance/build.py). The packages live in [`packages/`](../packages/), with their manifests at the repository root.

## Examples

### Single-variable configuration in a Kubernetes manifest

Needs Fields and Patterns. A YAML literal block (`|`) keeps the line breaks for readability; sections still end with `;`.

```yaml
env:
  - name: LOG
    value: |
      @audit: info, user|content|system, forms_*|orders=notice;
      @noise: off, not found|access denied, cron|scheduler*;
      *: @noise;
      stderr|sentry: notice, {uid=1}=debug, {roles=admin}=debug;
      sentry: error, runtime!~"^Deprecated"=warning;
      file: off, @audit, runtime=error;
  - name: LOG_STDERR_BUFFER
    value: error
```

Each sink’s directives, joined for reading:

```
stderr  @noise, notice, {uid=1}=debug, {roles=admin}=debug
sentry  @noise, notice, {uid=1}=debug, {roles=admin}=debug, error, runtime!~"^Deprecated"=warning
file    @noise, off, @audit, runtime=error
```

### Per-sink override in a production overlay

Core only. `LOG_SENTRY` replaces the whole `sentry` result from `LOG`; groups defined in `LOG` stay available.

```yaml
  - name: LOG_SENTRY
    value: "error, @noise, runtime=warning"
```

### Separate variables only

Needs Patterns (`LOG_EXCLUDE`).

```bash
LOG_SINKS=stderr,sentry,file
LOG_SINKS_CLI=stderr,sentry
LOG_GROUP_AUDIT='info,user,content,system'
LOG_GROUP_NOISE='off,not found,access denied,cron'
LOG_STDERR='notice,@noise,runtime{request_uri=~"^/admin/(orders|users)/\d+/edit$"}=debug'
LOG_SENTRY='error,runtime|plugin_*=warning,@noise'
LOG_FILE='off,@audit,user{ip!~"^10\."}=notice'
LOG_EXCLUDE='^Deprecated'
```

### Vetoes and switching a sink off

Needs Patterns. Deprecations are vetoed everywhere, `runtime` session warnings stay out of stderr, and Sentry only gets timeouts and deadlocks. An overlay switches the file sink off with one extra variable.

```bash
LOG='@audit: info, user, content, system;
     *:!~"^Deprecated";
     stderr:notice, runtime~"session"=off;
     sentry:error, ~"(?i)timeout|deadlock";
     file:off, @audit'
LOG_FILE=off   # overlay
```

## Known ambiguities and open decisions

### Ambiguities to document

- A directive that should start with a channel named like a level (`error`) needs that channel to have a level (`error=info`) or a default before it (`off, error`).
- Inside quotes, `\"` is a quote and `\\` a backslash. A quoted regex that matches one literal backslash is written `"\\\\"`, or `"\x5c"`.
- In a single-variable configuration only the first top-level `:` separates keys, so `stderr:foo:bar=info` works.
- `|` inside `=~` is regex alternation; elsewhere it separates names or values. `|` in names is never a regex.
- `~` at the start of an item is a pattern item for the whole sink; directly after a target it narrows that directive. `user, ~x` and `user~x` mean different things.
- Includes are OR’d across directives: with `*: ~"a"; stderr: ~"b"`, `stderr` passes records that match `a` or `b`.
- A bare pattern ends at `=`, so `user~a=b=warning` is not one pattern; quote it.
- The `/regex` suffix runs to the end of the directive and is taken literally: it cannot contain `;` in a single-variable configuration, and a second `/` belongs to the regex.
- `{…}` tests only the record and `[{…}]` only spans, so a pasted `RUST_LOG` value behaves exactly as in Rust.
- `my_crate[request]` is a span filter, as in `RUST_LOG`, not a glob.
- Names from code (channels, spans, fields) are not Unicode-normalised: `é` as one code point and `e` followed by a combining accent are different names.
- Unlike PromQL, LogQL and Elasticsearch `NOT`, `!=` and `!~` do not match records that lack the field. Use `?f!=x` for their behaviour.
- Custom level names only work in implementations that declare them; the same directive is invalid elsewhere (`E_UNKNOWN_LEVEL`).
- The same value can mean less in an implementation with fewer profiles: field blocks, patterns and span blocks are dropped with `E_UNSUPPORTED`. By default that refuses the configuration; in Block mode, a sink that relies on a veto, pattern item or include or exclude variable it cannot honour is not built.

### Open decisions

- [ ] Allow full vetoes in group definitions in a later version? Pattern items are already allowed.
- [ ] Add a clamp form such as `@g^warning` (group levels, never more verbose than warning)?
- [ ] Nested span filters such as `[request>db]` (inside `db` inside `request`)? `>` is kept free for it, outside braces.
- [ ] Sink instances from the environment: `file--audit` as a sink of type `file` with label `audit` (variables `LOG_FILE__AUDIT`, `LOG_FILE__AUDIT_PATH`, options falling back to `LOG_FILE_PATH`)? Today several sinks of one kind are registered in code under their own names.
- [ ] An `explain(record)` next to `describe()`: for a test record, which rule set the level and which veto, if any, dropped it.
- [ ] Append form: open. A leading `+` would mean “keep what this value would replace, and add to it”: `LOG_<SINK>='+app=debug'` appends to the sink’s `LOG` sections instead of replacing them, `LOG_GROUP_<NAME>='+…'` to the group’s `@name:` sections, and `LOG='+…'` to a lower layer’s `LOG` (today an environment `LOG` silently drops the implementation defaults’ sections). `+` reaches one level down only, and anywhere else it would be `E_INVALID_ITEM`. A subtract form is not planned: appending already overrides rules and leads, and removing a veto by its text would be fragile; replacing the whole variable covers that case.
- [ ] Notation of the append modifier: open. Candidates: a plain leading `+` (nothing else can start a value with it, so it cannot be misread); `+=` followed by a space, as in shell and Make (more explicit, but `+=app=debug` without the space reads poorly); or a separate variable such as `LOG_<SINK>_APPEND` (no syntax, but it takes a name from sink options and does not work for `LOG`). Rejected: `+)` and `+]` are unbalanced on purpose, so the bracket check and editors flag them, `)` is a shell syntax error when unquoted, and `]` already ends a span block; `+/` reads as the start of the `/regex` suffix; `+|` reads as an empty name and is a shell pipe when unquoted. No general syntax for variable modifiers until a second modifier is needed.
- [ ] Per-context sections: open. A section key with a context in parentheses, `stderr(cli): debug`, would apply only in that context, so levels could differ per context; the context is not a field, so no filter can test it. Parentheses are free there: section keys are ASCII sink and group names, and keys end at the section’s first top-level `:`. Only worth adding if sink lists per context (`LOG_SINKS_<CONTEXT>`) turn out not to be enough.
- [ ] Matching the interpolated message: open, with a proposal. Patterns match the template, which someone reading a log stream does not see. Proposed: `%~` matches the formatted message where `~` matches the template (`%` as in printf’s interpolation). Pattern items `%~P` (include) and `!%~P` (veto); directive patterns `T%~P` and `T!%~P`. `!` always comes first, so `%!~` is `E_INVALID_ITEM`. In bare patterns `%~` ends the previous pattern, as `!~` does; `%` before `~` can then not end a channel name. Without a template both forms test the message. A veto on the message can be steered by values from outside the application; the operator makes that a visible choice. `%` must be written `%%` in systemd `Environment=` lines, and `%~` is special in Windows `cmd`. Another option, a superset: record properties `%message` and `%template` in field blocks, with every field operator (`{%message=~"^GET /api"}`, `{%template=Order*}`, `{%message!~P, status=500}`), and the pattern forms defined as shorthand for them: `T~P` is `T{%template=~P}`, `T%~P` is `T{%message=~P}`, and the items `~P`, `!~P`, `%~P`, `!%~P` include or veto on those properties. `%template` falls back to the message, as patterns do now. A field name that starts with `%` is always a property, so no real field name is reserved; a real field `%x` would need quoted field names. `%level` and `%channel` are left out: they already have their own syntax (`app=debug`, `!app`), and a second spelling would rank as a filtered rule and need the record. Properties in a field block need the Fields and Patterns profiles; the shorthand needs only Patterns. Extension: configurable aliases. A %name is then any alias the implementation declares in code, pointing to a field path or a built-in property, never to another alias; %message and %template are the two every implementation predefines. This makes directives portable across services that keep a value under different paths ({%status>=500}) and shortens long paths, at the cost of an indirection the directive does not show. An unknown alias is an error (E\_UNKNOWN\_ALIAS), not a missing field, so a veto never silently passes nothing. Deployment-defined aliases (LOG\_ALIAS\_\<NAME>) only if needed; a standard set based on OpenTelemetry attribute names is a separate decision. Still to decide: whether the `/regex` suffix should mean `%~`, as env\_logger matches the formatted message. Alongside, independent of `%~`: structured sinks SHOULD write the template next to the message, and the Patterns chapter should note that a pattern written from a message with its values generalised (`^Order .* paid`) matches the template too.
- [ ] Level floors that filtered rules cannot lower: open. A filtered rule such as `*{request_id=abc}=debug` can pass any channel at `debug`, and nothing keeps one channel above a level regardless. A veto with a level would do it, but `!app=info` is ambiguous: in a rule `=info` means “pass `info` and above”, while here the wanted meaning is “drop below `info`”. A range form (`!app=debug..info`, drop those levels) would be unambiguous. Today a narrower filtered rule (`app{request_id=abc}=debug`) or a veto on the records themselves covers it. Only worth adding once a real case needs it.
- [ ] Condition groups: open, probably not needed. OR across conditions is written as several rules or vetoes today. If groups come, they use nested braces with `||` inside a field block: `app{status>=500, {user=5 || role=admin}}=debug`. Braces are free there, since unquoted values cannot contain them, and `||` is free because an empty name or value is an error. Not parentheses: they are ordinary characters in values, bare patterns (`{msg=~(?i)timeout}`) and channel names, so grouping with them would break existing values.
- [ ] List-valued fields: open. Today a comparison never matches a field that holds a list, so `{roles=admin}` misses `roles: ["editor", "admin"]` without a diagnostic. Proposal, with no new syntax: a comparison on a list matches when any element matches (`=`, globs, ranges, `<` to `>=` and `=~`); `!=` and `!~` pass only when no element matches; an empty list counts as missing; one level deep only, so a list of lists or objects never matches. Until then, implementations MUST NOT match lists in their own way, so that configs stay portable.
- [ ] Keep the last good configuration: open. An implementation that caches its compiled configuration could, when the environment changes and the new configuration is refused, keep the cached one and report the diagnostics, as a fourth mode beside Throw, Block and Drop. Useful where processes are not restarted on a change, but it makes behaviour depend on what the cache holds, so it is left out until there is a need.
- [ ] Globs on quoted names: open. A quoted name is exact, so with a separator such as `/` there is no glob for `"api/ord…"`; an ancestor rule covers most cases. Proposed: shell-style concatenation, where `*` and `?` are globs only outside quotes (`"api/ord"*`). The cost is that `x"a"`, now `E_INVALID_ITEM` and a useful typo check, becomes a valid name, and whether an item is a lead, a glob or an exact name depends on where its quotes sit.
