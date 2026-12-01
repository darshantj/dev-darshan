import html
import re

import pandas as pd

from effort_estimator.buckets import points_to_bucket

MAX_POINTS = 40

# Placeholders are inserted as markers no rule can touch (the HTML-tag rule would delete a
# literal "<code>"), then swapped for the real placeholder text at the very end.
_CODE = "\x00code\x00"
_STACKTRACE = "\x00stacktrace\x00"
_URL = "\x00url\x00"
_PLACEHOLDERS = {_CODE: "<code>", _STACKTRACE: "<stacktrace>", _URL: "<url>"}

# {code}...{code}, {code:java}...{code}, {noformat}...{noformat}. Non-greedy, so two blocks
# in one description stay two blocks.
_CODE_BLOCK = re.compile(r"\{code(?::[^}]*)?\}.*?\{code\}", re.DOTALL)
_NOFORMAT_BLOCK = re.compile(r"\{noformat(?::[^}]*)?\}.*?\{noformat\}", re.DOTALL)
_STRAY_BLOCK_TAG = re.compile(r"\{(?:code|noformat)(?::[^}]*)?\}")  # an opener with no closer
# The same idea in HTML descriptions: <pre>...</pre> and <code>...</code> are code blocks too.
# Handling them here also means a real HTML <code> tag can't pass for a placeholder later.
_HTML_CODE_BLOCK = re.compile(r"<pre\b[^>]*>.*?</pre>|<code\b[^>]*>.*?</code>", re.DOTALL)

# One or more "at com.foo.Bar.method(Bar.java:42)" frames in a row, plus "... 12 more".
# The dotted name is required, so prose like "look at this(...)" is left alone. Logback adds
# "~[spring-beans-4.2.1.jar:4.2.1]" after each frame; that stays part of the run.
_STACK_FRAME = r"\bat\s+[\w$]+(?:\.[\w$<>]+)+\([^)]*\)(?:\s*~?\[[^\]]*\])?"
_STACKTRACE_RUN = re.compile(rf"{_STACK_FRAME}(?:\s*{_STACK_FRAME})*(?:\s*\.\.\.\s*\d+\s+more)?")

_HTML_WRAPPER = re.compile(r"\{html\}")
# Skips the exact placeholders, so cleaning already-cleaned text changes nothing.
_HTML_TAG = re.compile(r"<!--.*?-->|<(?!(?:code|stacktrace|url)>)/?[a-zA-Z][^<>]*>", re.DOTALL)

# Stops before trailing punctuation, so "see http://x.com." keeps its full stop.
_LINK = re.compile(r"(?:https?://|www\.)[^\s<>\[\]|\"']*[^\s<>\[\]|\"'.,;:!?)]")

_WHITESPACE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """
    The rules must run in a specific order:
        -Code blocks and {noformat} first. Their contents contain <, >, &lt; and similar characters that later rules would mangle.
        -Stack traces: runs of at com.foo.Bar(...) lines.
        -{html} wrappers and HTML tags.
        -html.unescape (&nbsp;, &gt;, ...). This runs after tag stripping. If it ran first, the text &lt;div&gt; would turn into a real <div> and then get deleted.
        -Links → <url>.
        -Collapse whitespace last, because every rule above leaves gaps.
    Apply the rules above, in order. Placeholders: <code>, <stacktrace>, <url>."""
    text = _CODE_BLOCK.sub(f" {_CODE} ", text)
    text = _NOFORMAT_BLOCK.sub(f" {_CODE} ", text)
    text = _STRAY_BLOCK_TAG.sub(" ", text)
    text = _HTML_CODE_BLOCK.sub(f" {_CODE} ", text)

    text = _STACKTRACE_RUN.sub(f" {_STACKTRACE} ", text)

    text = _HTML_WRAPPER.sub(" ", text)
    text = _HTML_TAG.sub(" ", text)

    text = html.unescape(text)

    text = _LINK.sub(_URL, text)

    text = _WHITESPACE.sub(" ", text).strip()

    for marker, placeholder in _PLACEHOLDERS.items():
        text = text.replace(marker, placeholder)
    return text


def build_text(title: str, description: str | float | None) -> str:
    """Clean title + newline + cleaned description. A missing (None/NaN) description → title only."""
    title = clean_text(title)
    if description is None or pd.isna(description):
        return title
    description = clean_text(description)
    if not description:
        return title
    return f"{title}\n{description}"


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Raw DataFrame from load_raw_data → model-ready DataFrame.
    Drop storypoint > MAX_POINTS, add `text` (build_text) and `bucket` (points_to_bucket),
    drop rows whose cleaned text is empty, drop duplicate (project, text) pairs.
    Returns columns: issuekey, project, text, storypoint, bucket.
    """
    df = df[df["storypoint"] <= MAX_POINTS].copy()
    df["text"] = [
        build_text(title, description)
        for title, description in zip(df["title"], df["description"], strict=True)
    ]
    df["bucket"] = df["storypoint"].map(points_to_bucket)
    df = df[df["text"] != ""]
    df = df.drop_duplicates(subset=["project", "text"])
    return df[["issuekey", "project", "text", "storypoint", "bucket"]].reset_index(drop=True)
