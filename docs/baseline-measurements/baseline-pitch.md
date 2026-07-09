# FullSend Cost Optimization — Baseline & What's Next

We ran 30 real issues through the complete FullSend pipeline (Triage → Code → Review → Fix) on Opus 4.6 via Vertex AI with **zero cost optimization** to establish a clean baseline. The result: **$188.34 total, $6.28 per issue**, burning through **88.7M tokens** across 94 agent runs in 14.2 hours of wall time. Code and Review together eat 83% of the budget ($156.67), while Triage is nearly free at $0.43/run. The pipeline is reliable — 96% overall success rate — but expensive.

```
Phase      Cost           Avg/Run   Input    Output   Cache Read   Cache Create   Total
─────────  ─────────────  ────────  ───────  ───────  ───────────  ────────────   ──────
Triage     $12.81  (7%)     $0.43      461    200K       6.5M         719K         7.5M
Code       $83.58 (44%)     $2.79    8,962    337K      53.5M        1.80M        55.6M
Review     $73.09 (39%)     $2.92   21,640    328K      13.0M        1.04M        14.4M
Fix        $18.86 (10%)     $2.10      307    125K      10.6M         494K        11.3M
─────────  ─────────────  ────────  ───────  ───────  ───────────  ────────────   ──────
Total      $188.34          $2.00   31,370    989K      83.6M        4.05M        88.7M
```

**Token types:**
- **Input** — prompt tokens that were NOT in cache (freshly processed, full price)
- **Cache Read** — prompt tokens that HIT the cache (same system prompt/context seen before, billed at ~90% discount)
- **Cache Create** — prompt tokens that were written INTO the cache for the first time (one-time cost, slightly more than input)
- **Output** — tokens the model generated (most expensive, $75/MTok on Opus)

So Input + Cache Read + Cache Create = total "prompt" tokens. Output = what the model wrote back.

Cache hit ratios are already at 94.3%, so the easy wins from prompt caching are already captured; what's left on the table requires smarter optimization.

---

Code and Review cost nearly the same despite Code consuming 4x the tokens — because Code's extra volume is almost entirely **cache reads** at ~90% discount. The real cost driver is **output tokens** (billed at full $75/MTok), and both phases generate ~330K of them.

That's where costwise comes in. We're about to layer three optimization strategies on top of this baseline and measure each one independently. As we see, there are three layers we should break this whole process down: **input → process → output**

- **RTK context pruning** (strip irrelevant context before it enters the model — the code agent alone reads 1.8M cached tokens per run)
- **Costwise routing** (downgrade simple triage/review calls from Opus to Sonnet — targeting the $85.90 triage+review spend)
- **Ponytail prompt compression** (compress system prompts and context to reduce token volume across the board)

Each optimization run will use the same 30 issues, same commit, same pipeline — the only variable is what we turn on. The goal is a concrete $/issue reduction with no quality regression, measured against this baseline.

Real question is how do we measure and compare the outputs?

---

**Raw data:** I will just share with you the links of the files from the runs under my repo.
