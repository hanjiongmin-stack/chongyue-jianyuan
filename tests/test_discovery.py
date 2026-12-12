import asyncio
import json
import unittest
from unittest.mock import patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers import discovery as api
from scripts import discover


class DiscoveryTests(unittest.TestCase):
    def test_snapshot(self):
        self.assertTrue(api.valid(api._snapshot))
        rows = api._snapshot["items"]
        self.assertEqual(len(rows), len({item["url"] for item in rows}))
        self.assertFalse(api.valid({"updated": "now", "items": []}))

    def test_api_caches_latest_and_keeps_it_on_failure(self):
        app = FastAPI()
        app.include_router(api.router)
        latest = dict(api._snapshot, updated="2099-01-01T00:00:00+00:00")
        responses = [httpx.Response(200, json=latest, request=httpx.Request("GET", api.FEED)),
                     httpx.ConnectError("offline")]
        with patch.object(api, "_snapshot", api._snapshot), patch.object(api, "_refresh_at", 0), \
                patch.object(api, "_lock", asyncio.Lock()), \
                patch.object(httpx.AsyncClient, "get", side_effect=responses) as get, TestClient(app) as browser:
            for _ in range(2):
                self.assertEqual(browser.get("/api/v1/discovery").json(), latest)
            get.assert_awaited_once_with(api.FEED)
            api._refresh_at = 0
            self.assertEqual(browser.get("/api/v1/discovery").json(), latest)

    def test_education_only_keeps_listed_partners(self):
        html = '<div class="pack-offer-card border"><h3 id="mongodb" class="sr-only">MongoDB</h3></div>'
        with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=html))) as client:
            rows = list(discover.student_items(client))
        self.assertEqual([row["url"] for row in rows], [discover.PACK + "#mongodb"])

    def test_serp_budget_allowlist_deduplication_and_chinese_counts(self):
        calls = []
        def send(req):
            calls.append(req)
            self.assertEqual(str(req.url), "https://api.brightdata.com/request")
            self.assertIn("brd_json=1", json.loads(req.content)["url"])
            return httpx.Response(200, json={"organic": [
                {"link": "https://blog.comfy.org/p/demo", "title": "视频", "description": "Test"},
                {"link": "https://example.org/unrelated", "title": "Other", "description": "Other"},
            ]})
        items = [dict(section="oss", title=f"example/{i}", url=f"https://github.com/example/{i}") for i in range(14)]
        with httpx.Client(transport=httpx.MockTransport(send)) as client:
            discover.enrich(client, "mock", items, "2026-12-01")
        self.assertEqual(len(calls), 18)
        self.assertEqual(sum(item.get("zhHits", 0) for item in items), 12)
        self.assertEqual(len(items), 15)
        self.assertEqual(items[-1]["url"], "https://blog.comfy.org/p/demo")
