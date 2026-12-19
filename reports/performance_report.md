# Performance Report

- Iterations per benchmark: 200

| Benchmark | N | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- |
| sqlite query | 200 | 0.799 | 0.75 | 1.084 | 1.165 | 1.182 |
| mcp tool call (in-process) | 200 | 0.86 | 0.819 | 1.089 | 1.321 | 2.337 |
| wrapper call | 200 | 0.0 | 0.0 | 0.0 | 0.0 | 0.001 |
| github tool (mocked) | 200 | 0.234 | 0.146 | 0.19 | 0.387 | 16.628 |
