"""Client for the ClashKing API (https://api.clashk.ing). No key is needed."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st

BASE_URL = "https://api.clashk.ing/v2"
TIMEOUT = 15
SAMPLE_TAG = "SAMPLE"
TOP_LEAGUE_ID = 105000036  # Legend League I
CLAN_BOARDS = {
    "War win streak": ("/leaderboard/clan/win-streak", "war_win_streak"),
    "War wins": ("/leaderboard/global/clan/war-wins", "war_wins"),
    "Donations": ("/leaderboard/global/clan/donations", "donations"),
}


class ApiError(Exception):
    """The stats service could not answer."""


def _get(path, **params):
    try:
        response = requests.get(BASE_URL + path, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        raise ApiError(str(error)) from error


def _items(path, **params):
    return (_get(path, **params) or {}).get("items", [])


def clean_tag(tag):
    """Tags use a limited alphabet, and players often type O for 0."""
    return tag.strip().lstrip("#").upper().replace("O", "0")


def _path_tag(tag):
    return quote(f"#{clean_tag(tag)}", safe="")


@st.cache_data(ttl=600, show_spinner=False)
def search_players(query, limit=12):
    return _items("/player/search", query=query, limit=limit)


@st.cache_data(ttl=600, show_spinner=False)
def search_clans(query, limit=12):
    return _items("/clan/search", query=query, limit=limit)


@st.cache_data(ttl=900, show_spinner=False)
def overview():
    """Town Hall counts and the top five players, fetched together for the home page."""
    with ThreadPoolExecutor(max_workers=2) as pool:
        counts = pool.submit(_items, "/counts/players/town-halls")
        leaders = pool.submit(_items, f"/leaderboard/league/{TOP_LEAGUE_ID}", limit=5)
        return counts.result(), leaders.result()


@st.cache_data(ttl=900, show_spinner=False)
def top_players(town_hall=None, limit=50):
    if town_hall is None:
        return _items(f"/leaderboard/league/{TOP_LEAGUE_ID}", limit=limit)
    return _items(f"/leaderboard/townhalls/{town_hall}", limit=limit)


@st.cache_data(ttl=900, show_spinner=False)
def top_clans(board, limit=50):
    path, field = CLAN_BOARDS[board]
    return [{**clan, "value": clan[field]} for clan in _items(path, limit=limit)]


@st.cache_data(ttl=600, show_spinner=False)
def clan(tag):
    return _get(f"/clan/{_path_tag(tag)}/cached")


@st.cache_data(ttl=600, show_spinner=False)
def player(tag):
    """Everything on the player page, or None if the tag is unknown.

    The profile must load. Each other section is None if its request fails, so
    one broken section does not take down the page.
    """
    if clean_tag(tag) == SAMPLE_TAG:
        return json.loads(Path(__file__).with_name("sample.json").read_text("utf-8"))

    encoded = _path_tag(tag)

    def optional(path, **params):
        try:
            return _get(f"/player/{encoded}{path}", **params)
        except ApiError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        activity = pool.submit(optional, "/activity-summary")
        wars = pool.submit(optional, "/war/stats", limit=20)
        clans = pool.submit(optional, "/join-leave/totals")
        matches = _items("/player/search", query=f"#{clean_tag(tag)}", limit=5)
        profile = next((p for p in matches if p["tag"] == f"#{clean_tag(tag)}"), None)
        if profile is None:
            return None
        return {
            "profile": profile,
            "activity": activity.result(),
            "wars": None if wars.result() is None else wars.result().get("items", []),
            "clans": None if clans.result() is None else clans.result().get("items", []),
        }
