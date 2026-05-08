---
name: skill-creator-prime
description: >
  Build, QA, and ship Claude Skills end-to-end using Tim Biondollo's skill-building methodology. Use this skill whenever someone says "I want to build a skill", "create a skill", "help me make a skill", "turn this into a skill", "I need a Claude skill for X", or asks to modify, update, QA, benchmark, or package an existing skill. Pairs naturally with web-memory-graph: crawl a docs site or reference into a memory graph, then point this skill at it to author a SKILL.md grounded in that source. Guides users through a structured intake Q&A, identifies whether the skill needs static or living (Drive/repo-backed) context, enforces self-QA delivery gates, and runs the full build → test → benchmark → fix → package → deploy pipeline. When in doubt, trigger this skill — it handles everything from first idea to installed .skill file.
---

# Skill Creator Prime

A complete skill-building system. Covers the full pipeline: guided intake → architecture decision → build → self-QA enforcement → formal benchmark → package → deploy.

This is built on the Anthropic skill-creator base and extends it with three additions:
1. **Guided Intake Q&A** — structured conversation to extract everything needed before writing a single line
2. **Living Skills architecture** — detecting when a skill needs dynamic context (Drive, repo, or memory graph) instead of static files
3. **Self-QA enforcement** — ensuring delivery gates are baked into the skill itself, not applied post-hoc

**Pairs with `web-memory-graph`:** crawl a target docs site or reference into a memory graph first, then run this skill — it can ground the SKILL.md and reference files in the crawled content instead of training data.

---

## ⚡ Start Here: Guided Intake

When a user says they want to build a skill — before writing anything — run this intake sequence. Ask questions conversationally, one or two at a time. Don't dump the whole list at once. Extract answers from the conversation history first if context already exists.

### Phase 1: Core Use Case (always ask these)

1. **What problem does this skill solve?** What's the user doing manually or inconsistently right now that this skill should handle?
2. **Who is the end user?** Is this for you personally, your internal team, or external users downloading it as a lead magnet?
3. **What does the user say to trigger it?** What natural language phrases would they actually type? (This shapes the description field.)
4. **What does the skill produce?** A file (.pptx, .docx, .pdf)? A structured analysis? A conversation? A filled-out framework?

### Phase 2: Experience Design (dig into both sides)

5. **Human user experience** — How much should the skill ask vs. assume? Should it ask clarifying questions before producing output, or generate and refine? Should it feel like a guided interview, a form, or an autonomous agent?
6. **Claude experience** — What does Claude need to do well here? Does it need domain knowledge (frameworks, brand guidelines, examples)? Does it need to make judgment calls, or follow a deterministic process? Are there failure modes where Claude tends to go wrong that we need to guard against?
7. **What does a great output look like vs. a bad one?** Ask the user to describe a specific good example and a specific bad example if possible.

### Phase 3: Context Inventory (critical — don't skip)

8. **What context does Claude need that it doesn't have by default?** Examples: frameworks, brand guidelines, past examples, rubrics, pricing docs, persona descriptions, channel-specific knowledge.
9. **Where does that context live right now?** In their head? Google Docs? PDFs? Slides? A previous Claude conversation?
10. **How often does that context change?** If it changes frequently (project status, team info, evolving rubrics) → flag for Living Skills architecture. If it's stable → static files are fine.

### Phase 4: QA & Delivery Design

11. **What could go wrong in the output?** Identify the top 2-3 failure modes specific to this skill. These become the adversarial assertions in QA.
12. **Does this skill produce visual output** (slides, documents, images)? If yes → a visual inspection gate is required before delivery. Non-negotiable.
13. **Who will QA this before it ships?** Identify the contributor QA person (e.g., Carly, Jess, or the user themselves).

### Intake Summary Gate

Before proceeding to architecture and build, summarize what you've learned back to the user in a short structured block:

```
Here's what I've got before we build:

Problem: [one sentence]
End user: [internal / external]
Trigger phrases: ["phrase 1", "phrase 2"]
Output: [what it produces]
Context needed: [list]
Context stability: [static / living]
Failure modes to guard against: [list]
Visual QA required: [yes / no]
QA owner: [name or "user"]

Does this look right? Anything to add or correct before I start building?
```

Do not proceed until the user confirms or corrects this summary.

---

## 🏗️ Architecture Decision: Static vs. Living Skill

After intake, make an explicit architecture call before writing the SKILL.md.

### Static Skill (default)
Context files are bundled in the ZIP. Use when:
- Context is stable and doesn't change often
- Skill is for external users (lead magnets, public distribution)
- Context fits comfortably in reference files under 50KB each

### Living Skill (Google Drive-backed)
SKILL.md references Google Doc IDs. Context is fetched live at session open via `google_drive_fetch`. Use when:
- Context changes faster than the developer wants to re-deploy (project status, team rosters, evolving rubrics)
- Skill is internal-only (users have Google Drive connector authed in Claude.ai)
- Single source of truth in Drive is more maintainable than static files

**Living Skill pattern in SKILL.md:**
```markdown
## Step 1: Load Live Context — DO THIS FIRST, NO EXCEPTIONS

Fetch this document before responding to anything else:
Document ID: [google-doc-id]

Use google_drive_fetch with that ID. Treat its contents as the
live context for this session. Do not proceed until fetch is complete.
```

**Constraints:**
- ✅ Internal skills only — user must have Google Drive connector authed in Claude.ai settings
- ✅ Doc must be shared directly with the user's Google account (not just "anyone with link")
- ❌ Not viable for external/public skills
- ❌ Only works for native Google Docs — Sheets return empty

**How to guide the user when Living Skills is the right call:**
Tell them: "This skill's context changes often enough that we should use a Living Skill — instead of bundling files in the ZIP, the skill will fetch a Google Doc live every session. You'll maintain that doc, and every user automatically gets the latest version with no re-deploy needed. Let's identify what goes in that doc and make sure it's shared with your Google account."

---

## 🔒 Self-QA Enforcement: Non-Negotiable Rules

Before writing the SKILL.md for any skill, check these. If any apply, the enforcement mechanism must be baked in — not left to the developer's post-hoc vigilance.

### Rule 1: Visual Output → Visual Inspection Gate
If the skill produces slides, documents, or any visual output, the SKILL.md must include an explicit inspection step before delivery:

```markdown
## ⛔ DELIVERY GATE — DO NOT SKIP

Before packaging or delivering output, inspect every [slide/page/section]:
- Use the `view` tool on each output file
- Confirm no text is clipped, no layout is broken, no required content is missing
- Only proceed to delivery after ALL items have been inspected

State explicitly: "I have inspected all [N] [slides/pages] and confirmed output is clean."
```

### Rule 2: Multi-Step Output → Per-Step Tracking Table
If the skill produces N items (slides, sections, cards), include a tracking table in the delivery step:

```markdown
| Item | Generated | Inspected | Status |
|------|-----------|-----------|--------|
| Slide 1 | ☐ | ☐ | |
| Slide 2 | ☐ | ☐ | |
```

Claude must fill this out as it works. Delivery is blocked until all rows show ✅.

### Rule 3: Known Failure Modes → Baked-In Checks
Every failure mode identified in intake gets an explicit check in the skill. Don't document failure modes in the QA doc and leave them unaddressed in the skill.

Example: if `lineSpacingMultiple` causes text clipping in pptxgenjs, the skill must include:
```markdown
⚠️ lineSpacingMultiple is not accounted for in textHeight() — always reduce
estimated text height by 15% when calculating available space, or clipping will occur.
```

### Rule 4: Delivery Step is a Hard STOP
The final step of any skill that produces output must be a STOP gate, not a suggestion:

```markdown
## Step N: Deliver — ⛔ HARD STOP BEFORE THIS STEP

This step may not begin until:
- [ ] All output has been generated
- [ ] All output has been visually inspected (view tool called on each item)
- [ ] No clipping, breakage, or missing content was found

If any check fails, return to the relevant step and fix before proceeding.
```

---

## Naming Convention

Use descriptive kebab-case names. Pick something that reads like a trigger phrase — the name itself is part of the auto-routing signal.

Examples: `copy-chief`, `brief-builder`, `analyzing-trending-content`, `release-notes-writer`.

**Namespacing for shared/community skills:** if you're publishing into a plugin or org-wide marketplace where collisions are likely, prefix with a short scope tag — e.g. `archaeus-copy-chief`, `acme-brief-builder`. Skip the prefix for personal/internal use.

Why: semantic relevance helps Claude auto-trigger the right skill, and a scope prefix prevents namespace collisions when many skills live side-by-side.

---

## The Full Pipeline

Once intake is complete and architecture is decided, follow this pipeline:

```
1. Guided Intake    → Q&A session, context inventory, summary gate
2. Architecture     → Static vs. Living Skills decision
3. Build            → Write SKILL.md with self-QA gates baked in
4. Self-Test        → Developer runs the skill, inspects output manually
5. Formal QA        → Eval set, benchmark, QA evaluation doc (see QA section below)
6. Fix & Re-test    → Address all instruction-level failures
7. Package          → validate + zip via package_skill.py
8. Contributor QA   → Assigned QA person (Carly / Jess / user) signs off
9. Ship             → Deploy to Drive / Org Skills, announce in Slack
```

Steps 1–3 are new to this skill. Steps 4–9 follow the standard skill-creator loop below.

---

## Communicating with the user

Pay attention to context cues to understand how to phrase your communication. In the default case:

- "evaluation" and "benchmark" are borderline, but OK
- for "JSON" and "assertion" you want to see serious cues from the user that they know what those things are before using them without explaining them

It's OK to briefly explain terms if you're in doubt.

---

## Communicating with the user

The skill creator is liable to be used by people across a wide range of familiarity with coding jargon. If you haven't heard (and how could you, it's only very recently that it started), there's a trend now where the power of Claude is inspiring plumbers to open up their terminals, parents and grandparents to google "how to install npm". On the other hand, the bulk of users are probably fairly computer-literate.

So please pay attention to context cues to understand how to phrase your communication! In the default case, just to give you some idea:

- "evaluation" and "benchmark" are borderline, but OK
- for "JSON" and "assertion" you want to see serious cues from the user that they know what those things are before using them without explaining them

It's OK to briefly explain terms if you're in doubt, and feel free to clarify terms with a short definition if you're unsure if the user will get it.

---

## Building the Skill (Post-Intake)

> Only reach this section after completing Guided Intake and the Architecture Decision above. The user has confirmed the intake summary. You know what to build.

### Research & Context Gathering

Before writing the SKILL.md, gather any context the skill needs:

- If **Living Skill**: confirm the Google Doc ID(s) with the user, verify they're shared with the right Google account, and draft the `google_drive_fetch` instruction block for Step 1 of the skill.
- If **Static Skill**: collect reference files from the user. If they're in Google Docs, fetch them now via `google_drive_fetch` and convert to clean markdown for bundling.
- Check available MCPs — if useful for research (finding similar skills, looking up best practices), use them inline.
- Proactively ask about edge cases, success criteria, and dependencies before writing test prompts.

### Write the SKILL.md

Based on the user interview, fill in these components:

- **name**: Skill identifier
- **description**: When to trigger, what it does. This is the primary triggering mechanism - include both what the skill does AND specific contexts for when to use it. All "when to use" info goes here, not in the body. Note: currently Claude has a tendency to "undertrigger" skills -- to not use them when they'd be useful. To combat this, please make the skill descriptions a little bit "pushy". So for instance, instead of "How to build a simple fast dashboard to display internal Anthropic data.", you might write "How to build a simple fast dashboard to display internal Anthropic data. Make sure to use this skill whenever the user mentions dashboards, data visualization, internal metrics, or wants to display any kind of company data, even if they don't explicitly ask for a 'dashboard.'"
- **compatibility**: Required tools, dependencies (optional, rarely needed)
- **the rest of the skill :)**

### Skill Writing Guide

#### Anatomy of a Skill

```
skill-name/
├── SKILL.md (required)
│   ├── YAML frontmatter (name, description required)
│   └── Markdown instructions
└── Bundled Resources (optional)
    ├── scripts/    - Executable code for deterministic/repetitive tasks
    ├── references/ - Docs loaded into context as needed
    └── assets/     - Files used in output (templates, icons, fonts)
```

#### Progressive Disclosure

Skills use a three-level loading system:
1. **Metadata** (name + description) - Always in context (~100 words)
2. **SKILL.md body** - In context whenever skill triggers (<500 lines ideal)
3. **Bundled resources** - As needed (unlimited, scripts can execute without loading)

These word counts are approximate and you can feel free to go longer if needed.

**Key patterns:**
- Keep SKILL.md under 500 lines; if you're approaching this limit, add an additional layer of hierarchy along with clear pointers about where the model using the skill should go next to follow up.
- Reference files clearly from SKILL.md with guidance on when to read them
- For large reference files (>300 lines), include a table of contents

**Domain organization**: When a skill supports multiple domains/frameworks, organize by variant:
```
cloud-deploy/
├── SKILL.md (workflow + selection)
└── references/
    ├── aws.md
    ├── gcp.md
    └── azure.md
```
Claude reads only the relevant reference file.

#### Principle of Lack of Surprise

This goes without saying, but skills must not contain malware, exploit code, or any content that could compromise system security. A skill's contents should not surprise the user in their intent if described. Don't go along with requests to create misleading skills or skills designed to facilitate unauthorized access, data exfiltration, or other malicious activities. Things like a "roleplay as an XYZ" are OK though.

#### Writing Patterns

Prefer using the imperative form in instructions.

**Defining output formats** - You can do it like this:
```markdown
## Report structure
ALWAYS use this exact template:
# [Title]
## Executive summary
## Key findings
## Recommendations
```

**Examples pattern** - It's useful to include examples. You can format them like this (but if "Input" and "Output" are in the examples you might want to deviate a little):
```markdown
## Commit message format
**Example 1:**
Input: Added user authentication with JWT tokens
Output: feat(auth): implement JWT-based authentication
```

### Writing Style

Try to explain to the model why things are important in lieu of heavy-handed musty MUSTs. Use theory of mind and try to make the skill general and not super-narrow to specific examples. Start by writing a draft and then look at it with fresh eyes and improve it.

### Test Cases

After writing the skill draft, come up with 2-3 realistic test prompts — the kind of thing a real user would actually say. Share them with the user: [you don't have to use this exact language] "Here are a few test cases I'd like to try. Do these look right, or do you want to add more?" Then run them.

Save test cases to `evals/evals.json`. Don't write assertions yet — just the prompts. You'll draft assertions in the next step while the runs are in progress.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": []
    }
  ]
}
```

See `references/schemas.md` for the full schema (including the `assertions` field, which you'll add later).

## Running and evaluating test cases

This section is one continuous sequence — don't stop partway through. Do NOT use `/skill-test` or any other testing skill.

Put results in `<skill-name>-workspace/` as a sibling to the skill directory. Within the workspace, organize results by iteration (`iteration-1/`, `iteration-2/`, etc.) and within that, each test case gets a directory (`eval-0/`, `eval-1/`, etc.). Don't create all of this upfront — just create directories as you go.

### Step 1: Spawn all runs (with-skill AND baseline) in the same turn

For each test case, spawn two subagents in the same turn — one with the skill, one without. This is important: don't spawn the with-skill runs first and then come back for baselines later. Launch everything at once so it all finishes around the same time.

**With-skill run:**

```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the user cares about — e.g., "the .docx file", "the final CSV">
```

**Baseline run** (same prompt, but the baseline depends on context):
- **Creating a new skill**: no skill at all. Same prompt, no skill path, save to `without_skill/outputs/`.
- **Improving an existing skill**: the old version. Before editing, snapshot the skill (`cp -r <skill-path> <workspace>/skill-snapshot/`), then point the baseline subagent at the snapshot. Save to `old_skill/outputs/`.

Write an `eval_metadata.json` for each test case (assertions can be empty for now). Give each eval a descriptive name based on what it's testing — not just "eval-0". Use this name for the directory too. If this iteration uses new or modified eval prompts, create these files for each new eval directory — don't assume they carry over from previous iterations.

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": []
}
```

### Step 2: While runs are in progress, draft assertions

Don't just wait for the runs to finish — you can use this time productively. Draft quantitative assertions for each test case and explain them to the user. If assertions already exist in `evals/evals.json`, review them and explain what they check.

Good assertions are objectively verifiable and have descriptive names — they should read clearly in the benchmark viewer so someone glancing at the results immediately understands what each one checks. Subjective skills (writing style, design quality) are better evaluated qualitatively — don't force assertions onto things that need human judgment.

Update the `eval_metadata.json` files and `evals/evals.json` with the assertions once drafted. Also explain to the user what they'll see in the viewer — both the qualitative outputs and the quantitative benchmark.

### Step 3: As runs complete, capture timing data

When each subagent task completes, you receive a notification containing `total_tokens` and `duration_ms`. Save this data immediately to `timing.json` in the run directory:

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

This is the only opportunity to capture this data — it comes through the task notification and isn't persisted elsewhere. Process each notification as it arrives rather than trying to batch them.

### Step 4: Grade, aggregate, and launch the viewer

Once all runs are done:

1. **Grade each run** — spawn a grader subagent (or grade inline) that reads `agents/grader.md` and evaluates each assertion against the outputs. Save results to `grading.json` in each run directory. The grading.json expectations array must use the fields `text`, `passed`, and `evidence` (not `name`/`met`/`details` or other variants) — the viewer depends on these exact field names. For assertions that can be checked programmatically, write and run a script rather than eyeballing it — scripts are faster, more reliable, and can be reused across iterations.

2. **Aggregate into benchmark** — run the aggregation script from the skill-creator directory:
   ```bash
   python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>
   ```
   This produces `benchmark.json` and `benchmark.md` with pass_rate, time, and tokens for each configuration, with mean ± stddev and the delta. If generating benchmark.json manually, see `references/schemas.md` for the exact schema the viewer expects.
Put each with_skill version before its baseline counterpart.

3. **Do an analyst pass** — read the benchmark data and surface patterns the aggregate stats might hide. See `agents/analyzer.md` (the "Analyzing Benchmark Results" section) for what to look for — things like assertions that always pass regardless of skill (non-discriminating), high-variance evals (possibly flaky), and time/token tradeoffs.

4. **Launch the viewer** with both qualitative outputs and quantitative data:
   ```bash
   nohup python <skill-creator-path>/eval-viewer/generate_review.py \
     <workspace>/iteration-N \
     --skill-name "my-skill" \
     --benchmark <workspace>/iteration-N/benchmark.json \
     > /dev/null 2>&1 &
   VIEWER_PID=$!
   ```
   For iteration 2+, also pass `--previous-workspace <workspace>/iteration-<N-1>`.

   **Cowork / headless environments:** If `webbrowser.open()` is not available or the environment has no display, use `--static <output_path>` to write a standalone HTML file instead of starting a server. Feedback will be downloaded as a `feedback.json` file when the user clicks "Submit All Reviews". After download, copy `feedback.json` into the workspace directory for the next iteration to pick up.

Note: please use generate_review.py to create the viewer; there's no need to write custom HTML.

5. **Tell the user** something like: "I've opened the results in your browser. There are two tabs — 'Outputs' lets you click through each test case and leave feedback, 'Benchmark' shows the quantitative comparison. When you're done, come back here and let me know."

### What the user sees in the viewer

The "Outputs" tab shows one test case at a time:
- **Prompt**: the task that was given
- **Output**: the files the skill produced, rendered inline where possible
- **Previous Output** (iteration 2+): collapsed section showing last iteration's output
- **Formal Grades** (if grading was run): collapsed section showing assertion pass/fail
- **Feedback**: a textbox that auto-saves as they type
- **Previous Feedback** (iteration 2+): their comments from last time, shown below the textbox

The "Benchmark" tab shows the stats summary: pass rates, timing, and token usage for each configuration, with per-eval breakdowns and analyst observations.

Navigation is via prev/next buttons or arrow keys. When done, they click "Submit All Reviews" which saves all feedback to `feedback.json`.

### Step 5: Read the feedback

When the user tells you they're done, read `feedback.json`:

```json
{
  "reviews": [
    {"run_id": "eval-0-with_skill", "feedback": "the chart is missing axis labels", "timestamp": "..."},
    {"run_id": "eval-1-with_skill", "feedback": "", "timestamp": "..."},
    {"run_id": "eval-2-with_skill", "feedback": "perfect, love this", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback means the user thought it was fine. Focus your improvements on the test cases where the user had specific complaints.

Kill the viewer server when you're done with it:

```bash
kill $VIEWER_PID 2>/dev/null
```

---

## Improving the skill

This is the heart of the loop. You've run the test cases, the user has reviewed the results, and now you need to make the skill better based on their feedback.

### How to think about improvements

1. **Generalize from the feedback.** The big picture thing that's happening here is that we're trying to create skills that can be used a million times (maybe literally, maybe even more who knows) across many different prompts. Here you and the user are iterating on only a few examples over and over again because it helps move faster. The user knows these examples in and out and it's quick for them to assess new outputs. But if the skill you and the user are codeveloping works only for those examples, it's useless. Rather than put in fiddly overfitty changes, or oppressively constrictive MUSTs, if there's some stubborn issue, you might try branching out and using different metaphors, or recommending different patterns of working. It's relatively cheap to try and maybe you'll land on something great.

2. **Keep the prompt lean.** Remove things that aren't pulling their weight. Make sure to read the transcripts, not just the final outputs — if it looks like the skill is making the model waste a bunch of time doing things that are unproductive, you can try getting rid of the parts of the skill that are making it do that and seeing what happens.

3. **Explain the why.** Try hard to explain the **why** behind everything you're asking the model to do. Today's LLMs are *smart*. They have good theory of mind and when given a good harness can go beyond rote instructions and really make things happen. Even if the feedback from the user is terse or frustrated, try to actually understand the task and why the user is writing what they wrote, and what they actually wrote, and then transmit this understanding into the instructions. If you find yourself writing ALWAYS or NEVER in all caps, or using super rigid structures, that's a yellow flag — if possible, reframe and explain the reasoning so that the model understands why the thing you're asking for is important. That's a more humane, powerful, and effective approach.

4. **Look for repeated work across test cases.** Read the transcripts from the test runs and notice if the subagents all independently wrote similar helper scripts or took the same multi-step approach to something. If all 3 test cases resulted in the subagent writing a `create_docx.py` or a `build_chart.py`, that's a strong signal the skill should bundle that script. Write it once, put it in `scripts/`, and tell the skill to use it. This saves every future invocation from reinventing the wheel.

This task is pretty important (we are trying to create billions a year in economic value here!) and your thinking time is not the blocker; take your time and really mull things over. I'd suggest writing a draft revision and then looking at it anew and making improvements. Really do your best to get into the head of the user and understand what they want and need.

### The iteration loop

After improving the skill:

1. Apply your improvements to the skill
2. Rerun all test cases into a new `iteration-<N+1>/` directory, including baseline runs. If you're creating a new skill, the baseline is always `without_skill` (no skill) — that stays the same across iterations. If you're improving an existing skill, use your judgment on what makes sense as the baseline: the original version the user came in with, or the previous iteration.
3. Launch the reviewer with `--previous-workspace` pointing at the previous iteration
4. Wait for the user to review and tell you they're done
5. Read the new feedback, improve again, repeat

Keep going until:
- The user says they're happy
- The feedback is all empty (everything looks good)
- You're not making meaningful progress

---

## Advanced: Blind comparison

For situations where you want a more rigorous comparison between two versions of a skill (e.g., the user asks "is the new version actually better?"), there's a blind comparison system. Read `agents/comparator.md` and `agents/analyzer.md` for the details. The basic idea is: give two outputs to an independent agent without telling it which is which, and let it judge quality. Then analyze why the winner won.

This is optional, requires subagents, and most users won't need it. The human review loop is usually sufficient.

---

## Description Optimization

The description field in SKILL.md frontmatter is the primary mechanism that determines whether Claude invokes a skill. After creating or improving a skill, offer to optimize the description for better triggering accuracy.

### Step 1: Generate trigger eval queries

Create 20 eval queries — a mix of should-trigger and should-not-trigger. Save as JSON:

```json
[
  {"query": "the user prompt", "should_trigger": true},
  {"query": "another prompt", "should_trigger": false}
]
```

The queries must be realistic and something a Claude Code or Claude.ai user would actually type. Not abstract requests, but requests that are concrete and specific and have a good amount of detail. For instance, file paths, personal context about the user's job or situation, column names and values, company names, URLs. A little bit of backstory. Some might be in lowercase or contain abbreviations or typos or casual speech. Use a mix of different lengths, and focus on edge cases rather than making them clear-cut (the user will get a chance to sign off on them).

Bad: `"Format this data"`, `"Extract text from PDF"`, `"Create a chart"`

Good: `"ok so my boss just sent me this xlsx file (its in my downloads, called something like 'Q4 sales final FINAL v2.xlsx') and she wants me to add a column that shows the profit margin as a percentage. The revenue is in column C and costs are in column D i think"`

For the **should-trigger** queries (8-10), think about coverage. You want different phrasings of the same intent — some formal, some casual. Include cases where the user doesn't explicitly name the skill or file type but clearly needs it. Throw in some uncommon use cases and cases where this skill competes with another but should win.

For the **should-not-trigger** queries (8-10), the most valuable ones are the near-misses — queries that share keywords or concepts with the skill but actually need something different. Think adjacent domains, ambiguous phrasing where a naive keyword match would trigger but shouldn't, and cases where the query touches on something the skill does but in a context where another tool is more appropriate.

The key thing to avoid: don't make should-not-trigger queries obviously irrelevant. "Write a fibonacci function" as a negative test for a PDF skill is too easy — it doesn't test anything. The negative cases should be genuinely tricky.

### Step 2: Review with user

Present the eval set to the user for review using the HTML template:

1. Read the template from `assets/eval_review.html`
2. Replace the placeholders:
   - `__EVAL_DATA_PLACEHOLDER__` → the JSON array of eval items (no quotes around it — it's a JS variable assignment)
   - `__SKILL_NAME_PLACEHOLDER__` → the skill's name
   - `__SKILL_DESCRIPTION_PLACEHOLDER__` → the skill's current description
3. Write to a temp file (e.g., `/tmp/eval_review_<skill-name>.html`) and open it: `open /tmp/eval_review_<skill-name>.html`
4. The user can edit queries, toggle should-trigger, add/remove entries, then click "Export Eval Set"
5. The file downloads to `~/Downloads/eval_set.json` — check the Downloads folder for the most recent version in case there are multiple (e.g., `eval_set (1).json`)

This step matters — bad eval queries lead to bad descriptions.

### Step 3: Run the optimization loop

Tell the user: "This will take some time — I'll run the optimization loop in the background and check on it periodically."

Save the eval set to the workspace, then run in the background:

```bash
python -m scripts.run_loop \
  --eval-set <path-to-trigger-eval.json> \
  --skill-path <path-to-skill> \
  --model <model-id-powering-this-session> \
  --max-iterations 5 \
  --verbose
```

Use the model ID from your system prompt (the one powering the current session) so the triggering test matches what the user actually experiences.

While it runs, periodically tail the output to give the user updates on which iteration it's on and what the scores look like.

This handles the full optimization loop automatically. It splits the eval set into 60% train and 40% held-out test, evaluates the current description (running each query 3 times to get a reliable trigger rate), then calls Claude to propose improvements based on what failed. It re-evaluates each new description on both train and test, iterating up to 5 times. When it's done, it opens an HTML report in the browser showing the results per iteration and returns JSON with `best_description` — selected by test score rather than train score to avoid overfitting.

### How skill triggering works

Understanding the triggering mechanism helps design better eval queries. Skills appear in Claude's `available_skills` list with their name + description, and Claude decides whether to consult a skill based on that description. The important thing to know is that Claude only consults skills for tasks it can't easily handle on its own — simple, one-step queries like "read this PDF" may not trigger a skill even if the description matches perfectly, because Claude can handle them directly with basic tools. Complex, multi-step, or specialized queries reliably trigger skills when the description matches.

This means your eval queries should be substantive enough that Claude would actually benefit from consulting a skill. Simple queries like "read file X" are poor test cases — they won't trigger skills regardless of description quality.

### Step 4: Apply the result

Take `best_description` from the JSON output and update the skill's SKILL.md frontmatter. Show the user before/after and report the scores.

---

### Package and Present (only if `present_files` tool is available)

Check whether you have access to the `present_files` tool. If you don't, skip this step. If you do, package the skill and present the .skill file to the user:

```bash
python -m scripts.package_skill <path/to/skill-folder>
```

After packaging, direct the user to the resulting `.skill` file path so they can install it.

---

## Claude.ai-specific instructions

In Claude.ai, the core workflow is the same (draft → test → review → improve → repeat), but because Claude.ai doesn't have subagents, some mechanics change. Here's what to adapt:

**Running test cases**: No subagents means no parallel execution. For each test case, read the skill's SKILL.md, then follow its instructions to accomplish the test prompt yourself. Do them one at a time. This is less rigorous than independent subagents (you wrote the skill and you're also running it, so you have full context), but it's a useful sanity check — and the human review step compensates. Skip the baseline runs — just use the skill to complete the task as requested.

**Reviewing results**: If you can't open a browser (e.g., Claude.ai's VM has no display, or you're on a remote server), skip the browser reviewer entirely. Instead, present results directly in the conversation. For each test case, show the prompt and the output. If the output is a file the user needs to see (like a .docx or .xlsx), save it to the filesystem and tell them where it is so they can download and inspect it. Ask for feedback inline: "How does this look? Anything you'd change?"

**Benchmarking**: Skip the quantitative benchmarking — it relies on baseline comparisons which aren't meaningful without subagents. Focus on qualitative feedback from the user.

**The iteration loop**: Same as before — improve the skill, rerun the test cases, ask for feedback — just without the browser reviewer in the middle. You can still organize results into iteration directories on the filesystem if you have one.

**Description optimization**: This section requires the `claude` CLI tool (specifically `claude -p`) which is only available in Claude Code. Skip it if you're on Claude.ai.

**Blind comparison**: Requires subagents. Skip it.

**Packaging**: The `package_skill.py` script works anywhere with Python and a filesystem. On Claude.ai, you can run it and the user can download the resulting `.skill` file.

**Updating an existing skill**: The user might be asking you to update an existing skill, not create a new one. In this case:
- **Preserve the original name.** Note the skill's directory name and `name` frontmatter field -- use them unchanged. E.g., if the installed skill is `research-helper`, output `research-helper.skill` (not `research-helper-v2`).
- **Copy to a writeable location before editing.** The installed skill path may be read-only. Copy to `/tmp/skill-name/`, edit there, and package from the copy.
- **If packaging manually, stage in `/tmp/` first**, then copy to the output directory -- direct writes may fail due to permissions.

---

## Cowork-Specific Instructions

If you're in Cowork, the main things to know are:

- You have subagents, so the main workflow (spawn test cases in parallel, run baselines, grade, etc.) all works. (However, if you run into severe problems with timeouts, it's OK to run the test prompts in series rather than parallel.)
- You don't have a browser or display, so when generating the eval viewer, use `--static <output_path>` to write a standalone HTML file instead of starting a server. Then proffer a link that the user can click to open the HTML in their browser.
- For whatever reason, the Cowork setup seems to disincline Claude from generating the eval viewer after running the tests, so just to reiterate: whether you're in Cowork or in Claude Code, after running tests, you should always generate the eval viewer for the human to look at examples before revising the skill yourself and trying to make corrections, using `generate_review.py` (not writing your own boutique html code). Sorry in advance but I'm gonna go all caps here: GENERATE THE EVAL VIEWER *BEFORE* evaluating inputs yourself. You want to get them in front of the human ASAP!
- Feedback works differently: since there's no running server, the viewer's "Submit All Reviews" button will download `feedback.json` as a file. You can then read it from there (you may have to request access first).
- Packaging works — `package_skill.py` just needs Python and a filesystem.
- Description optimization (`run_loop.py` / `run_eval.py`) should work in Cowork just fine since it uses `claude -p` via subprocess, not a browser, but please save it until you've fully finished making the skill and the user agrees it's in good shape.
- **Updating an existing skill**: The user might be asking you to update an existing skill, not create a new one. Follow the update guidance in the claude.ai section above.

---

## Reference files

The agents/ directory contains instructions for specialized subagents. Read them when you need to spawn the relevant subagent.

- `agents/grader.md` — How to evaluate assertions against outputs
- `agents/comparator.md` — How to do blind A/B comparison between two outputs
- `agents/analyzer.md` — How to analyze why one version beat another

The references/ directory has additional documentation:
- `references/schemas.md` — JSON structures for evals.json, grading.json, etc.

---

Repeating the full loop one more time for emphasis:

**Tim's extended loop:**
- Run Guided Intake Q&A → confirm intake summary
- Make Static vs. Living Skills architecture decision
- Gather context (fetch Google Docs if Living, collect reference files if Static)
- Write SKILL.md with self-QA gates baked in (delivery gate, inspection table, failure mode checks)
- Run claude-with-access-to-the-skill on test prompts
- With the user, evaluate the outputs:
  - Create benchmark.json and run `eval-viewer/generate_review.py` to help the user review them
  - Run quantitative evals with adversarial assertions for every identified failure mode
- Fix all instruction-level failures — re-run failing evals only
- Package the final skill and return it to the user
- Hand off to contributor QA (Carly / Jess / user) before org-wide deploy

Please add steps to your TodoList to make sure you don't forget. If you're in Cowork, specifically put "Create evals JSON and run `eval-viewer/generate_review.py` so human can review test cases" in your TodoList.

**Core self-QA reminder:** The skill enforces the loop — not post-hoc fixes. If the skill produces visual output, the delivery gate is non-negotiable. A skill that ships with a known instruction-level failure is not ready — regardless of what the benchmark score says.

Good luck!
