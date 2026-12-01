import json

import pytest

from mini_gpt.data import load_dolly, split_records, tinystories_files


def write_dolly(raw_dir, rows):
    path = raw_dir / "dolly" / "databricks-dolly-15k.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def test_load_dolly_puts_context_after_the_instruction(tmp_path):
    write_dolly(
        tmp_path,
        [
            {
                "instruction": " Summarise this. ",
                "context": "Cats sleep a lot.",
                "response": "Cats nap.",
                "category": "summarization",
            },
            {
                "instruction": "Name a colour",
                "context": "",
                "response": " Blue ",
                "category": "open_qa",
            },
            {"instruction": "Empty answer", "context": "", "response": "  ", "category": "open_qa"},
        ],
    )
    records = load_dolly(tmp_path)
    assert records == [
        {
            "prompt": "Summarise this.\n\nCats sleep a lot.",
            "response": "Cats nap.",
            "category": "summarization",
        },
        {"prompt": "Name a colour", "response": "Blue", "category": "open_qa"},
    ]  # the record with an empty response is dropped


def test_split_records_is_repeatable_and_complete():
    records = list(range(100))
    train, val = split_records(records, val_fraction=0.1)
    assert (train, val) == split_records(records, val_fraction=0.1)
    assert len(val) == 10 and sorted(train + val) == records


def test_split_records_rejects_bad_fraction():
    with pytest.raises(ValueError):
        split_records([1, 2, 3], val_fraction=1.5)


def test_missing_tinystories_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="run download first"):
        tinystories_files(tmp_path, "train")


def test_iter_stories_reads_parquet(tmp_path):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    folder = tmp_path / "tinystories" / "data"
    folder.mkdir(parents=True)
    pq.write_table(
        pa.table({"text": [" One. ", "", "Two."]}), folder / "train-00000-of-00002.parquet"
    )
    pq.write_table(pa.table({"text": ["Three."]}), folder / "train-00001-of-00002.parquet")

    from mini_gpt.data import iter_stories

    files = tinystories_files(tmp_path, "train")
    assert list(iter_stories(files)) == ["One.", "Two.", "Three."]
    assert list(iter_stories(files, limit=2)) == ["One.", "Two."]


def test_encode_stories_ends_each_story_with_endoftext():
    pytest.importorskip("numpy")
    from mini_gpt.bpe import END_OF_TEXT, BPETokenizer
    from mini_gpt.data import encode_stories

    tok = BPETokenizer.train("the cat sat. the dog ran. " * 20, vocab_size=280)
    ids = encode_stories(tok, ["the cat sat.", "the dog ran."])
    eot = tok.special[END_OF_TEXT]
    assert ids.dtype.name == "uint16"
    assert list(ids).count(eot) == 2 and ids[-1] == eot
    assert tok.decode(ids.tolist()) == f"the cat sat.{END_OF_TEXT}the dog ran.{END_OF_TEXT}"
