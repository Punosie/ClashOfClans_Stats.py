"""Offline tests. Run with: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

import app  # noqa: E402
import ui  # noqa: E402

EVIL = "<script>alert(1)</script>"
PLAYER = {"name": EVIL, "tag": "#2PP", "townHallLevel": 16, "clan": {"name": "A&B", "tag": "#2QQ"}}
LEADER = {"rank": 1, "tag": "#2PP", "name": "Ace", "townhall_level": 18, "trophies": 5000,
          "league": {"name": "Legend League I"}}
ROUTES = {
    "/player/search": {"items": [PLAYER]},
    "/clan/search": {"items": [{"name": "Reds", "tag": "#2QQ", "clanLevel": 9, "members": 40}]},
    "/counts/players/town-halls": {"items": [{"townhall_level": 1, "count": 5}, {"townhall_level": 2, "count": 9}]},
    "/leaderboard/league/105000036": {"items": [LEADER]},
    "/leaderboard/townhalls/18": {"items": []},
    "/leaderboard/clan/win-streak": {"items": [{"rank": 1, "name": "Reds", "tag": "#2QQ", "war_win_streak": 64}]},
    "/clan/%232QQ/cached": {"name": "Reds", "tag": "#2QQ", "description": EVIL, "clanLevel": 9,
                             "members": [{"name": "Ace", "tag": "#2PP", "townHallLevel": 16}]},
    "/clan/%2399/cached": None,
}


def fake_get(url, params=None, timeout=None):
    path = url.removeprefix(app.BASE_URL)
    if path not in ROUTES:
        raise requests.ConnectionError(path)
    return Mock(json=lambda: ROUTES[path], raise_for_status=lambda: None)


def html_of(page):
    return " ".join(str(node.proto) for node in page.get("html"))


class Tests(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()

    def page(self, name=None, get=fake_get, **params):
        patcher = patch("requests.get", side_effect=get)
        patcher.start()
        self.addCleanup(patcher.stop)
        page = AppTest.from_file(str(ROOT / "HOME.py"), default_timeout=30)
        for key, value in params.items():
            page.query_params[key] = value
        if name:
            page.switch_page(f"views/{name}.py")
        page.run()
        self.assertFalse(page.exception, page.exception)
        return page

    def test_home_and_search(self):
        page = self.page()
        self.assertIn("Ace", html_of(page))
        page.text_input[0].set_value("x").run()
        self.assertIn("at least 2", page.info[0].value)
        page.text_input[0].set_value("ace").run()
        self.assertIn("&lt;script&gt;", html_of(page))
        self.assertNotIn(EVIL, html_of(page))

    def test_no_results(self):
        with patch.dict(ROUTES, {"/player/search": {"items": []}}):
            page = self.page()
            page.text_input[0].set_value("nobody").run()
            self.assertIn("No players match", page.subheader[0].value)

    def test_player_survives_failed_sections(self):
        page = self.page("player", player="2PP")
        self.assertIn("&lt;script&gt;", html_of(page))
        self.assertIn("didn't load", page.info[0].value)

    def test_unknown_and_missing_tags(self):
        for name, params in (("player", {"player": "9999"}), ("player", {}), ("clan", {"clan": "99"}), ("clan", {})):
            self.assertIn("has that tag", self.page(name, **params).subheader[0].value)

    def test_sample_player_is_labelled(self):
        page = self.page("player", player="SAMPLE")
        self.assertIn("made-up", page.warning[0].value)
        self.assertIn("Won", html_of(page))

    def test_clan_escapes_description(self):
        self.assertNotIn(EVIL, html_of(self.page("clan", clan="2QQ")))

    def test_leaderboards(self):
        page = self.page("leaderboards")
        self.assertIn("5,000", html_of(page))
        page.selectbox[0].set_value(18).run()
        self.assertIn("Nobody is ranked", page.info[0].value)

    def test_service_down(self):
        def timeout(*args, **kwargs):
            raise requests.Timeout

        for name in (None, "leaderboards", "player", "clan"):
            page = self.page(name, get=timeout, player="2PP", clan="2QQ")
            self.assertIn("isn't answering", page.subheader[0].value)
            st.cache_data.clear()

    def test_helpers(self):
        self.assertEqual(app.clean_tag(" #2ppo "), "2PP0")
        self.assertEqual([ui.compact(n) for n in (950, 9500, 58_783_356)], ["950", "9,500", "58.8M"])


if __name__ == "__main__":
    unittest.main()
