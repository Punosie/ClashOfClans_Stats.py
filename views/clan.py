from collections import Counter
from html import escape

import streamlit as st

import app
import ui

tag = st.query_params.get("clan", "")
try:
    with st.spinner("Knocking on the gate"):
        clan = app.clan(tag) if tag else None
except app.ApiError:
    ui.service_down("clan")
    st.stop()
if clan is None:
    ui.not_found("clan")
    st.stop()

place = (clan.get("location") or {}).get("name", "Location not set")
league = (clan.get("warLeague") or {}).get("name", "No war league")
st.html(
    f'<div class="profile">{ui.badge((clan.get("badgeUrls") or {}).get("medium"), "badge big")}<div>'
    f'<h1>{escape(clan["name"])}</h1><p>{escape(league)}, {escape(place)}</p>'
    f'<p class="tag">{escape(clan["tag"])}</p></div></div>'
)
if clan.get("description"):
    st.html(f'<p class="motto">{escape(clan["description"])}</p>')

ui.stats(
    [
        (label, int(clan[field]))
        for label, field in (
            ("Clan level", "clanLevel"),
            ("War wins", "warWins"),
            ("War win streak", "warWinStreak"),
            ("Clan points", "clanPoints"),
        )
        if clan.get(field) is not None
    ]
)

members = sorted(clan.get("members") or [], key=lambda m: -(m.get("townHallLevel") or 0))
if members:
    st.header(f"{len(members)} members", anchor=False)
    levels = Counter(m["townHallLevel"] for m in members if m.get("townHallLevel"))
    common, count = levels.most_common(1)[0] if levels else (None, 0)
    if common:
        st.write(f"Most common is Town Hall {common}, with {count} of them.")
    with st.grid(min_column_width=240, gap="small", key="members"):
        for member in members:
            ui.row(
                ui.town_hall(member.get("townHallLevel")),
                member["name"], member["tag"], member["tag"], ui.open_player, "member",
            )
