import streamlit as st

import ui

st.set_page_config(
    page_title="Clash of Clans Stats",
    page_icon=":material/swords:",
    layout="wide",
)
ui.load_styles()

page = st.navigation(
    [
        st.Page("views/search.py", title="Search", icon=":material/search:", default=True),
        st.Page("views/leaderboards.py", title="Leaderboards", icon=":material/trophy:"),
        st.Page("views/player.py", title="Player", visibility="hidden"),
        st.Page("views/clan.py", title="Clan", visibility="hidden"),
    ],
    position="top",
)
page.run()
ui.footer()
