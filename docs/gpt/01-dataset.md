# 01 · The dataset

> A model is only as good as its examples. Get real issues with real estimates, clean them, and split them so the final score is honest.

::: tip TL;DR

- 23,313 real issues from 16 open-source projects, each with its team's story points.
- Cleaning swaps code, stack traces and links for placeholders; 22,839 issues remain.
- Two splits: by time within each project, and by whole projects for teams the model has never seen.

:::

## 1.1 · Load and explore

**Problem:** we need thousands of "task text → size" examples, and real issue trackers are messy.

**What we did:** loaded the public story-point benchmark from the [GPT2-SP repository](https://github.com/SPGenieDEV/GPT2-SP) into one pandas table, and looked before changing anything.

**Why:** every decision in the next two lessons comes from what we found here.

**How:**

```python
df = load_raw_data(Path("data/raw"))   # 16 CSVs → one table, plus a `project` column
df["storypoint"].value_counts()        # 5, 1, 3, 2, 8 and 13 cover 86% of issues
```

**Result:**

- Projects are very uneven: one has 20% of all issues, another 1.5%.
- 10% of descriptions are missing. We keep those issues and use the title alone.
- 478 issues have 40+ points (up to 100): epics or typos, not tasks.
- **Every team has its own scale:** 5 points at Moodle isn't 5 points at Mesos.

## 1.2 · Clean the text

**Problem:** 14% of descriptions contain links, 11% code blocks and 4% HTML.

**What we did:** replaced noise with placeholders, dropped issues over 40 points, and removed empty texts and duplicates.

**Why:** the details of a stack trace are noise, but _the fact that there was one_ may hint at the size.

**How:**

```text
before: Fix login {code:java}if (x) ...{code} see https://github.com/...
after:  Fix login <code> see <url>
```

**Result:** links went from 14.3% to 0.1% and code blocks to 0%. The longest 1% of issues shrank by two-thirds. 23,313 → 22,839 issues.

## 1.3 · Split without fooling yourself

**Problem:** split at random, and the model is tested on siblings of issues it trained on, so the score looks better than it is.

**What we did:** two splits, each answering a different question:

| Split    | How                                                                      | Question                                          |
| -------- | ------------------------------------------------------------------------ | ------------------------------------------------- |
| `within` | per project, by issue number: oldest 60% train, 20% val, newest 20% test | How well does it estimate a team's _next_ issues? |
| `cross`  | whole projects held out for val and test                                 | How well does it do for a _new_ team?             |

**Why:** a team estimating today's ticket can't have seen tomorrow's. And only unseen projects can test the "every team has its own scale" problem.

**How:**

```bash
uv run python scripts/prepare_data.py   # writes data/processed/{within,cross}/{train,val,test}.parquet
```

**Result:** within has 13,696 / 4,568 / 4,575 issues; cross has 18,619 / 2,161 / 2,059. Newer issues lean smaller (drift over time), and the cross test projects bring very different scales.

## Gotchas

- Sorting `"MESOS-10"` and `"MESOS-9"` as text puts 10 first. Extract the number.
- A non-greedy regex (`.*?`) stops two code blocks from swallowing the text between them.
- Pick the test projects _before_ seeing any results. Choosing them afterwards is leakage too.

## Go deeper

Notebook: [`01_explore.ipynb`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/notebooks/01_explore.ipynb): every number on this page, with the code behind it.

Code: [`data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/data.py) · [`clean.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/clean.py) · [`split.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/split.py) · [`prepare_data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/scripts/prepare_data.py)

## Test yourself

**1. Why not split the issues at random?**

::: details Answer
Related issues would land in both train and test, so the score would be too high. Splitting by time matches real use.
:::

**2. What does the `cross` split measure that `within` can't?**

::: details Answer
How the model does for a team it has never seen, with its own story-point scale.
:::

**3. Why drop issues with more than 40 points?**

::: details Answer
Values like 89 or 100 are epics or typos, not single tasks. Training on them teaches noise.
:::

---

**Next:** [Module 02 · Your first estimator](./02-first-estimator)
