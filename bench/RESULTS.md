# k6 results

Measured locally on Windows with k6 1.0.0, a single Uvicorn process and local PostgreSQL 19. Each run used a fixed VU count for 15 seconds plus completion of outstanding iterations. One iteration uploads a synthetic one-page DOCX, skips optional questions, submits the draft, and receives a scored result. The test checks the PDF page count and missing Kubernetes keyword. It includes parsing, local retrieval, PostgreSQL, scoring and PDF layout. Authentication and Groq are stubbed with no artificial latency. Quota admission is bypassed, with a database reservation still written. Browser rendering, external network latency and subsequent downloads are excluded.

| Round | VUs | Completed | p50 ms | p95 ms | Completed runs/s | Run errors |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 5 | 324 | 232 | 337.8 | 21.49 | 0% |
| Initial | 20 | 332 | 944.5 | 1,337.35 | 21.64 | 0% |
| Initial | 50 | 190 | 2,744 | 14,239 | 9.18 | 0% |
| After draft persistence changes | 5 | 348 | 210.5 | 331.25 | 22.99 | 0% |
| After draft persistence changes | 20 | 354 | 837.5 | 1,311.5 | 22.65 | 0% |
| After draft persistence changes | 50 | 362 | 2,171.5 | 2,863.8 | 22.79 | 0% |
| Revised scoring and review | 5 | 151 | 514 | 673.5 | 9.81 | 0% |
| Revised scoring and review | 20 | 289 | 979 | 1,773.4 | 18.50 | 0% |
| Revised scoring and review | 50 | 316 | 2,572.5 | 3,495 | 18.57 | 0% |

The second round stores retrieval IDs before the question step and avoids recomputing retrieval on submission. The runs are too short to attribute the variance to that change alone. Throughput flattened around 23 completions per second in round two. The long tail in round one warrants longer repeat runs with representative files before capacity planning. These figures do not estimate live Groq or hosted Supabase latency. The latest k6 summary files are included here.

The latest run includes job term normalization, contextual scoring and per-line review metadata. It had lower throughput than round two. Other development processes were active on this machine. Use dedicated hardware and sustained traffic before drawing capacity conclusions.
