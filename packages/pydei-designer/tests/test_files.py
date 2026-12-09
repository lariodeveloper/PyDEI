import pytest

from pydei.designer.files import IgnoreRules, load_ignore


@pytest.mark.parametrize(
    "lines, rel, is_dir, expected",
    [
        (["*.log"], "a.log", False, True),
        (["*.log"], "src/b.log", False, True),
        (["/build"], "build", True, True),
        (["/build"], "src/build", True, False),
        (["dist/"], "dist", True, True),
        (["dist/"], "dist", False, False),
        (["docs/*.md"], "docs/a.md", False, True),
        (["docs/*.md"], "x/docs/a.md", False, False),
        (["**/tmp"], "a/b/tmp", True, True),
        (["a/**/z"], "a/z", False, True),
        (["a/**/z"], "a/b/c/z", False, True),
        (["file?.txt"], "file1.txt", False, True),
        (["file?.txt"], "file10.txt", False, False),
        (["*.log", "!keep.log"], "keep.log", False, False),
        (["# *.py", "", "   "], "a.py", False, False),
        (["logs/**"], "logs/x/y.txt", False, True),
        (["a+b.txt"], "a+b.txt", False, True),
    ],
)
def test_ignore_rules(lines, rel, is_dir, expected):
    assert IgnoreRules(lines).ignored(rel, is_dir) is expected


def test_load_ignore_missing_file(tmp_path):
    assert load_ignore(tmp_path).ignored("x", False) is False


def test_load_ignore_bom_crlf_and_bad_bytes(tmp_path):  # Review focus 3
    (tmp_path / ".gitignore").write_bytes(b"\xef\xbb\xbf*.log\r\nbad\xff\r\n/out\r\n")
    rules = load_ignore(tmp_path)
    assert rules.ignored("a.log", False)
    assert rules.ignored("out", True)
