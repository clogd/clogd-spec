# Introduction

## Overview

CLOGD (Compact Log Directives) is a framework-agnostic specification for configuring logging through environment variables: which sinks are active, and per sink a directive that sets levels per channel, with optional field and message filters. Directives support named groups, multiple names with `|`, glob channels, field filters with regexes, vetoes and pattern items. See [Background](#background) for the motivation, prior art and related standards.

**Version:** 0.1.0-draft. Implementations declare the spec version they implement.

**Conventions:** MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119. Examples are informative.

**Name:** CLOGD stands for Compact Log Directives and is pronounced like “clogged”. It is written CLOGD in documentation, package descriptions and issue titles, and `clogd` in package names; in conversation, “log directives” is fine. It is not a daemon. CLOGD is unrelated to CLEF (Serilog’s Compact Log Event Format): CLEF defines the format of log events, CLOGD defines which events reach which sink. Tagline: keep your sinks unclogged.

**In scope:** variable names, grammar, resolution, matching semantics, diagnostic codes and conformance tests.

**Out of scope (implementation-defined):** which sinks exist, the meaning of sink options, how records are produced, and how namespaced field paths map onto a logging library’s record.

**Channel:** the name of the logger a record comes from. Loggers call it a channel (Monolog), a logger name (Python, Java), a target (Rust’s `log` and `tracing`, by default the module path), a category (.NET) or a namespace (npm’s `debug`). For loggers without one, the adapter can expose an attribute as the channel, or give records a default channel (see Missing channels). A record without a channel has the default channel, or the empty channel when none is set. Some frameworks use “channel” for a log destination; in CLOGD that is a sink.

## Background

*This section is non-normative: it explains why CLOGD exists and what it is not.*

**Why.** Most applications log to several places at once: stderr, a file, a log table in their own database, an error tracker such as Sentry, a log store such as Loki. Which records go where is a deployment question, not a code question. The answer differs per stage of a DTAP street (development, testing, acceptance, production): debug output for one channel while testing, a quiet error tracker in acceptance, only warnings and up in production. It also differs between a web request and a CLI job of the same release. Yet every logging library answers it in its own configuration format, in code, YAML, XML or JSON, so changing it usually means a code change, a new build or a new image.

**Prior art, and the gap.** Conventions exist, but only for levels and only within one ecosystem: the common `LOG_LEVEL`, Rust’s `RUST_LOG` (env\_logger and tracing’s `EnvFilter`), and npm’s `DEBUG=app:*`. Syslog’s selectors (`mail.err /var/log/mail.err`) are one of the oldest forms of log routing, but they belong to the system daemon and its fixed facilities. There is no cross-language convention for routing one application’s records to several sinks, with levels and filters per channel. CLOGD fills that gap.

**A small problem, but a tricky one.** Choosing which records reach which sink is not a large problem area, and CLOGD keeps it that way. It is tricky enough to deserve a standard, though: defaults, environment and overrides must combine predictably; several sinks, groups and contexts must not interfere; a typo must produce a diagnostic, not silence. Every library that solves this alone solves it slightly differently, and on a platform with services in several languages those differences show. A small standard with shared conformance vectors settles the rules once.

**Why environment variables.** They need no file to ship, mount or template, and every platform sets them: container orchestrators, process managers, CI pipelines, hosting panels. One build runs in every stage, and changing what a stage logs takes a restart, not a release. A single command can override them for one run (`LOG_STDERR=debug ./console import`), which makes them easy for debugging. They also read the same in every language, so operators learn one syntax for the whole platform.

**Relation to `RUST_LOG`.** The grammar is inspired by `RUST_LOG` and partly compatible with it: simple values such as `info,my_crate=debug` and module paths such as `hyper::proto=debug` mean the same, env\_logger’s `/regex` suffix is accepted, and span filters (`[request]`, `[request{user=5}]`, `[{user=5}]`) work as in tracing where the implementation knows spans. CLOGD adds sinks, level ranges, named groups, multiple names with `|`, glob channels, field filters with regexes, vetoes and pattern items.

**The twelve-factor app.** [Factor III](https://12factor.net/config) keeps configuration in the environment, so one build runs in every stage and only the variables change; CLOGD is configuration of that kind. [Factor XI](https://12factor.net/logs) treats logs as event streams: the application writes to stdout and the platform routes them. CLOGD fits that model too. With stdout as the only sink, it still sets levels per channel and filters at the source, which means less noise and lower ingest cost. Some sinks are in-process by nature, such as an error tracker’s SDK or an audit table; for those, CLOGD keeps the routing in the environment instead of in code.

**OpenTelemetry.** CLOGD complements OpenTelemetry and does not compete with it. OpenTelemetry’s [environment variables](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/) choose exporters, not routes: `OTEL_LOGS_EXPORTER` names the logs exporter (`otlp`, `console` or `none`), and `OTEL_LOG_LEVEL` sets the level of the SDK’s own internal logger, not of application logs. Its [declarative configuration](https://opentelemetry.io/blog/2026/stable-declarative-config/), pointed to by `OTEL_CONFIG_FILE`, configures SDK pipelines from a YAML file, without a directive language per channel. The OpenTelemetry Collector filters and routes after export, once records have left the process; CLOGD decides inside the process, before a record reaches a sink. They combine: an OTLP exporter can be one CLOGD sink, CLOGD levels are OpenTelemetry severity numbers (1–24), and the Spans profile follows OpenTelemetry’s span model.

**Lightweight by design.** Logging runs on every request and in every hot loop, so the standard must stay cheap. Configuration is parsed once, at startup. Deciding whether a record passes is a level comparison for most channels, and fields are read only when a rule asks for them. That is why the Core profile exists: channel levels, groups and contexts cover most needs, Core is small enough to implement from this spec and its vectors, and it costs nothing it does not use. The extended profiles add field, pattern and span filters, and only applications that need them pay for them.

**How it is made.** The specification comes first and is the reference. Shared conformance vectors, published as JSON, test every implementation the same way, and implementations in several languages keep the design honest.

**What CLOGD is not.** Not a log format (that is CLEF or OTLP), not a transport, not a collector, and not a daemon. It decides which records reach which sink; how a sink writes them is up to the implementation and its adapters.

## Profiles

CLOGD has four conformance profiles: Core, which every implementation has, and the **extended profiles**, every profile besides Core (now Fields, Patterns and Spans; later profiles are extended profiles too). Each has its own chapter in this spec; diagnostics, conformance vectors, examples and open decisions for all of them are in the Reference chapter.

| Profile | Requires | Adds |
| --- | --- | --- |
| Core | — | variables, sinks, sections, context, levels and level ranges, channels and globs, groups, rule selection, channel vetoes !name, error handling |
| Fields | Core | field blocks after a target (`app{uid=1}`), comparisons, `?`, field blocks in vetoes `!{…}` |
| Patterns | Core | pattern items `~P` and `!~P`, directive patterns, the `/regex` suffix, include and exclude variables |
| Spans | Fields | span blocks (`[name]`, `[name{…}]`, `[{…}]`) in rules and vetoes |

- An implementation MUST implement Core and declares which extended profiles it implements. Adapters for loggers without spans need not offer Spans.
- The grammar is the same for every profile: every implementation parses the full grammar, so a value never parses differently between implementations; it can only mean less.
- An item, block or variable that needs a profile the implementation lacks is reported as `E_UNSUPPORTED`. Like every error, it refuses the configuration by default (see What errors do in the Reference chapter). Where errors are dropped instead, a dropped rule can make a sink log more or less than intended; a rule only shifts verbosity, so the sink is still built.
- A veto, a pattern item or an include or exclude variable that the implementation cannot honour exists to keep records out, often for privacy or cost. In Block mode, the sink it belongs to is not built (`E_UNSUPPORTED`); other sinks are unaffected. A global include or exclude variable therefore stops every sink.
- Conformance is per profile: an implementation conforms to a profile when it passes the vectors labelled with that profile and with the profiles it requires (see Conformance in the Reference chapter).
