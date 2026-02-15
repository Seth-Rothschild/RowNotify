import os
import requests

BASE_URL = "https://log.concept2.com"


def load_env(path=".env"):
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("=")
            if len(parts) == 2:
                name = parts[0].strip()
                setting = parts[1].strip()
                os.environ[name] = setting


def _cookies():
    return {
        "cf_clearance": os.environ["CF_CLEARANCE"],
        "laravel_session": os.environ["LARAVEL_SESSION"],
    }


def fetch_partners_page(cookies):
    url = BASE_URL + "/partners"
    response = requests.get(url, cookies=cookies)
    response.raise_for_status()
    return response.text


def _between_tags(html, tag):
    results = []
    open_tag = "<" + tag
    close_tag = "</" + tag + ">"
    pos = 0
    for _ in range(html.count(close_tag)):
        start = html.find(open_tag, pos)
        if start == -1:
            break
        content_start = html.find(">", start) + 1
        end = html.find(close_tag, content_start)
        results.append(html[content_start:end].strip())
        pos = end + len(close_tag)
    if len(results) == 0:
        return [""]
    return results


def parse_partners_data(html):
    table_html = _between_tags(html, "tbody")[0]
    table_rows = _between_tags(table_html, "tr")

    rows = []
    for row_html in table_rows:
        cells = _between_tags(row_html, "td")

        if len(cells) != 5:
            continue

        link_cell = cells[4]
        href_start = link_cell.find('href="') + len('href="')
        href_end = link_cell.find('"', href_start)
        link = link_cell[href_start:href_end] if 'href="' in link_cell else ""

        row = {
            "name": _between_tags(cells[0], "a")[0] or cells[0],
            "date": cells[1],
            "distance": cells[2],
            "time": cells[3],
            "link": link,
        }
        rows.append(row)

    return rows


def _row_id(row):
    return "|".join([row["name"], row["date"], row["distance"], row["time"]])


def get_new_rows(rows, path="last_seen.txt"):
    try:
        with open(path) as f:
            last_seen_key = f.read().strip()
    except FileNotFoundError:
        return rows

    new_rows = []
    for row in rows:
        if _row_id(row) == last_seen_key:
            break
        new_rows.append(row)

    return new_rows


def save_last_seen(rows, path="last_seen.txt"):
    with open(path, "w") as f:
        f.write(_row_id(rows[0]))


def _calc_pace(distance_str, time_str):
    meters = int(distance_str.replace(",", "").replace("m", ""))
    parts = time_str.split(":")
    if len(parts) == 3:
        total_seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    elif len(parts) == 2:
        total_seconds = int(parts[0]) * 60 + float(parts[1])
    else:
        total_seconds = float(parts[0])
    pace_seconds = total_seconds / meters * 500
    pace_minutes = int(pace_seconds // 60)
    pace_remaining = pace_seconds - pace_minutes * 60
    return str(pace_minutes) + ":" + "{:04.1f}".format(pace_remaining)


def _build_notification(row):
    title = row["name"] + " - Rowing"
    pace = _calc_pace(row["distance"], row["time"])
    body = f"{row['name']} rowed {row['distance']} in {row['time']} ({pace}/500m)"
    body += f"\n[View workout]({row['link']})"
    return title, body


def send_notification(rows):
    url = os.environ["GOTIFY_URL"] + "/message"
    token = os.environ["GOTIFY_API_KEY"]
    for row in rows:
        title, body = _build_notification(row)
        requests.post(
            url,
            params={"token": token},
            json={
                "title": title,
                "message": body,
                "extras": {"client::display": {"contentType": "text/markdown"}},
            },
        )


if __name__ == "__main__":
    load_env()
    html = fetch_partners_page(_cookies())
    rows = parse_partners_data(html)
    new_rows = get_new_rows(rows)
    if new_rows:
        send_notification(new_rows)
        save_last_seen(rows)
