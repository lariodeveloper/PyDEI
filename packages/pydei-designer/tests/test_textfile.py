import pytest

from pydei.designer.textfile import (
    MAX_BYTES,
    TextFileError,
    disk_signature,
    read_text_file,
    write_text_file,
)


@pytest.mark.parametrize(
    "raw",
    [b"", b"x", b"a\nb\n", b"a\r\nb\r\n", b"\xef\xbb\xbfa\r\nb", "ç\n".encode()],
)
def test_round_trip_is_byte_identical(tmp_path, raw):  # Review focus 2
    path = tmp_path / "f.txt"
    path.write_bytes(raw)
    f = read_text_file(path)
    write_text_file(path, f.text, f.bom, f.eol)
    assert path.read_bytes() == raw


def test_read_normalizes_crlf_and_strips_bom(tmp_path):
    path = tmp_path / "f.py"
    path.write_bytes(b"\xef\xbb\xbfa\r\nb")
    f = read_text_file(path)
    assert (f.text, f.bom, f.eol) == ("a\nb", True, "\r\n")


def test_lf_file(tmp_path):
    path = tmp_path / "f.py"
    path.write_bytes(b"a\nb")
    f = read_text_file(path)
    assert (f.text, f.bom, f.eol) == ("a\nb", False, "\n")


def test_mixed_line_endings_become_crlf(tmp_path):
    path = tmp_path / "f.py"
    path.write_bytes(b"a\r\nb\nc")
    f = read_text_file(path)
    assert f.eol == "\r\n"
    write_text_file(path, f.text, f.bom, f.eol)
    assert path.read_bytes() == b"a\r\nb\r\nc"


def test_too_large(tmp_path):
    path = tmp_path / "big.txt"
    path.write_bytes(b"x" * (MAX_BYTES + 1))
    with pytest.raises(TextFileError) as err:
        read_text_file(path)
    assert str(err.value) == "big.txt is larger than 1 MB"


def test_exactly_max_is_accepted(tmp_path):
    path = tmp_path / "max.txt"
    path.write_bytes(b"x" * MAX_BYTES)
    assert len(read_text_file(path).text) == MAX_BYTES


def test_not_utf8(tmp_path):  # Review focus 5
    path = tmp_path / "x.txt"
    path.write_bytes(b"\xff")
    with pytest.raises(TextFileError) as err:
        read_text_file(path)
    assert str(err.value) == "x.txt is not UTF-8 text"


def test_signature_changes_on_write(tmp_path):
    path = tmp_path / "f.txt"
    path.write_bytes(b"a")
    before = read_text_file(path).signature
    assert before == disk_signature(path)
    after = write_text_file(path, "abc", False, "\n")
    assert after != before and after == disk_signature(path)


def test_disk_signature_missing(tmp_path):
    assert disk_signature(tmp_path / "gone.txt") is None


def test_write_to_missing_folder_raises(tmp_path):  # Review focus 4
    with pytest.raises(OSError):
        write_text_file(tmp_path / "gone" / "f.txt", "a", False, "\n")
