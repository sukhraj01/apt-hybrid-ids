# Session YYYY-MM-DD-NN — <task>

**Milestone:** M_ · **Files read at start:** <list> · **Duration:** _

---

## Brief *(written before any work)*

**Task:** one sentence. If it takes two, it is two sessions.

**Exit condition:** the observable thing that is true when this session is done. Must be
checkable by someone else — "tests pass", "Table 7 reproduction emitted", not "data layer
improved".

**Out of scope:** what I will *not* touch, so scope creep is visible when it happens.

**Prior context needed:** which docs/sessions actually bear on this. If the answer is "all of
them", the task is too big.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
```

---

## What was done

- Files created/modified, with why.
- Mark each as AI-generated, AI-generated + human-edited, or human-written.

## Findings

Anything learned that changes a future decision. Failures count and are the most valuable
entries here — a dead end that is not recorded gets retried. If a [GAP] or [FLAW] from
`docs/PAPER_NOTES.md` was investigated, record what was found even if inconclusive.

## Numbers

Every benchmark from this session. **Also appended to `RESULTS.md`** — this is the narrative
copy, that is the queryable one.

## Deviations opened or changed

DEV-NN entries added or amended in `docs/DEVIATIONS.md`, with one line each.

---

## Handover *(written last, this is what the next session actually depends on)*

**State after:** what is now true that was not true before.

**Next task:** one sentence, specific enough to become the next session's brief verbatim.

**New blockers:**

**Questions opened / closed:** cross-reference `PROJECT_STATE.md` Q-numbers.

## Checklist

- [ ] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [ ] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [ ] `RESULTS.md` appended, one line per run
- [ ] `docs/ROADMAP.md` boxes ticked
- [ ] `docs/DEVIATIONS.md` updated if the paper was departed from
- [ ] Committed, message explains *why*
