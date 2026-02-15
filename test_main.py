import os
from main import (
    _between_tags,
    _row_id,
    _calc_pace,
    _build_notification,
    load_env,
    parse_partners_data,
    get_new_rows,
    save_last_seen,
)


def test_between_tags():
    assert _between_tags("<b>hello</b>", "b")[0] == "hello"
    assert _between_tags('<td class="x">content</td>', "td")[0] == "content"
    assert _between_tags("no tags here", "b")[0] == ""


def test_between_tags_nested():
    assert _between_tags("<td><a href='/x'>Alice</a></td>", "a")[0] == "Alice"


def test_all_between_tags():
    html = "<td>one</td><td>two</td><td>three</td>"
    assert _between_tags(html, "td") == ["one", "two", "three"]


def test_all_between_tags_with_attrs():
    html = '<td class="a">one</td><td class="b">two</td>'
    assert _between_tags(html, "td") == ["one", "two"]


def test_row_id():
    row = {"name": "Alice", "date": "01/01/26", "distance": "2,000", "time": "8:00.0"}
    assert _row_id(row) == "Alice|01/01/26|2,000|8:00.0"


def test_parse_partners_data():
    html = """
    <table>
    <tbody>
    <tr>
        <td><a href="/profile/123">Alice</a></td>
        <td>01/01/26</td>
        <td>2,000</td>
        <td>8:00.0</td>
        <td><a href="https://log.concept2.com/profile/123/log/456">View</a></td>
    </tr>
    </tbody>
    </table>
    """
    rows = parse_partners_data(html)
    assert len(rows) == 1
    assert rows[0]["name"] == "Alice"
    assert rows[0]["date"] == "01/01/26"
    assert rows[0]["distance"] == "2,000"
    assert rows[0]["time"] == "8:00.0"
    assert rows[0]["link"] == "https://log.concept2.com/profile/123/log/456"


def test_parse_partners_data_skips_bad_rows():
    html = """
    <table>
    <tbody>
    <tr><td>only</td><td>three</td><td>cells</td></tr>
    <tr>
        <td>Alice</td>
        <td>01/01/26</td>
        <td>2,000</td>
        <td>8:00.0</td>
        <td><a href="https://example.com/log/1">View</a></td>
    </tr>
    </tbody>
    </table>
    """
    rows = parse_partners_data(html)
    assert len(rows) == 1


def test_parse_partners_data_name_from_link():
    html = """
    <table>
    <tbody>
    <tr>
        <td><a href="/profile/1">Bob</a></td>
        <td>02/14/26</td>
        <td>5,000</td>
        <td>20:00.0</td>
        <td><a href="https://example.com/log/2">View</a></td>
    </tr>
    </tbody>
    </table>
    """
    rows = parse_partners_data(html)
    assert rows[0]["name"] == "Bob"


def test_parse_partners_data_no_link():
    html = """
    <table>
    <tbody>
    <tr>
        <td>Alice</td>
        <td>01/01/26</td>
        <td>2,000</td>
        <td>8:00.0</td>
        <td>no link here</td>
    </tr>
    </tbody>
    </table>
    """
    rows = parse_partners_data(html)
    assert rows[0]["link"] == ""


def test_calc_pace_minutes_seconds():
    assert _calc_pace("2,000", "8:00.0") == "2:00.0"


def test_calc_pace_with_hours():
    assert _calc_pace("10,000", "1:00:00.0") == "3:00.0"


def test_calc_pace_seconds_only():
    assert _calc_pace("500", "120.0") == "2:00.0"


def test_calc_pace_real_example():
    assert _calc_pace("3,137", "30:11.4") == "4:48.7"


def test_build_notification():
    row = {
        "name": "Alice",
        "distance": "2,000",
        "time": "8:00.0",
        "link": "https://log.concept2.com/profile/123/log/456",
    }
    title, body = _build_notification(row)
    assert title == "Alice - Rowing"
    assert "Alice rowed 2,000 in 8:00.0 (2:00.0/500m)" in body
    assert "[View workout](https://log.concept2.com/profile/123/log/456)" in body


def test_get_new_rows_no_file(tmp_path):
    path = str(tmp_path / "last_seen.txt")
    rows = [{"name": "A", "date": "1", "distance": "2", "time": "3"}]
    assert get_new_rows(rows, path) == rows


def test_get_new_rows_with_last_seen(tmp_path):
    path = tmp_path / "last_seen.txt"
    path.write_text("B|2|2|2")
    rows = [
        {"name": "C", "date": "3", "distance": "3", "time": "3"},
        {"name": "B", "date": "2", "distance": "2", "time": "2"},
        {"name": "A", "date": "1", "distance": "1", "time": "1"},
    ]
    new = get_new_rows(rows, str(path))
    assert len(new) == 1
    assert new[0]["name"] == "C"


def test_save_last_seen(tmp_path):
    path = tmp_path / "last_seen.txt"
    rows = [{"name": "A", "date": "1", "distance": "2", "time": "3"}]
    save_last_seen(rows, str(path))
    assert path.read_text() == "A|1|2|3"


def test_load_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("FOO=bar\nBAZ=qux\n")
    load_env(str(env_file))
    assert os.environ["FOO"] == "bar"
    assert os.environ["BAZ"] == "qux"
    del os.environ["FOO"]
    del os.environ["BAZ"]


def test_load_env_skips_comments_and_blanks(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\n\nKEY=value\n")
    load_env(str(env_file))
    assert os.environ["KEY"] == "value"
    del os.environ["KEY"]
