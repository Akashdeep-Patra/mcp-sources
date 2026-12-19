# Load Test Report

- Requests per source: 300
- Concurrency: 20

| Source | Errors | RPS | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sqlite | 0 | 3627.95 | 5.11 | 4.8 | 8.06 | 9.54 | 10.07 |
| github (mocked) | 0 | 7229.69 | 0.13 | 0.13 | 0.18 | 0.19 | 0.46 |
| notion (mocked) | 0 | 7876.32 | 0.12 | 0.12 | 0.17 | 0.18 | 0.44 |
| mixed | 0 | 4284.52 | 3.97 | 0.17 | 13.43 | 17.82 | 20.34 |
