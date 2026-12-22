import streamlit as st

import app
import ui

st.title("Leaderboards", anchor=False)

kind = st.segmented_control(
    "Rank", ["Players", "Clans"], default="Players", required=True, key="board-kind",
    persist_state="session", label_visibility="collapsed",
)

try:
    if kind == "Players":
        level = st.selectbox(
            "Town Hall",
            [None, *range(18, 6, -1)],
            format_func=lambda th: f"Town Hall {th}" if th else "All Town Halls",
            key="board-level",
            persist_state="session",
            width=260,
        )
        with st.spinner("Counting trophies"):
            leaders = app.top_players(level)
        with st.container(key="board", gap="small"):
            for leader in leaders:
                ui.row(
                    ui.town_hall(leader["townhall_level"]),
                    leader["name"], ui.player_note(leader), leader["tag"], ui.open_player, "board",
                    value=f"{leader['trophies']:,}", rank=leader["rank"],
                )
        if not leaders:
            st.info("Nobody is ranked here yet this season. Pick another Town Hall.")
    else:
        board = st.selectbox(
            "Ranked by", list(app.CLAN_BOARDS), key="board-clans", persist_state="session", width=260
        )
        with st.spinner("Polishing badges"):
            clans = app.top_clans(board)
        with st.container(key="board", gap="small"):
            for clan in clans:
                ui.row(
                    ui.badge((clan.get("badgeUrls") or {}).get("small")),
                    clan["name"], clan["tag"], clan["tag"], ui.open_clan, "board",
                    value=ui.compact(clan["value"]), rank=clan["rank"],
                )
except app.ApiError:
    ui.service_down("boards")
