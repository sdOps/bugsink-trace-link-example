# Bugsink trace link example

A small Flask shop that already reports errors to Bugsink with the Sentry SDK, and the changes it needs so that each error in Bugsink links to its trace in Grafana Tempo.
It goes with [bugsink/bugsink#649](https://github.com/bugsink/bugsink/pull/649), which adds the `TRACE_URL_TEMPLATE` setting.

Two tags mark the interesting points in the history:

1. `before-tracing`: the app reporting errors to Bugsink, without tracing.
2. `with-tracing`: the commit that adds what an existing app needs.

Run `git show with-tracing` (or `jj show with-tracing`) to see exactly what changes.

## How it fits together

The app sends errors to Bugsink, as before.
It now also sends spans to Tempo, over OTLP.
Bugsink never sees the spans.
It only knows each error's `trace_id`, and `TRACE_URL_TEMPLATE` turns that into a link to Grafana.

For the link to work, the error and the spans must carry the same `trace_id`.
That is the one part people get wrong.
The Sentry SDK puts a `trace_id` on every error even without any tracing set up, but it makes that ID up itself, so it exists nowhere else.
`OTLPIntegration` makes Sentry use OpenTelemetry's trace instead.

## The app change

```python
trace.set_tracer_provider(TracerProvider(resource=Resource.create({"service.name": "shop"})))

sentry_sdk.init(
    integrations=[
        OTLPIntegration(collector_url="http://localhost:4318/v1/traces"),
    ],
)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)
```

`OTLPIntegration` ships with sentry-sdk 3 and does two things.
It sends the app's spans to `collector_url` (Tempo here, or your OpenTelemetry Collector).
It also makes errors use the trace that OpenTelemetry has active at that moment.
`FlaskInstrumentor` starts a span for each request, so every error raised in a request belongs to that request's trace.

The `@tracer.start_as_current_span(...)` decorators on `load_cart` and `charge_card` are optional.
They only add detail to the trace.

The new packages (`uv add` put them in `pyproject.toml` and `uv.lock`) are `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http` and `opentelemetry-instrumentation-flask`.
Other frameworks have their own `opentelemetry-instrumentation-*` package.

## The Bugsink change

One setting, here in `compose.yaml`:

```
TRACE_URL_TEMPLATE: http://localhost:3010/explore?schemaVersion=1&panes={"trace":{...,"query":"{trace_id}"}],...}}
```

Bugsink replaces `{trace_id}` and leaves every other brace alone, so Grafana's JSON-in-the-URL works as is.
With Jaeger, the template is simpler: `http://localhost:16686/trace/{trace_id}`.

## Running it

You need Docker (with Compose), git and [mise](https://mise.jdx.dev).
mise installs Python and uv, and uv installs the app's packages on first run.

```
mise trust
mise install
```

Build the Bugsink image from the pull request's branch, since `TRACE_URL_TEMPLATE` is not released yet.
This clones the branch into a temporary directory and builds it as `bugsink:tracelink`; `BUGSINK_REPO` and `BUGSINK_BRANCH` override where it comes from.

```
mise run build-bugsink
```

Start Bugsink, Tempo and Grafana, and create the `shop` project:

```
mise run up
```

This writes the project's DSN to `.env`, which mise loads for the other tasks.
Bugsink keeps its database inside the container, so `mise run up` creates the project again whenever the container is recreated.

Run the app, and in another terminal hit the broken endpoint:

```
mise run app
mise run checkout
```

Then:

1. Open http://localhost:8000 and log in as `admin@example.org` / `admin`.
2. Open the `ZeroDivisionError` issue in the `shop` project and go to **Event Details**.
3. In **Key info**, click the trace ID in the `trace` row.
4. Grafana opens the trace: `GET /checkout` with `load_cart` and `charge_card`, and `charge_card` marked as the failing span.

The app sends spans in batches every few seconds, so if Grafana says the trace is not found, wait a moment and reload.

To see the "before" state, check out `before-tracing` (`git checkout before-tracing`, or `jj new before-tracing`), then `mise run down`, `mise run up` and `mise run app`, and hit `/checkout` again.
The event still has a `trace_id` under Contexts, but it is not in Tempo.

## Ports

| Port | What |
| --- | --- |
| 8000 | Bugsink |
| 3010 | Grafana (anonymous admin, no login) |
| 4318 | Tempo, OTLP over HTTP |
| 5050 | The Flask app |

If one of these is taken on your machine, change the host side of the port in `compose.yaml`.
For Grafana, also change the port in `TRACE_URL_TEMPLATE`.

## Cleaning up

```
mise run down
```

## License

MIT, see [LICENSE](LICENSE).
