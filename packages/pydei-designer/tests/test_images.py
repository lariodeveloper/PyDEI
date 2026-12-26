import pytest

from pydei.designer import FileOpError, add_image, image_path, list_images


@pytest.fixture
def root(tmp_path):
    (tmp_path / "src/assets/icons").mkdir(parents=True)
    for name in ("b.PNG", "a.jpg", "icons/save.svg", "notes.txt"):
        (tmp_path / "src/assets" / name).write_bytes(name.encode())
    return tmp_path


def test_list_images(root):
    assert list_images(root) == ["a.jpg", "b.PNG", "icons/save.svg"]
    assert list_images(root / "other") == []


def test_image_path(root):
    assert image_path(root, "icons/save.svg") == root / "src/assets/icons/save.svg"
    (root / "secret.png").touch()
    for src in ("", "gone.png", "icons", "../../secret.png", str(root / "secret.png")):
        assert image_path(root, src) is None, src


@pytest.mark.parametrize(
    "src", ["https://example.com/a.png", "//server/share/a.png", r"\\server\share\a.png", "C:a.png"]
)
def test_image_path_outside_the_project_is_not_even_looked_at(root, monkeypatch, src):
    monkeypatch.setattr("pathlib.Path.is_file", lambda path: pytest.fail(f"opened {path}"))
    assert image_path(root, src) is None


def test_add_image(root, tmp_path):
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"1")
    assert add_image(root, photo) == "photo.png"
    photo.write_bytes(b"2")
    assert [add_image(root, photo), add_image(root, photo)] == ["photo-2.png", "photo-3.png"]
    assert (root / "src/assets/photo.png").read_bytes() == b"1"
    assert (root / "src/assets/photo-2.png").read_bytes() == b"2"


def test_an_image_of_the_project_is_not_copied(root):
    assert add_image(root, root / "src/assets/icons/save.svg") == "icons/save.svg"


def test_add_image_creates_the_folder(tmp_path):
    photo = tmp_path / "photo.png"
    photo.touch()
    assert add_image(tmp_path / "app", photo) == "photo.png"


def test_add_image_errors(root, tmp_path):
    with pytest.raises(FileOpError, match="notes.txt is not an image"):
        add_image(root, root / "src/assets/notes.txt")
    with pytest.raises(FileOpError, match="gone.png"):
        add_image(root, tmp_path / "gone.png")
