# act-tutor
## HELM help rules (Allie, Nov 27 2026) — every change to SAT HELM must keep these
- **Desmos first, always (Allie, Dec 3):** Patrick does NO math problems by hand. Every math question's help leads with the fastest Desmos method (Show me how opens with the audited Desmos setup from `desmos_setups`; the by-hand steps stay folded below). No "Fastest way · by hand" boxes and no "N/A - Faster by Hand" audit status: even a one-step calculation is typed into Desmos.
- "Show me how" is the simplest test-day method, **never more than 4 steps** (sat.html `fewSteps` enforces it; shortcut versions: `mirrorSteps`, `expSteps`, `zeroSteps`, `halfSteps`).
- Never tell Patrick that Desmos "can't" do a question. Say how to use Desmos for it.
- Every Desmos line is explained, and the Desmos help must end on the answer, not an in-between number.
- Never repeat a question he has already seen; a missed question is replaced by a new one of the same kind.
- Refresh must reopen the exact question he was on (plan days, drills, Keep drilling).
- Practice has no overall clock, only a per-question timer that counts UP and shows time used / time allowed, e.g. "0:42 / 1:35" (Allie, Dec 1). Allowed: Math Easy 1:00, Medium 1:35, Hard 2:00; R&W punctuation/grammar/transitions/notes 0:45, Words in context 1:00, reading questions 1:30 (fits the real Module 1 with ~3 min to re-check). Amber in the last 15 s, red with "guess and move on" when over.
- Module 1 days (Allie, Dec 1): plan.json `m1` adds a Reading & Writing Module 1 run (27) and a Math Module 1 run (22) with the real Module 1 topic and difficulty mix (sat.html `M1`), unseen official questions first; `em` = drills Easy/Medium only (retired Dec 3); `even` = drills in his real Module 1 mix, about 40% Easy / 40% Medium / 20% Hard (Allie, Dec 3 — the default for every remaining day; a started day swaps only the drill questions he hasn't reached); `no_redo` = no redo block. The planner keeps these (KEEP list).
- Blueprint misses come back as look-alikes (new numbers, same kind) listed in a plan day's `fix`; unanswered ones roll to the next day (Allie, Nov 29).

## HELM data rules (Allie, Dec 1 2026) — every stat on HELM, the daily email and any report must follow these
- **All data, every time.** Every stat combines HELM and Blueprint unless a column is explicitly labeled as one source. Status ("Strong / Getting there / Needs work") uses ALL data (HELM + Blueprint).
- **Every answered question is counted once.** "Questions answered" counts every question he answered, help or not. Accuracy = right on the first try with no help ÷ questions answered that way (the SAT rule); questions answered with help are shown as their own count, never silently dropped.
- **Blueprint counted exactly once.** Itemized Blueprint questions are dated records (skill, difficulty, module); a day's summary row only holds what was not itemized; undated skill totals only hold history from before itemizing.
- **Same time window for every column.** HELM and Blueprint columns in a table cover the same date range.
- **Today's plan = the actual questions.** "Today's set" counts the real planned questions (targeted look-alikes, marked-for-review, redo look-alikes and the blocks), never just the block sizes.
- **Official vs. third-party kept apart.** College Board scores and Blueprint practice-test scores are separate rows; Blueprint scores are converted to real-SAT terms with his own PT 1 → Nov 7 match.
- **Audit before publishing a stat change** with Allie's Data Audit prompt: row-count reconciliation (answers table vs. what the page shows), hidden filters/edge cases, denominators, and that every question has a skill (no uncategorized bucket).

