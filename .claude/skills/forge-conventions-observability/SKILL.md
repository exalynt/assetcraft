---
name: forge-conventions-observability
description: How to add traces, logs, and metrics with OpenTelemetry in any language or framework - setup, span kinds and database spans, structured logs and their messages, log levels, naming domain metrics and their attributes, and keeping telemetry from ever breaking the app. Use when adding, changing, or reviewing logging, tracing, metrics, or telemetry setup in code. Not needed for work that touches no code.
paths:
  - "**/*.{go,ts,tsx,js,jsx,mjs,cjs,py,rb,java,kt,rs,php,cs,swift}"
---

# Observability

How to add traces, logs, and metrics, in any language or framework. How much
to add is what the capability's level expects: `docqet rubric` when the
repository has Docqet (see forge's `AGENTS.md`, "Where intention lives"). This
skill is how. Whatever is added follows it.

## OpenTelemetry is the standard

- Traces, metrics, and logs use the OpenTelemetry (OTel) API and SDK for the
  language, exported over OTLP. No vendor SDKs or agents in application code;
  where telemetry goes is configuration, not code.
- A browser app is the exception: it may use a vendor's SDK, such as Grafana
  Faro or Sentry, behind a boundary. One module sets it up and is the only one
  that imports it, and the rest of the app calls that module's own functions,
  such as `reportError` (see the `forge-conventions-standards` skill's
  [layers.md](../forge-conventions-standards/references/layers.md)). The rest
  of this skill still applies to what it sends.
- Configure it with OTel's standard environment variables
  (`OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT`,
  `OTEL_RESOURCE_ATTRIBUTES`) and set `service.name`, `service.version`, and
  `deployment.environment.name` on the resource. With no endpoint set, export
  nothing or write to the console, so local setup needs nothing extra.
- Use OTel's instrumentation libraries for the framework, HTTP clients,
  database drivers, and queues instead of hand-writing spans and metrics for
  them. Hand-write only what they can't know: the domain.
- Name attributes by OTel's semantic conventions (`http.route`,
  `db.system.name`, `messaging.system`). Domain attributes get a domain
  namespace that can't collide with them, such as `auth.method` or
  `payment.provider`.
- Propagate context with W3C Trace Context: across HTTP calls, into queued
  messages and job payloads, and through the code (Go's `ctx`, for example).

## Telemetry never breaks the app

Collecting or exporting telemetry must never cause an error, a failed request
or job, or noticeable slowness in the application.

- Export asynchronously, in the background: OTel's batch span and log
  processors, and a periodic metric reader. Never export inline with the work
  being measured.
- Keep export timeouts short, a few seconds, and queues bounded. When the
  queue is full or the backend is down, drop telemetry rather than block or
  retry indefinitely.
- The app starts and runs without a reachable collector. If the SDK fails to
  set up, log a warning at startup and run without telemetry.
- Still make telemetry problems visible. Write setup and export errors to the
  console (stderr) at Warn, directly rather than through the OTel log bridge,
  so they show up even when export is what's failing. They're never returned
  from a request or job.
- On shutdown, flush pending telemetry with a short timeout, and don't let a
  failed flush hold up or fail the shutdown.

## Traces

Every unit of work someone might need to investigate gets a span, with the kind
that matches its role:

- **SERVER**: each inbound request (HTTP, gRPC), usually from the framework's
  instrumentation. Named `{method} {route}` with the route template
  (`GET /appointments/{id}`), never the raw path.
- **CLIENT**: each outbound call, such as an HTTP API, the database, or a
  third-party SDK.
- **PRODUCER**: enqueuing a job or publishing a message. The trace context goes
  in the message's metadata.
- **CONSUMER**: processing that job or message, continuing the producer's
  trace, as a child, or as a link when one run handles many messages.
- **INTERNAL**: meaningful in-process work worth timing on its own, such as a
  service operation or a step of a long job. Not every function.

Long-running and scheduled jobs that no request started get a root span per
run, with child spans for each meaningful step or batch, not each item.

Every database query gets its own CLIENT span, whatever the database: SQL,
document, key-value, or search. The span's duration is the query's time, and
it carries:

- `db.query.text`: the query with every value replaced by a placeholder
  (`SELECT * FROM appointments WHERE id = $1`), never the values themselves.
- `db.system.name`, `db.operation.name`, and `db.collection.name` (the table
  or collection).
- A name of `{operation} {table}`, such as `SELECT appointments`.

Use the driver's OTel instrumentation when it records these. When it doesn't,
or there isn't one, wrap the driver once so every query gets a span, rather
than adding spans by hand at each call site.

Every request to an external service gets its own CLIENT span, and its name
says which service, so a trace shows who the request was waiting on without
opening each span:

- A name of `{service} {method} {path template}`, such as
  `Stripe GET /v1/customers/{id}`, with every ID in the path replaced. An HTTP
  client's instrumentation usually names its spans for the method alone, such
  as `HTTP GET`, so set the name through its formatter or hook.
- `service.peer.name`: the service, such as `stripe`, beside the attributes the
  instrumentation sets, such as `server.address` and `url.full`.

Instrument the HTTP client once, where the provider's client is built, rather
than adding spans by hand at each call site. An SDK that takes an HTTP client
gets the instrumented one.

Check the names where the traces are read, not only in the code: a collector
may rename spans from their attributes, which drops the service. Turn that off.

- Span names stay low-cardinality. IDs and other specifics go in attributes.
- On failure, record the exception and set the span's status to Error. A 4xx
  is an error on a CLIENT span but not on a SERVER span, where it's the
  caller's mistake.
- Spans may carry high-cardinality attributes such as tenant, user, or record
  IDs. Never secrets, tokens, passwords, request bodies, or personal data such
  as emails.

## Logs

- Structured key-value logs, not formatted strings, through the language's
  standard logger bridged to OTel.
- The message says what happened, in a few words that are the same every time
  it happens: `team member unassigned`, `payment capture failed`,
  `job run finished`. Everything about this particular occurrence goes in
  attributes, not the message: which records it involved (by ID), who did it,
  the reason, counts, durations, and the error. A fixed message can be
  searched and counted, and each attribute can be filtered on its own.
- Name attributes like trace attributes, with OTel's conventions where one
  fits and a domain namespace otherwise (`team.id`, `payment.provider`). The
  error goes in an `error` attribute, not appended to the message.

  ```go
  // Wrong: the details are baked into the message, so no two lines match.
  logger.InfoContext(ctx, fmt.Sprintf("unassigned member %s from team %s: %s",
      memberID, teamID, reason))
  logger.ErrorContext(ctx, "payment capture failed for "+paymentID+": "+
      err.Error())

  // Right: a fixed message, with the specifics and context as attributes.
  logger.InfoContext(ctx, "team member unassigned",
      "team.id", teamID,
      "team.member.id", memberID,
      "actor.id", actorID,
      "reason", reason,
  )
  logger.ErrorContext(ctx, "payment capture failed",
      "payment.id", paymentID,
      "payment.provider", provider,
      "payment.attempt", attempt,
      "error", err,
  )
  ```

  Other languages' structured loggers take the same shape:
  `logger.info("team member unassigned", extra={"team.id": team_id})` in
  Python, `logger.info({ "team.id": teamId }, "team member unassigned")` with
  pino.
- Every log written while handling a request or job carries `trace_id` and
  `span_id`, so it can be joined to its trace. Log with the active context
  (`logger.InfoContext(ctx, ...)` in Go) so the bridge can add them. If the
  console output doesn't include them, add them in the log handler.
- Log at the top of the stack: HTTP handlers, job runners, message consumers,
  and the program's entry point. Lower layers, such as services, repositories,
  and clients, don't log. They return errors wrapped with context, and results
  that say what happened, and the top level decides what to log and at which
  level. When a lower layer handles something itself, such as a retry or a
  fallback, it records that on its span as an event or attribute.
- Levels:
  - **Error**: an operation failed and someone may need to act, such as an
    unexpected 500 or a job that gave up. Log it once, at the top, not at
    every layer it passes through.
  - **Warn**: something unexpected that was handled, such as a request that
    only succeeded through a fallback, or a limit being approached.
  - **Info**: significant events, low-volume enough to leave on in production:
    startup and shutdown, a job run starting and finishing, important domain
    state changes.
  - **Debug**: detail for diagnosing a problem. Off in production by default.
- An expected outcome for the caller, such as failed validation, not found, or
  401/403, is not an error. Log it at Debug, or not at all.
- A read its caller canceled, such as by leaving the page, is not an error
  either, though it surfaces as one from whatever call it interrupted. Log it
  at Warn, with that error, so it never sets off an alert, and don't mark the
  request's span as an error or count it as a 5xx. These are still errors:
  - A timeout, or a call the app canceled itself.
  - A write its caller canceled, since it may have stopped partway.
- The default level is Info, configurable without a code change.
- Never log secrets, tokens, passwords, or request bodies. Identify people and
  records by ID, not by email, name, or other personal data.

## Metrics

Instrumentation libraries already cover infrastructure metrics such as request
latency, database pools, and runtime. Hand-written metrics cover two things:
business events and outcomes, such as sign-ups, payments, bookings, and members
leaving a team, and technical measurements the libraries can't know about,
such as job durations. Record each where its outcome is known, usually the
service layer, and only once.

- Pick the instrument by what's measured: a **Counter** for things that happen
  (sign-ups), a **Histogram** for distributions (payment amounts, job
  durations), an **UpDownCounter** or **Gauge** for current values (active
  sessions, queue depth).
- Count what happened in business terms, not every create, update, and
  delete. `team.member.unassigned` answers a question someone will ask;
  `team.changed`, `team.updated`, or a bare `changes` doesn't. Sometimes the
  CRUD operation is the business event, as with `account.deleted`, and then
  its name is the right one.
- Name a counter `<thing>.<action>`: what it happened to, then what happened,
  as a past-tense verb, such as `invoice.sent` or `appointment.booked`. When
  the action is on a part of the thing, add a segment for each part, as many
  as needed: `team.member.unassigned`, `order.line_item.refunded`. A field
  isn't a part, so name the action instead: `team.member.promoted`, not
  `team.member.role.changed`.
- Names are lowercase, with dots between segments and snake_case within one:
  `purchase_order.approved`, `sign_in.attempted`.
- When an action can succeed or fail, count the attempt and split it by an
  `outcome` attribute, such as `payment.attempted`, rather than one metric per
  outcome.
- Histograms and gauges measure something rather than count it, so they're
  named `<thing>.<measurement>`: `payment.amount`, `job.duration`,
  `queue.depth`.
- Put the unit in the instrument's unit (`s`, `By`, `{payment}`), not the
  name, and don't add `_total`. Record money in minor units, split by a
  `currency` attribute.
- Choose attributes by the questions the metric should answer. "How many
  sign-ins failed this week, and why?" means `sign_in.attempted` with
  `outcome`, `reason`, and `method`.
- Every attribute has a small, fixed set of values, tens rather than
  thousands, and their combinations stay small too. Good ones are `outcome`
  (`success`/`failure`), a failure reason as an enum (`invalid_password`,
  `locked`), method or provider, plan tier, currency, and region.
- Never use unbounded values as attributes: user, tenant, or organization IDs,
  emails, request or trace IDs, raw URLs or paths, error messages, free text,
  or amounts. Per-user and per-tenant questions are for traces and logs.

| Metric                   | Instrument | Unit           | Attributes                        |
| ------------------------ | ---------- | -------------- | --------------------------------- |
| `user.signed_up`         | Counter    | `{user}`       | `method`, `plan`                  |
| `sign_in.attempted`      | Counter    | `{sign_in}`    | `method`, `outcome`, `reason`     |
| `team.member.unassigned` | Counter    | `{member}`     | `role`, `reason`                  |
| `payment.attempted`      | Counter    | `{payment}`    | `provider`, `currency`, `outcome` |
| `payment.amount`         | Histogram  | `{minor_unit}` | `provider`, `currency`            |
| `job.duration`           | Histogram  | `s`            | `job` (its name), `outcome`       |
