import datetime
import json
import unittest

from xquik_import import (
    ExportImportError,
    load_xquik_learning_logs,
    merge_learning_logs,
)


NOW = datetime.datetime(2026, 7, 20, 10, 30)


class XquikImportTests(unittest.TestCase):
    def test_imports_current_xquik_response_fields(self):
        content = json.dumps(
            {
                "tweets": [
                    {
                        "text": "Useful post",
                        "createdAt": "2026-07-19T08:00:00Z",
                        "author": {"name": "Alice", "username": "alice"},
                        "hashtags": ["AI", "agents"],
                        "likeCount": 12,
                        "retweetCount": 3,
                        "replyCount": 2,
                    }
                ],
                "has_next_page": False,
                "next_cursor": "",
            }
        ).encode()

        logs = load_xquik_learning_logs("bookmarks.json", content, NOW)

        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["date"], "2026-07-19")
        self.assertEqual(logs[0]["ai_draft"], "Useful post")
        self.assertEqual(
            logs[0]["insight"],
            "投稿者: @alice / ハッシュタグ: AI, agents / "
            "反応: likes: 12, reposts: 3, replies: 2",
        )

    def test_reads_csv_and_skips_rows_without_text(self):
        content = (
            "\ufefftext,created_at,username,like_count\n"
            "Keep,2026-07-18T00:00:00Z,bob,4\n"
            ",2026-07-17T00:00:00Z,empty,0\n"
        ).encode()

        logs = load_xquik_learning_logs("bookmarks.csv", content, NOW)

        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["date"], "2026-07-18")
        self.assertIn("投稿者: bob", logs[0]["insight"])

    def test_reads_json_lines_and_uses_today_when_date_is_missing(self):
        content = (
            b'{"text":"First"}\n'
            b'[]\n'
            b'{"body":"Second","timestamp":1784419200000}\n'
        )

        logs = load_xquik_learning_logs("bookmarks.ndjson", content, NOW)

        self.assertEqual([log["date"] for log in logs], ["2026-07-20", "2026-07-19"])
        self.assertEqual([log["ai_draft"] for log in logs], ["First", "Second"])

    def test_rejects_invalid_uploads(self):
        with self.assertRaisesRegex(ExportImportError, "CSV"):
            load_xquik_learning_logs("bookmarks.json", b"{", NOW)

    def test_merges_without_duplicating_existing_context(self):
        existing = [
            {
                "source": "xquik_tweetclaw_export",
                "date": "2026-07-19",
                "ai_draft": "Existing",
            }
        ]
        imported = [
            dict(existing[0]),
            {
                "source": "xquik_tweetclaw_export",
                "date": "2026-07-20",
                "ai_draft": "New",
            },
        ]

        merged, added = merge_learning_logs(existing, imported)

        self.assertEqual(added, 1)
        self.assertEqual(len(merged), 2)
        self.assertEqual(existing, imported[:1])


if __name__ == "__main__":
    unittest.main()
