# Core

Profile: **Core**, required of every implementation. This chapter defines the variables, the grammar every profile shares, how values resolve, and what levels, channels and rules mean. The Introduction chapter has the overview, the conventions and the list of profiles.

## Variables

All variables share a prefix. The default prefix is `LOG_`; implementations MAY make it configurable. In this spec the single variable is called `LOG`: the prefix without its trailing `_`.

| Variable | Format | Example |
| --- | --- | --- |
| `LOG` | Single-variable configuration: sections `keys:directive` separated by `;` | `stderr: notice, @noise=warning; sentry: error; file: off, @audit` |
| `LOG_CONTEXT` | Sets the context (optional) | `worker` |
| `LOG_SINKS` | Comma-separated active sinks | `stderr,file,sentry` |
| `LOG_SINKS_<CONTEXT>` | Active sinks in one context; replaces `LOG_SINKS` there | `LOG_SINKS_CLI=stderr,sentry` |
| `LOG_LEVEL` | Base level for every sink; a single level name | `warning` |
| `LOG_<SINK>` | Directive for one sink; replaces everything else for that sink. `off` switches the sink off entirely | `LOG_STDERR='info,cron=off'`, `LOG_SENTRY=off` |
| `LOG_GROUP_<NAME>` | Group definition, same grammar as a directive | `LOG_GROUP_AUDIT='info,user,content,system'` |
| `LOG_EXCLUDE[_<NAME>]` | Global message pattern; each one is a veto on the `template` | `LOG_EXCLUDE_DEPRECATIONS='^Deprecated'` |
| `LOG_INCLUDE[_<NAME>]` | Global message pattern; a record must match one of them | `LOG_INCLUDE_ERRORS='(?i)error'` |
| `LOG_<SINK>_EXCLUDE[_<NAME>]`, `_INCLUDE[_<NAME>]` | The same, for one sink | `LOG_SENTRY_INCLUDE_TIMEOUTS='(?i)timeout'` |
| `LOG_<SINK>_<OPTION>` | Sink option; read only for options the sink declares, value implementation-defined | `LOG_STDERR_FORMAT=json` |

Sinks are identifiers. Which sinks exist, which options each one declares, and what those options mean is implementation-defined; this spec only defines how option variables are named and read. `<SINK>` and `<NAME>` map to variable names as described under Lexical rules.

### Variable discovery

Implementations MUST read the configuration once, at configuration time, by looking up names, not by interpreting every variable under the prefix. Names are compared in uppercase. Implementation defaults and overrides go through the same steps as a map; precedence (overrides > environment > defaults) is applied per name.

1. Fixed names: `LOG`, `LOG_LEVEL`, `LOG_CONTEXT`, `LOG_SINKS` and, when a context is set, `LOG_SINKS_<CONTEXT>`.
2. For each active sink: `LOG_<SINK>`, and `LOG_<SINK>_<OPTION>` for each option the sink declares.
3. For each group referenced as `@name`, also inside other groups: `LOG_GROUP_<NAME>`.
4. Pattern variables, the only names found by prefix: `LOG_EXCLUDE`, `LOG_INCLUDE` and every name starting with `LOG_EXCLUDE_` or `LOG_INCLUDE_`; for each active sink, `LOG_<SINK>_EXCLUDE`, `LOG_<SINK>_INCLUDE` and every name starting with `LOG_<SINK>_EXCLUDE_` or `LOG_<SINK>_INCLUDE_`.

No other variable under the prefix is read. Variables that belong to other tools, such as Laravel’s `LOG_CHANNEL` or Spring’s `LOG_PATH`, need no configuration and cause no diagnostics, and neither does an option the sink does not declare.

Because the fixed names and pattern prefixes come first, `sinks`, `context`, `level`, `group`, `include`, `exclude` and `clogd` cannot be sink names, and neither can names starting with `include_` or `exclude_` (`E_RESERVED_SINK`): `LOG_LEVEL` would otherwise be both the base level and the directive of a sink `level`. Sink options cannot be named `INCLUDE` or `EXCLUDE`, or start with `INCLUDE_` or `EXCLUDE_`. `clogd` stays reserved for meta settings under `LOG_CLOGD_` in a later version.

**Linting.** A variable under the prefix that nothing reads may be a typo (`LOG_STDER`). Implementations MAY offer an opt-in check that reports such variables as `W_UNKNOWN_VARIABLE`, with an ignore list for names that belong to other tools; the `clogd check` command-line tool is the intended place. The same check reports patterns outside the RE2-compatible subset as `W_NONPORTABLE_REGEX` when the native dialect is in use. Normal configuration MUST NOT report either.

### Context

The context is an optional identifier for how the process runs, fixed for the life of the process. Implementations MUST NOT infer it themselves. An integration MAY set it from its framework, and `LOG_CONTEXT` overrides both. When neither sets it, the process has no context.

| Context | Meaning | Set by, for example |
| --- | --- | --- |
| `web` | Handles requests | a framework integration for web requests; a server passing it at startup |
| `cli` | Runs from a command line | a framework integration for console commands; a command-line entry point |

- `web` and `cli` are canonical. Applications and integrations MAY use others (`worker`, `cron`, `test`).
- `LOG_CONTEXT` sets the context and overrides an integration. Use it when the same image runs in several roles, such as a queue worker that should be treated as `worker`.
- The context selects `LOG_SINKS_<CONTEXT>` (see Active sinks). It is not a field of the record: to keep a sink out of one context, leave it out of that context’s list, as in `LOG_SINKS_CLI=stderr`.
- With no context, no `LOG_SINKS_<CONTEXT>` variable is used. Discovery still recognises them, so they never become sink names, and they cause no diagnostic: the same environment may be shared with processes that do set a context.

### Missing channels

Some loggers have no channels, only attributes (Go’s `log/slog`). Their adapters can expose one attribute as the channel, or give records a default channel.

- The attribute is named `channel` by default. Implementations SHOULD let the application configure that name in code. It is not a variable: the name is part of how the code logs, and changing it per deployment would turn every channel rule into a rule for the empty channel.
- One name only, with no fallback list.
- Where the attribute is read is up to the adapter, within the two checks. An attribute bound to the logger is known when `mayAllow` runs, so `mayAllow` can use it. An attribute set per call is not, so `mayAllow` can then only refuse what no channel would pass.
- Implementations MAY let the application set a default channel in code, such as `app`. It applies only to a record without a channel and never replaces one. Like the attribute name, it is not a variable.
- A record without a channel has the default channel, or the empty channel when none is set. The empty channel is a channel like any other: the lead applies to it and `*` matches it, but no name does, and it cannot be written as one (`""` is `E_INVALID_ITEM`).

## Grammar

The grammar is maintained in [grammar.ebnf](grammar.ebnf), in ISO/IEC 14977 EBNF. The tables below explain it; where they differ, the grammar wins. Sink option values are implementation-defined and sit outside the grammar.

Separators, from loosest to tightest binding:

| Separator | Splits | Where |
| --- | --- | --- |
| `;` | sections | `LOG` only; always required between sections |
| `:` | keys from directive | first top-level occurrence in a section; required (see Colons) |
| `,` | items, filters |  |
| `=` | target from level | last top-level occurrence |
| `\|` | multiple keys, names or values |  |
| `!` (leading) | veto before a channel name, `[` or `{`; absence before a field | start of an item or filter |
| `~` / `!~` | pattern (regex on template) | start of an item: for the whole sink; after a target: for that directive |
| `/` | Rust regex suffix | first top-level occurrence; runs to the end of the directive |
| `..` | level range: min from max | inside a level: a lead, after `=`, a group default |

Inside `[]`, `{}` and `""` the outer separators don't count. Whitespace around every token is trimmed. A target is its names, then an optional span block `[…]`, then an optional field block `{…}`; parsers find each block by scanning back from the end of the target, bracket- and quote-aware. `[`, `]`, `{` and `}` have no other meaning: globs have no character classes, so channel names never contain them.

**Colons.** In `LOG`, the first top-level `:` of a section ends its key, and every section MUST have one (`E_SECTION_NO_KEY`). Sink and group names cannot contain a `:`, so the key always ends there. Every later `:` is part of a name: `hyper::proto=debug` and `app:db=info` are channel rules, in `LOG` and in `LOG_<SINK>` alike. One exception catches a forgotten `;`: a top-level `:` followed by whitespace or by the end of an item is `E_MISSING_SEPARATOR`, as in `stderr: info, file: error`, and the item is dropped. A `:` inside quotes, brackets or braces is never a separator.

**Quoted channel names.** A channel name MAY be quoted, `"legacy/import, v2"=debug`, to hold any character, with the escapes of quoted text. A quoted name is an exact name, never a glob: `"a*"` matches only the channel `a*`. The quotes cover the whole name (`x"a"` is `E_INVALID_ITEM`), and `""` is `E_INVALID_ITEM`. A quoted first item is not a lead: `"app:db"` alone is a channel at all levels.

### Lexical rules

| Item | Rule |
| --- | --- |
| Encoding | UTF-8; matching works on Unicode code points |
| Channels, span names, field names, field values | UTF-8, case-sensitive, compared per code point without Unicode normalisation |
| Sink, group, context and level names | ASCII: letters and digits, starting with a letter, with single `-` or `_` between them (not at the end, never two in a row); otherwise `E_INVALID_NAME`. Compared case-insensitively, with `-` and `_` the same: `my-sink`, `my_sink` and `MY-SINK` are one sink |
| Variable names | Compared in uppercase. `<SINK>` and `<NAME>` in upper snake case: letters uppercased, `-` becomes `_` (`my-sink` → `LOG_MY_SINK`) |
| Reserved sink names | `sinks`, `context`, `level`, `group`, `include`, `exclude`, `clogd` |
| Empty variables | An empty value counts as unset, except for pattern variables (`INCLUDE`/`EXCLUDE`, named or not): there an empty value disables the pattern and overrides defaults |
| Lead | The first item of a directive; a single bare word there is always a default level, never a channel. Every other bare item is a channel |
| Directives | The lead rule applies per directive: each section, each variable value. Sinks and groups have a list of directives; their parsed item lists are concatenated, never raw strings |
| Leading `!` | Starts a veto: before channel names, `[` or `{`. Names never start with `!` |
| Quoted text | `\"` is a quote and `\\` a backslash; any other backslash is kept as written, so a regex’s `\.` needs no doubling |
| Leading `~` | Reserved for pattern items. Unquoted names never start with `~` and never contain `/` |
| Bare patterns | End at whitespace or at any of `~ / : = , ; \| [ ] { } "`; a pattern with any of these is quoted |

### Layout

Values may span several lines, so the same syntax works in a file, a YAML literal block or a multi-line variable. Line breaks are only whitespace: joining a value onto one line keeps its meaning, as long as it has no comments.

1. Sections are always separated by `;`. Empty sections and a trailing `;` are allowed.
2. A line break counts as whitespace; indentation and line layout have no meaning.
3. A line whose first non-whitespace character is `#` is a comment. Anywhere else outside quotes, `#` is reserved and gives `E_INVALID_ITEM`: a channel name, field value or span name with `#` is quoted (`"app#1"`, `{color="#fff"}`), and a regex with `#` is a quoted pattern (`~"#\d+"`) rather than a `/regex` suffix. This keeps room for end-of-line comments in a later version.
4. Empty items are ignored, so trailing commas are allowed.
5. A forgotten comma or `;` is reported as `E_MISSING_SEPARATOR` (a line break inside a name, or a top-level `:` followed by whitespace inside a directive) instead of silently creating a channel such as `notice runtime`.

```
# Groups
@audit: info, user, content, system;
@noise: off, not found, access denied, cron;

*: @noise,
   !~"^Deprecated";

stderr:
    notice,
    {uid=1}=debug,
    {roles=admin}=debug,
    # a ":" inside quotes or brackets is not a separator
    runtime{request_uri=~"^/admin:edit"}=debug,
    ;

sentry: error, runtime|plugin_*=warning;
file: off, @audit;
```

### Glob matching

Implementations MUST implement these rules themselves rather than rely on a platform `fnmatch`:

- `*` matches any run of characters, including none.
- `?` matches exactly one character.
- `/` and `.` have no special meaning. Matching is anchored at both ends and case-sensitive.

### Regular expressions

Patterns in `=~`, `!~`, pattern items, directive patterns, the `/regex` suffix and the `INCLUDE`/`EXCLUDE` variables use the RE2-compatible subset by default, so a pattern behaves the same in every language. The subset is what RE2 and PCRE both read the same way: no lookaround, backreferences, atomic groups, possessive quantifiers, recursion or conditionals, and no class operators (`&&`, `--`, `~~` inside `[…]`) or `\<` and `\>` escapes, which some engines accept with a different meaning. A pattern outside it is `E_INVALID_REGEX`.

An implementation MAY offer a native dialect, set in code like the error mode, never by a variable. With it, the implementation does not check the subset: the language’s own engine decides, and only a pattern the engine refuses is `E_INVALID_REGEX`. A configuration that uses it may then mean something else, or nothing, in another language. Its `lint()` SHOULD still report patterns outside the subset as `W_NONPORTABLE_REGEX`. In the native dialect a backtracking engine (PCRE, V8, Python’s `re`, Java) can be slow on nested quantifiers such as `(a+)+$`; patterns come from whoever sets the environment, so this is a performance risk, not a security boundary. Vectors run in the default dialect unless they set `regex: native`.

- Patterns are written bare: no delimiters, no trailing flags. Flags go inline: `(?i)`, `(?s)`, `(?m)`.
- Matching is unanchored; write `^` and `$` where needed.
- Backreferences, lookahead, lookbehind, possessive quantifiers and atomic groups are not allowed. Implementations MUST reject them with `E_INVALID_REGEX`, even when their native engine supports them.

## Resolution

Each source replaces the previous one; nothing merges across sources. Within one `LOG` value, repeated sections for the same sink or group concatenate in order.

**A sink’s directives**, in order:

1. The base: `LOG_LEVEL` as an implicit first directive (a lone lead), else `warning`.
2. `LOG_<SINK>` when set; otherwise every `LOG` section whose keys contain the sink or `*`, one directive each, in order.

`LOG_LEVEL` holds exactly one level name, case-insensitive; anything else is `E_UNKNOWN_LEVEL` and the variable is ignored. Because the last default wins, a sink’s own lead overrides the base. A directive for every sink, with rules or vetoes, goes in a `*:` section of `LOG`.

**A group’s directives** (the first source that exists):

1. `LOG_GROUP_<NAME>`
2. Every `LOG` section whose keys contain `@name`, one directive each, in order
3. Implementation defaults

**Active sinks** are determined once, at configuration time:

1. `LOG_SINKS_<CONTEXT>` for the current context, when a context is set and that variable is set.
2. Otherwise `LOG_SINKS`, when set.
3. Otherwise every sink named in a `LOG` section (`*` names none).
4. Otherwise implementation-defined (RECOMMENDED: `stderr`).

`LOG_SINKS[_<CONTEXT>]` decides which sinks exist; `LOG` sections and `LOG_<SINK>` decide how each one filters. When `LOG_SINKS` sets the active set, a `LOG` section does not add a sink. A section with an empty directive (`sentry:`) uses the base level. A sink whose directives can pass no record (default `off` and no rule above `off`) MUST NOT be built: no client, no connection. `LOG_<SINK>=off` therefore switches a sink off completely, rules included.

```bash
# Incident: Sentry quota exhausted. Leave LOG and LOG_SINKS alone (groups as defined above).
LOG_SINKS=stderr,sentry,file
LOG='stderr:notice,@noise; sentry:error,runtime=warning; file:off,@audit'
LOG_SENTRY=off        # sentry is not built; remove the variable to restore it
```

An active sink that the implementation does not provide is skipped with `W_UNKNOWN_SINK`. It is a warning, not an error: one environment is often shared by processes that do not all provide the same sinks.

**Sources:** implementation overrides > environment > implementation defaults. Implementations MAY accept overrides and defaults from their own configuration (for example a settings file), using the same variable names without the prefix.

Concatenation works as layering: implementations join the parsed item lists of each directive, so every directive’s lead can set a default and the last default wins, and later rules win at equal specificity. A shared base section goes first, per-sink refinements after.

**From a map, and back.** An implementation MAY take the variables from a map instead of the process environment (`fromEnv(env: …)`), with the same names and rules. It SHOULD export the configuration back as variables in three configuration exports, each with prefix, from one export object (for example `config.exportEnv().effective()`). Loaded again with the same settings in code and the same defaults, each builds the same configuration:

- `effective`: the variables that took effect, exactly as written. Empty pattern variables stay; names that were unset or never read do not.
- `expanded`: one variable per thing, without `LOG` and `LOG_LEVEL`. `LOG_<SINK>` for every active sink and `LOG_GROUP_<NAME>` for every referenced group hold the list’s last lead followed by all its items in order (a `/regex` suffix becomes `~"regex"`); `LOG_SINKS` is written when `LOG` sections named the sinks; options, patterns and context stay as they are.
- `compact`: the `expanded` configuration export with sink and group directives folded into `LOG` sections, except where a default exists for that variable, because the default would replace the section again on loading. `LOG_SINKS` goes when the sections name exactly the active sinks.

These maps hold secrets as given; do not log them. Names follow each language’s casing (`export_env().effective()`, `ExportEnv().Effective()`); idiomatic aliases MAY be added.

## Semantics

### Two checks

Implementations decide in two steps, so a logger can skip a record before doing the work of handling it:

- `mayAllow(channel, level)` runs as early as the logger allows, with only the channel and the level.
- `allows(record)` runs on the record and gives the final answer.

`mayAllow` MUST NOT return false for a channel and level that `allows` could pass. A rule that looks at the record’s content, such as a field filter or a pattern, makes `mayAllow` pass and leaves the answer to `allows`. The names are informative: implementations follow their language’s naming.

### Levels

Levels are names on the OpenTelemetry SeverityNumber scale (1–24, higher is more severe). A record passes when its severity is at least the threshold. The canonical levels follow the syslog column of OpenTelemetry’s [example severity mappings](https://opentelemetry.io/docs/specs/otel/logs/data-model-appendix/) (Logs Data Model, Appendix B), so `critical` and `alert` sit in the ERROR band and `emergency`, with its alias `fatal`, starts the FATAL band. Adapters map native levels onto the scale. Numeric levels are not part of the syntax.

**Level ranges.** Wherever a directive takes a level (a lead, `target=level`, a group default) it MAY take a range `min..max` instead, both ends included: a record passes when its severity is at least `min` and below the next canonical level above `max`, so `info..warning` passes info, notice and the whole warning band (9–16). A single level keeps meaning “this and up”; `all..max` has no lower bound. The typical use splits stdout from stderr: `LOG_STDOUT=info..warning`, `LOG_STDERR=error`. Per channel, `info, app=debug..info` drops `app`’s warnings even though the default would pass them, because the most specific rule decides (see Rule selection); a range adds no weight there. `off` cannot be part of a range, and `max` MUST NOT be below `min`; both give `E_INVALID_LEVEL_RANGE` and the item is dropped. An unknown name in a range is `E_UNKNOWN_LEVEL`. `LOG_LEVEL` stays one level name.

| Canonical name (aliases) | Severity |
| --- | --- |
| `all` | 1 |
| `trace` | 1 |
| `debug` | 5 |
| `info` | 9 |
| `notice` | 10 |
| `warning` (`warn`) | 13 |
| `error` (`err`) | 17 |
| `critical` (`crit`) | 18 |
| `alert` | 19 |
| `emergency` (`emerg`, `fatal`) | 21 |
| `off` (`none`) | above every level |

Implementations MAY declare extra level names with a severity number (Java `fine` = 7, `finest` = 2). They MUST NOT redefine canonical names or aliases. Shared configurations SHOULD use canonical names only.

| Form | Level |
| --- | --- |
| lead: a single bare word | Default for this directive; MUST be a known level name or a level range, else `E_UNKNOWN_LEVEL` and dropped |
| `target=level` | That level for each name |
| bare `target` in a directive | `all` (Rust rule) |
| bare member in a group | Group default, else outer group default, else `all` |
| `@g` | Each member’s own level |
| `@g=level` | Forces that level on every member, at any depth |

Unlike a bare channel, which logs at `all`, a bare group keeps the levels its definition gives.

A target may hold multiple names: `cron|queue=debug` sets the minimum level of both channels to debug.

Rust’s `RUST_LOG=my_crate` (a single bare crate) has no direct equivalent: in CLOGD a bare lead word is a level. Write `off, my_crate` or `my_crate=all`.

### Channel hierarchy

Channels can form a hierarchy. An implementation MAY declare a separator: `.` for Python’s `logging` and Java’s loggers, `::` for Rust targets. With a separator, a rule for channel `a` also matches every channel that starts with `a` followed by the separator (`a.b`, `a.b.c`), but not `ab`. Without one, channels are flat and a rule matches its own channel only.

- The separator is fixed by the implementation or integration and passed to the core configuration in code; it is not a variable. It is one or more characters, none of them whitespace, `"`, `*` or `?`; implementations MUST refuse any other separator.
- A channel name that contains a character with syntax meaning, such as `/`, `~` or `,`, is written quoted, as any such name is. `.`, `::` and `:` need no quotes; `/`, as in Go import paths and OpenTelemetry scope names, does.
- The hierarchy applies to channel names in rules and group members, quoted or not: with separator `/`, `"api/orders"` also covers `api/orders/refund`.
- Globs match the whole channel text and never follow the hierarchy: `orders*` matches `orderservice` and `orders.payment.refund`, but `order?` does not match `orders.payment`; `order?*` does.
- Only a name, the separator and at least one more character make a descendant. `a.`, `.a` and `a..b` are ordinary names.
- Ancestors and globs rank by their literal prefix (see Rule selection): with `orders=debug, orders.pay*=error`, `orders.payment` logs from error.
- Channel vetoes match names the same way: with separator `.`, `!orders` also drops `orders.payment` (see Vetoes).
- An adapter MAY map the logger’s own separator to another one, such as `/` to `:`, so channel names need no quotes and globs work on them. The mapping is set in code, MUST be one-to-one (the new separator never occurs in the logger’s names), and applies to matching only: records keep their original channel name. Adapters that map SHOULD document it.
- `mayAllow` MUST use the same matching as `allows`.

With separator `.`, `warning, orders=debug, orders.legacy=error` logs `orders.payment` from debug, `orders.legacy.import` from error, and `orderservice` from warning. This is how `RUST_LOG` targets and Python and Java logger levels already behave.

### Rule selection

The first criterion that separates two matching rules decides:

1. A rule with conditions (field filters, span blocks or directive patterns) beats any rule without.
2. Exact channel beats any other match; a rule without a channel name comes last.
3. Among ancestors (with a hierarchy separator) and globs, a longer literal prefix beats a shorter: the characters before the first `*` or `?`, or an ancestor’s whole name. On a tie, more literal characters beat fewer (`*` and `?` don’t count), and then an ancestor beats a glob. So with `orders*=debug, *.payment=error`, `orders.payment` logs from debug.
4. More filters beats fewer: field-block filters, span blocks and their filters together. Each directive pattern counts as one filter.
5. Later definition beats earlier (after concatenation).

In short: a rule that looks at the record’s content (a field filter or a directive pattern) beats any rule that only names a channel. Within each kind, the most specific channel wins, then the most filters, then the later rule. So `*~"User"=off` drops `User` messages of `app` even with `app=debug`; `app~"User"=debug` lets them through again, and only `!~"User"` drops them without exception.

```bash
LOG_STDERR='warning, app=info, *~"User"=off, app~"User"=debug, app{uid=1}~"User"=error'
```

| Record (debug) | Winning rule | Why |
| --- | --- | --- |
| `app`, “Saved” | `app=info` | No filtered rule matches; exact channel |
| `app`, “User 5”, uid 2 | `app~"User"=debug` | Both filtered rules match; exact channel beats `*` |
| `app`, “User 5”, uid 1 | `app{uid=1}~"User"=error` | Same channel; two filters beat one |
| `runtime`, “User 5” | `*~"User"=off` | The only rule that matches |

The default applies only when no rule matches. Post-filtering follows from rule 5: `off,@audit,content=off` drops `content`, a member of `@audit`.

### Vetoes

A veto is an item `!` followed by channel names: `!runtime`, `!runtime|cron*`, `!"legacy/import"`. It drops every record of those channels from that sink, after rule selection and regardless of rule specificity. `runtime=off` only sets the rule for `runtime`, and a filtered rule such as `*{request_id=abc}=debug` can still pass a `runtime` record; `!runtime` cannot be overridden. Names match as in rules: globs, quoted names, and with a hierarchy separator the descendants too, so `!orders` also drops `orders.payment`. A group is not a channel: `!@noise` is `E_INVALID_ITEM`.

- Several vetoes act as OR: any one drops the record.
- Vetoes carry no level (`!runtime=debug` is `E_INVALID_ITEM`) and no directive pattern, and MUST NOT appear in group definitions (`E_VETO_IN_GROUP`).
- With the Fields and Spans profiles, a veto MAY add a span block and a field block after its names, or have only blocks; it then drops only the records that match all of it: `!app{uid=1}`, `![health_check]`, `![request]{status>=500}` (see the Fields chapter). With the Patterns profile, `!~P` drops records whose template matches (see the Patterns chapter).
- A veto that only names channels needs nothing but the channel. `mayAllow` MUST take it into account, and it MUST NOT make a filter need a record.

The vetoes of a sink are the union of the following; items 2 to 4 exist only with the Patterns profile:

1. every veto in the sink’s directives (its own and `*` sections in `LOG`, or `LOG_<SINK>`);
2. one veto per exclude variable, dropping records whose template matches its pattern: `LOG_EXCLUDE`, every `LOG_EXCLUDE_<NAME>`, `LOG_<SINK>_EXCLUDE` and every `LOG_<SINK>_EXCLUDE_<NAME>`;
3. per scope (global, and this sink) one veto over all include variables of that scope, dropping records whose template matches none of them: a record must match at least one include of each scope that has includes;
4. the pattern items in those directives, including those that referenced groups add: each `!~P` is a veto, while every `~P` joins this sink’s include veto from the previous item.

`LOG_<SINK>` replaces the sink’s directive including its vetoes from `LOG`; the include and exclude variables always add to the result.

|  | Rule `runtime=off` | Veto `!runtime` |
| --- | --- | --- |
| Overridden by a more specific rule | yes | no |
| Can set a level | yes | no |
| Allowed in groups | yes | no |

### Error handling

- A configuration is checked when it is loaded. An error refuses it by default (see What errors do); a process that is already running keeps the configuration it has, so a bad value never stops logging that works.
- When errors drop instead of refusing (Block or Drop mode), an invalid item, block or filter drops that item. A broken filter never widens a rule.
- Invalid sections, unknown groups and recursive groups are skipped.
- Every problem MUST be reported as a diagnostic (see Diagnostics in the Reference chapter). Implementations SHOULD also expose each sink’s and each group’s directives.
