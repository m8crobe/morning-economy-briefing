import contextlib
import io
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from briefing import (
    Article, Feed, build_templates, canonical_url, main, parse_feed,
    render, sample_data, select, send_to_self, translate_title,
)

NOW = datetime(2026, 12, 8, 0, tzinfo=timezone.utc)


class BriefingTests(unittest.TestCase):
    def test_rss_and_atom(self):
        rss = b"""<rss><channel><item><title>Example &amp; markets</title>
        <link>https://example.com/article?utm_source=rss&amp;id=7#top</link>
        <pubDate>Mon, 07 Dec 2026 23:00:00 GMT</pubDate></item></channel></rss>"""
        atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Trade update</title>
        <link rel="self" href="https://example.com/feed"/><link href="https://example.org/trade"/>
        <published>2026-12-07T22:00:00Z</published></entry></feed>"""
        a = parse_feed(rss, Feed("a", "domestic", "https://example.com/rss"))[0]
        b = parse_feed(atom, Feed("b", "global", "https://example.org/rss"))[0]
        self.assertEqual(a.url, "https://example.com/article?id=7")
        self.assertEqual(a.title, "Example & markets")
        self.assertEqual(b.url, "https://example.org/trade")
        self.assertEqual(b.section, "global")

    def test_no_missing_or_stale_dates(self):
        feed = Feed("test", "domestic", "https://example.com/rss")
        xml = b"<rss><channel><item><title>No date</title><link>https://example.com/1</link></item></channel></rss>"
        self.assertEqual(parse_feed(xml, feed), [])
        old = Article("old", "a", "domestic", "https://example.com/old", NOW-timedelta(days=3))
        self.assertEqual(select([old], NOW)["domestic"], [])

    def test_dedup_balance(self):
        items = sample_data(NOW)
        duplicate = Article(items[0].title, "b", "domestic", "https://example.com/dup", NOW-timedelta(hours=6))
        results = select(items + [duplicate], NOW, limit=2)
        self.assertEqual({k: len(v) for k,v in results.items()}, {"domestic": 2, "global": 2})
        self.assertNotIn(duplicate, results["domestic"])

    def test_translation_numeric_guard(self):
        def response(text):
            return json.dumps({"candidates":[{"content":{"parts":[{"text":text}]}}]}).encode()
        with patch("briefing.request_bytes", return_value=response("금리 3.5% 동결")):
            self.assertEqual(translate_title("Rate holds at 3.5%", "fake", "model"), "금리 3.5% 동결")
        with patch("briefing.request_bytes", return_value=response("금리 5% 동결")):
            self.assertEqual(translate_title("Rate holds at 3.5%", "fake", "model"), "")
        with patch("briefing.request_bytes", side_effect=TimeoutError):
            self.assertEqual(translate_title("Rate holds", "fake", "model"), "")

    def test_templates_preserve_url_and_limit(self):
        groups = select(sample_data(NOW), NOW)
        templates = build_templates(groups, NOW, "https://example.org/info", {"example.org"})
        self.assertTrue(all(len(m["text"]) <= 200 for m in templates))
        for item in sample_data(NOW):
            self.assertTrue(any(item.url in m["text"] for m in templates))
        registered = build_templates(groups, NOW, "https://example.com/info", {"example.com"})
        self.assertTrue(any(m["button_title"] == "원문 보기" for m in registered))
        self.assertTrue(all(len(m["text"]) <= 200 for m in registered))

    def test_refuse_partial_and_invalid_domain(self):
        with self.assertRaises(ValueError):
            build_templates({"domestic": sample_data(NOW)[:1], "global": []}, NOW,
                            "https://example.org/info", {"example.org"})
        with self.assertRaises(ValueError):
            build_templates(select(sample_data(NOW),NOW), NOW,
                            "https://example.org/info", {"example.com"})
        self.assertEqual(canonical_url("javascript:alert(1)"), "")

    def test_send_stops_on_error(self):
        messages = build_templates(select(sample_data(NOW),NOW), NOW,
                                    "https://example.com/info", {"example.com"})
        with patch("briefing.request_bytes", side_effect=[b'{"result_code":0}', TimeoutError]) as call:
            with self.assertRaisesRegex(RuntimeError, "1/"):
                send_to_self(messages,"fake-token")
            self.assertEqual(call.call_count, 2)

    def test_sample_does_not_call_network(self):
        with patch("sys.argv", ["briefing.py","--sample"]), patch("briefing.request_bytes") as fetch:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(), 0)
            fetch.assert_not_called()
            self.assertIn("가상 데이터", output.getvalue())
            self.assertIn("해외 경제 이슈", output.getvalue())


if __name__ == "__main__":
    unittest.main()
