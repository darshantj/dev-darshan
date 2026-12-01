# 01 · The dataset

> A model can only be as good as its examples. Before any neural network, we need real issues with real estimates, cleaned of noise, and split so the final score is honest.

::: tip TL;DR

- **You build:** a pipeline that turns 16 raw Jira exports into clean, model-ready [train, validation and test](./glossary#train-validation-and-test-sets) files.
- **Remember:** most ML bugs don't crash. Bad data, [leaked](./glossary#data-leakage) test examples and the wrong split all give you a _great_ score for a model that fails in real use.
- **You end up with:** `data/processed/{within,cross}/{train,val,test}.parquet`, made by one command, plus a `manifest.json` that records exactly how.

:::

## The problem

The model needs thousands of examples of "this task text → this size". Real issue trackers are messy: half the text can be pasted stack traces, links and HTML. Some story points are clearly typos (89? 94?), and every team uses its own scale.

There's a subtler problem too. With a careless split, the model is tested on issues it has effectively already seen, so the score looks great and means nothing.

## The idea

**Cleaning** is input sanitisation, like you'd do on a form before saving to a database: strip the markup, keep the meaning.

**Splitting** is dev, staging and production:

| Set            | Used for                                         | Like       |
| -------------- | ------------------------------------------------ | ---------- |
| **Train**      | the model learns from it                         | dev        |
| **Validation** | comparing models, deciding when to stop training | staging    |
| **Test**       | **one** final score, at the very end             | production |

And one rule above all: **a model estimating today's ticket can't have seen tomorrow's.** That's why we split by time, not at random.

## Key concepts

### The dataset

The standard benchmark for this task: **23,313 issues from 16 open-source projects** (Apache, Moodle, Spring, Atlassian and others), each with the story points its own team gave it. We use the public copy in the [GPT2-SP repository](https://github.com/SPGenieDEV/GPT2-SP) (MIT licence).

### [DataFrame](./glossary#dataframe)

pandas' table: an array of objects, but you work on whole columns at once. `df[df["storypoint"] > 8]` filters 23,000 rows in one operation, like the tensor operations in Module 0.

### [Data leakage](./glossary#data-leakage)

The model sees information during training that it couldn't have in real use. The score goes up; real-world performance doesn't. In this data the two traps are **related issues** (subtasks and follow-ups of the same epic) and **the team's own habits**.

### Every team has its own scale

Values like 4, 6 and 10 show up next to the usual 1, 2, 3, 5, 8, 13. Story points are relative within a team, so 5 points at Moodle isn't 5 points at Mesos. This one fact shapes the whole split.

### [Label noise](./glossary#label-noise)

Estimates are human guesses, so some labels are simply inconsistent. Cleaning can't fix that; it's a limit on how good any model can get.

### [Parquet](./glossary#parquet)

A columnar file format. Unlike CSV it keeps column types (`storypoint` stays an integer), handles newlines inside text safely, and is several times smaller and faster to load.

## What the data looks like

- **16 projects, very uneven:** `datamanagement` has 4,667 issues (20%), `jirasoftware` has 352.
- **10% of descriptions are missing.** The title alone still carries signal, so we keep those issues.
- **Story points run from 1 to 100.** 478 issues (2%) have 40 or more, with odd values like 88, 89 and 94: epics or typos, not tasks.
- **Noise:** 14% of descriptions contain links, 11% `{code}` blocks, 4% HTML tags.
- **Length:** the median issue is 328 characters, but the longest 1% are mostly pasted logs and code.

## Build it

### 1. Load every project into one table

```python
for csv_file in sorted(path.glob("*.csv")):  # sorted: same row order on every machine
    df = pd.read_csv(csv_file, usecols=RAW_COLUMNS)
    df["project"] = csv_file.stem  # "mesos.csv" → "mesos"
    dataframes.append(df)

combined_df = pd.concat(dataframes, ignore_index=True)
```

Full file: [`data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/data.py)

### 2. Clean the text, in the right order

```python
text = _CODE_BLOCK.sub(
    f" {_CODE} ", text
)  # 1. code blocks first: their contents fool later rules
text = _NOFORMAT_BLOCK.sub(f" {_CODE} ", text)
text = _STACKTRACE_RUN.sub(f" {_STACKTRACE} ", text)  # 2. runs of "at com.foo.Bar(...)"
text = _HTML_TAG.sub(" ", text)  # 3. tags
text = html.unescape(text)  # 4. &gt; → > (after tags, or "&lt;b&gt;" would be deleted)
text = _LINK.sub(_URL, text)  # 5. links
text = _WHITESPACE.sub(" ", text).strip()  # 6. tidy up last
```

Full file: [`clean.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/clean.py)

Code, stack traces and links become the placeholders `<code>`, `<stacktrace>` and `<url>`. The details are noise, but _the fact that the issue had code_ might be a hint about its size.

`prepare` then drops issues over 40 points, builds `text` as title plus description, adds the size `bucket`, and drops empty texts and duplicates: **23,313 → 22,839 issues.**

### 3. Split two ways

**`within`**: per project, sorted by issue number. The oldest 60% go to train, the next 20% to val and the newest 20% to test. _"For a team with history, how well does it estimate their next issues?"_

```python
group = group.sort_values(
    "num", kind="stable"
)  # num = issue_number("MESOS-1234") = 1234
train_end = int(n * (1 - val_frac - test_frac) + _EPS)
val_end = int(n * (1 - test_frac) + _EPS)
```

**`cross`**: whole projects held out. `moodle`, `duracloud` and `jirasoftware` for test, `mesos` and `usergrid` for validation. _"For a team it has never seen, is it better than guessing?"_

Full file: [`split.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/split.py)

| Split    |  Train |   Val |  Test |
| -------- | -----: | ----: | ----: |
| `within` | 13,696 | 4,568 | 4,575 |
| `cross`  | 18,619 | 2,161 | 2,059 |

Both splits are deterministic: no randomness, so anyone who re-runs the script gets the same files. The test projects were chosen **before** seeing any results. Picking them after would be leakage too.

### 4. One command

```bash
uv run python scripts/prepare_data.py
```

Full file: [`prepare_data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/scripts/prepare_data.py)

It writes the six Parquet files and `manifest.json` (the settings and row counts), so any result later can be traced back to the exact data that produced it.

## Check it works

**Cleaning removed the noise:**

| Noise           | Before | After |
| --------------- | -----: | ----: |
| Links           |  14.3% |  0.1% |
| `{code}` blocks |  11.1% |    0% |
| HTML tags       |   3.8% | 0.06% |

The typical issue barely changed (median 328 → 287 characters), but the long tail shrank: the 99th percentile went from 8,893 to 3,039. The long issues were long _because_ of pasted code and logs.

**The splits behave differently, as expected.** In `within`, train and test are similar, but test leans smaller (XS, S and M up 2–3 points each). That's **[drift over time](./glossary#distribution-drift)**: teams estimated smaller later on. In `cross`, XXL jumps from 5% to 14% and XS from 18% to 22%, because Moodle (median 8 points) and Duracloud (median 1) bring their own scales. The cross scores will be lower, and part of that gap has nothing to do with the text.

**Break it on purpose:** sort the issue keys as strings and run the tests. `"MESOS-10"` lands before `"MESOS-9"`, and the time-order test fails.

## Common mistakes

**Sorting issue keys as strings.** `"A-10" < "A-9"` as text. Fix: `issue_number` extracts the integer, and a test checks that 9 comes before 10.

**Off-by-one cut points.** `1 - 0.2 - 0.2` is `0.6000000000000001` in floating point, and with some values the result lands just below the whole number instead, so `int(n * frac)` comes out one short. Fix: a tiny `_EPS` nudge, with a test that 10 issues split exactly 6 / 2 / 2.

**The cleaner deleting its own placeholders.** A literal `<code>` looks like an HTML tag, so the tag rule removed it. Fix: insert markers no rule can match (`\x00code\x00`), and swap in the real placeholders at the very end.

**Greedy regex.** `\{code\}.*\{code\}` swallows everything from the first block to the last. Fix: non-greedy `.*?`, plus a test with text between two blocks.

**`numpy` coming from PyTorch's index.** With `explicit = false`, uv looked there first. Fix: make numpy a direct dependency pinned to PyPI, then check `uv.lock`.

## Test yourself

**1. Why not split the issues at random?**

::: details Answer
Related issues (subtasks, follow-ups, near-duplicates) would land in both train and test. The model gets tested on siblings of what it trained on, so the score is too high. Splitting by time matches real use: you only ever estimate newer issues.
:::

**2. What question does the `cross` split answer that `within` can't?**

::: details Answer
How the model does for a team it has never seen. In `within` every project appears in training, so the model can learn each team's own scale.
:::

**3. Why drop issues with more than 40 points?**

::: details Answer
Values like 88, 89 and 100 are epics or typos, not single tasks. Training on them teaches noise. It removed 478 issues (2%) and turned XXL into a real "very large task" class (14–40 points).
:::

**4. Why does `html.unescape` run after stripping HTML tags?**

::: details Answer
If it ran first, escaped text like `&lt;div&gt;` would become a real `<div>` and get deleted. Running it after keeps that text as text.
:::

**5. Why save `manifest.json` next to the data?**

::: details Answer
When a result looks odd in Module 7, it tells you exactly which settings and row counts produced the data. A result you can't trace back to its data can't be trusted.
:::

---

**Next:** [Module 02 · Your first estimator](./02-first-estimator)
