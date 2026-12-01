import pandas as pd
import pytest

from effort_estimator.clean import build_text, clean_text, prepare

# (raw, cleaned): one example per rule, in the order clean_text applies them.
RULE_EXAMPLES = [
    pytest.param("run {code:java}x = 1;{code} now", "run <code> now", id="code-block"),
    pytest.param("{noformat}<html></html>{noformat} breaks", "<code> breaks", id="noformat-block"),
    pytest.param(
        "Error at com.foo.Bar.run(Bar.java:10) at com.foo.Baz.go(Baz.java:5) end",
        "Error <stacktrace> end",
        id="stack-trace",
    ),
    pytest.param("{html}<p>Hello <b>world</b></p>{html}", "Hello world", id="html-tags"),
    pytest.param("fish &amp; chips&nbsp;today", "fish & chips today", id="unescape"),
    pytest.param("see https://x.io/a?b=1 now", "see <url> now", id="url"),
    pytest.param("  a \t\n b  ", "a b", id="whitespace"),
]

# Examples that check the rules run in the right order.
ORDER_EXAMPLES = [
    pytest.param("{code}a{code} middle {code}b{code}", "<code> middle <code>", id="non-greedy"),
    pytest.param("{code}List&lt;String&gt;{code}", "<code>", id="entities-inside-code"),
]

# Cannot be idempotent: the first pass turns "&lt;b&gt;" into the text "<b>", and a second
# pass then strips that "<b>" as a real tag. Kept out of the idempotence test on purpose.
UNESCAPED_TAG_EXAMPLE = ("a &lt;b&gt; c", "a <b> c")


@pytest.mark.parametrize(("raw", "expected"), RULE_EXAMPLES)
def test_each_rule(raw, expected):
    assert clean_text(raw) == expected


def test_code_blocks_are_non_greedy():
    # Greedy matching would swallow everything from the first {code} to the last.
    assert clean_text("{code}a{code} middle {code}b{code}") == "<code> middle <code>"


def test_entities_inside_code_do_not_leak():
    # Code blocks go first, so &lt;String&gt; never becomes a "<String>" tag.
    assert clean_text("{code}List&lt;String&gt;{code}") == "<code>"


def test_unescape_runs_after_tag_stripping():
    # If unescape ran first, "<b>" would be stripped as a tag.
    raw, expected = UNESCAPED_TAG_EXAMPLE
    assert clean_text(raw) == expected


def test_html_code_elements_become_code_placeholders():
    raw = "{html}<p>For example:</p> <pre> <code>f( &lt;x&gt; );</code> </pre>{html}"
    assert clean_text(raw) == "For example: <code>"


@pytest.mark.parametrize(("raw", "expected"), RULE_EXAMPLES + ORDER_EXAMPLES)
def test_cleaning_twice_changes_nothing(raw, expected):
    once = clean_text(raw)
    assert clean_text(once) == once


@pytest.mark.parametrize("description", [None, float("nan"), ""])
def test_build_text_missing_description_gives_title_only(description):
    assert build_text("Fix login", description) == "Fix login"


def test_build_text_joins_title_and_description_with_newline():
    assert build_text("Fix login", "Button does nothing") == "Fix login\nButton does nothing"


def test_build_text_cleans_both_parts():
    assert build_text("Fix &amp; ship", "{code}x{code}") == "Fix & ship\n<code>"


def test_prepare():
    raw = pd.DataFrame(
        [
            ("A-1", "Add search", "Search by title", 5, "alpha"),
            ("A-2", "Huge epic", "Everything", 100, "alpha"),  # over MAX_POINTS
            ("A-3", "", float("nan"), 3, "alpha"),  # empty after cleaning
            ("A-4", "Add search", "Search by title", 8, "alpha"),  # duplicate of A-1
            ("B-1", "Add search", "Search by title", 2, "beta"),  # same text, other project
            ("B-2", "Fix <b>bug</b>", "{code}x{code}", 40, "beta"),  # exactly MAX_POINTS
        ],
        columns=["issuekey", "title", "description", "storypoint", "project"],
    )

    df = prepare(raw)

    assert list(df.columns) == ["issuekey", "project", "text", "storypoint", "bucket"]
    assert df["issuekey"].tolist() == ["A-1", "B-1", "B-2"]
    assert df["bucket"].tolist() == ["M", "S", "XXL"]  # 40 points is over 13, so XXL
    assert df["text"].tolist() == [
        "Add search\nSearch by title",
        "Add search\nSearch by title",
        "Fix bug\n<code>",
    ]
    assert df.index.tolist() == [0, 1, 2]
