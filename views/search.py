import streamlit as st

import app
import ui

with st.container(key="hero"):
    st.html(
        "<h1>Scout any player<br>or clan</h1>"
        "<p>See their loot, war record and clan history from Clash of Clans.</p>"
    )
    kind = st.segmented_control(
        "Search for",
        ["Players", "Clans"],
        default="Players",
        required=True,
        key="kind",
        persist_state="session",
        label_visibility="collapsed",
    )
    query = st.text_input(
        "Name or tag",
        placeholder="Name or tag, like #20LVCPVVV",
        icon=":material/search:",
        max_chars=100,
        key="q",
        persist_state="session",
        label_visibility="collapsed",
    ).strip()


def show_results():
    if len(query) < 2:
        st.info("Type at least 2 characters.", icon=":material/keyboard:")
        return
    find = app.search_players if kind == "Players" else app.search_clans
    with st.spinner("Searching the battlefield"):
        results = find(query)
    if not results:
        with st.container(key="empty", horizontal_alignment="center"):
            st.subheader(f"No {kind.lower()} match “{query}”", anchor=False)
            st.write("Try the exact in-game name, or paste the tag from the profile screen.")
        return
    st.header(f"{kind} found", anchor=False)
    with st.grid(min_column_width=300, gap="small", key="results"):
        for item in results:
            if kind == "Players":
                ui.row(
                    ui.town_hall(item.get("townHallLevel")),
                    item["name"], ui.player_note(item), item["tag"], ui.open_player, "found",
                )
            else:
                league = (item.get("warLeague") or {}).get("name", "No war league")
                ui.row(
                    ui.badge(item.get("badge")),
                    item["name"], f"Level {item['clanLevel']}, {item['members']} members, {league}",
                    item["tag"], ui.open_clan, "found",
                )


def show_overview():
    with st.spinner("Scouting the realm"):
        counts, leaders = app.overview()
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        busiest = max(counts, key=lambda c: c["count"])
        st.header("Where everyone is", anchor=False)
        st.write(
            f"Town Hall {busiest['townhall_level']} is the most crowded, "
            f"with {ui.compact(busiest['count'])} players tracked."
        )
        ui.bar_chart(
            [f"{c['townhall_level']}" for c in counts],
            [c["count"] for c in counts],
            ["#ffc83d" if c is busiest else "#8c62e8" for c in counts],
            "Town Hall %{x}<br><b>%{y:,}</b> players",
            "town-halls",
            axis_type="category",
        )
        with st.expander("See as a table"):
            st.dataframe(
                counts,
                column_config={"townhall_level": "Town Hall", "count": "Players"},
                hide_index=True,
            )
    with right:
        st.header("Top of the ladder", anchor=False)
        for leader in leaders:
            ui.row(
                ui.town_hall(leader["townhall_level"]),
                leader["name"], ui.player_note(leader), leader["tag"], ui.open_player, "top",
                value=f"{leader['trophies']:,}", rank=leader["rank"],
            )
        if st.button("See all leaderboards", key="all-boards"):
            st.switch_page("views/leaderboards.py")


try:
    if query:
        show_results()
    else:
        show_overview()
except app.ApiError:
    ui.service_down("search")
