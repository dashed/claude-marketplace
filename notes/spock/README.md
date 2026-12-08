# spock

Notes on the spock skill (`plugins/spock/`).

| Note | What |
|---|---|
| [`diagrams/`](diagrams/README.md) | How to draw a Mermaid statechart of a `.spock` spec: six approaches (an existing trace renderer, paths mode, a state-graph export, TLA+ twins, a static translator, and spock probes) prototyped and measured on five benchmarks from 34 to 185,369 states. The full-chart approaches agree exactly; the answer is a graph export upstream, with probes until then. |
| [`trace_to_mermaid/`](trace_to_mermaid/README.md) | Four fixes to `trace_to_mermaid.py` (lassos, `unchecked`, `--diff-only` map entries, colons), with a spock model of the `--diff-only` rule and real spock reports as test fixtures. |
