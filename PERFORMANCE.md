# Performance

Measured on 2026-12-25 with `python scripts/benchmark_perf.py`.

## Test environment

This measurement was **not** taken on the target desktop PC.

| Item | Value |
| --- | --- |
| Target hardware (not used for this run) | AMD Ryzen 5 2600, 16 GB DDR4, AMD Radeon RX 580 8 GB, Windows 11 |
| Actual environment | Cloud Linux VM, Intel Xeon Processor, 4 vCPU, 15 GiB RAM, KVM |
| Python | 3.12.3 |
| App version | 3.0.0-beta.1 |
| GPU used | None. Cloud AI inference does not require a GPU. |

## Measured results

| Metric | Result |
| --- | --- |
| Backend startup to `/api/health` | 1303.0 ms |
| Backend RSS after startup | 122.14 MB (125072 KB) |
| Idle CPU over a 2 second sample | 0.5% |
| Frontend production bundle | 1,464,344 bytes across 4 files |

Health payload during the run: `status=ok`, `version=3.0.0-beta.1`, `demo_mode=true`.

## Notes

- Numbers above are from this Linux VM, not from the Ryzen 5 2600 / Windows 11 target machine.
- The frontend production build still emits a JavaScript chunk larger than 500 kB.
- Re-run `python scripts/benchmark_perf.py` after `frontend` production build to refresh these figures.
