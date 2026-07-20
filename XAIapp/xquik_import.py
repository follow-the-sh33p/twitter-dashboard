import csv
import datetime
import io
import json


class ExportImportError(ValueError):
    pass


TEXT_KEYS = ("text", "full_text", "tweet_text", "content", "body")
DATE_KEYS = ("createdAt", "created_at", "timestamp", "date")
AUTHOR_KEYS = ("author_username", "username", "screen_name")
METRIC_KEYS = (
    ("likes", ("likeCount", "like_count")),
    ("reposts", ("retweetCount", "retweet_count")),
    ("replies", ("replyCount", "reply_count")),
)


def _first_present(row, keys):
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def _author_text(row):
    author = row.get("author")
    if isinstance(author, dict):
        username = _first_present(author, ("username", "screen_name"))
        if username:
            return f"@{username.lstrip('@')}"
        return _first_present(author, ("name",))
    if author not in (None, ""):
        return str(author)
    return _first_present(row, AUTHOR_KEYS)


def _tags_text(row):
    tags = row.get("hashtags") or row.get("tags") or ""
    if isinstance(tags, list):
        return ", ".join(str(tag) for tag in tags if tag not in (None, ""))
    return str(tags)


def _metric_text(row):
    metrics = []
    for label, keys in METRIC_KEYS:
        value = _first_present(row, keys)
        if value:
            metrics.append(f"{label}: {value}")
    return ", ".join(metrics)


def _date_text(row, fallback):
    value = _first_present(row, DATE_KEYS)
    if not value:
        return fallback
    try:
        return datetime.date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        try:
            timestamp = float(value)
            if timestamp > 100_000_000_000:
                timestamp /= 1000
            return datetime.datetime.fromtimestamp(
                timestamp,
                datetime.timezone.utc,
            ).date().isoformat()
        except (OverflowError, ValueError):
            return fallback


def _rows_from_json(value):
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        for key in ("tweets", "data", "items", "results"):
            rows = value.get(key)
            if isinstance(rows, list):
                return [row for row in rows if isinstance(row, dict)]
        return [value]
    return []


def _parse_export(filename, content):
    try:
        raw = content.decode("utf-8-sig")
        name = filename.lower()
        if name.endswith(".csv"):
            return [dict(row) for row in csv.DictReader(io.StringIO(raw))]
        if name.endswith((".jsonl", ".ndjson")):
            return _rows_from_json(
                [json.loads(line) for line in raw.splitlines() if line.strip()]
            )
        return _rows_from_json(json.loads(raw))
    except (
        UnicodeDecodeError,
        csv.Error,
        json.JSONDecodeError,
        TypeError,
    ) as error:
        raise ExportImportError("有効なCSVまたはJSONエクスポートではありません。") from error


def _row_to_learning_log(row, today, created_at):
    text = _first_present(row, TEXT_KEYS)
    if not text:
        return None

    context = []
    author = _author_text(row)
    tags = _tags_text(row)
    metrics = _metric_text(row)
    if author:
        context.append(f"投稿者: {author}")
    if tags:
        context.append(f"ハッシュタグ: {tags}")
    if metrics:
        context.append(f"反応: {metrics}")

    return {
        "date": _date_text(row, today),
        "learned": f"Xquik/TweetClawで確認した投稿: {text[:120]}",
        "struggled": "",
        "insight": " / ".join(context),
        "ai_draft": text,
        "source": "xquik_tweetclaw_export",
        "created": created_at,
    }


def load_xquik_learning_logs(filename, content, now=None):
    current = now or datetime.datetime.now()
    today = current.date().isoformat()
    created_at = current.isoformat()
    logs = []
    for row in _parse_export(filename, content):
        log = _row_to_learning_log(row, today, created_at)
        if log is not None:
            logs.append(log)
    return logs


def merge_learning_logs(existing, imported):
    merged = list(existing)
    identities = {
        (item.get("source"), item.get("date"), item.get("ai_draft"))
        for item in existing
    }
    added = 0
    for item in imported:
        identity = (item.get("source"), item.get("date"), item.get("ai_draft"))
        if identity not in identities:
            merged.append(item)
            identities.add(identity)
            added += 1
    return merged, added
