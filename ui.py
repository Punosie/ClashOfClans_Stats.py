"""Shared building blocks for every page."""

from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import app

ROOT = Path(__file__).parent
SURFACE = "#1c1540"
GRID = "#352a66"
MUTED = "#b9add9"

COUNT_UP = """
<script>
(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.querySelectorAll("[data-to]").forEach((el) => {
    const to = Number(el.dataset.to);
    const final = el.textContent;
    el.removeAttribute("data-to");
    const start = performance.now();
    const step = (now) => {
      const t = Math.min((now - start) / 800, 1);
      el.textContent = t < 1
        ? Math.round(to * (1 - Math.pow(1 - t, 3))).toLocaleString("en-US")
        : final;
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
})();
</script>
"""


def load_styles():
    st.html(ROOT / "styles.css")


def compact(number):
    for size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if number >= size * 10 or (number >= size and size > 1e3):
            return f"{number / size:.1f}".rstrip("0").rstrip(".") + suffix
    return f"{number:,}"


def town_hall(level):
    """A shield with the Town Hall level on it."""
    return (
        f'<div class="shield" title="Town Hall {int(level)}"><span>{int(level)}</span></div>'
        if level
        else '<div class="shield"><span>?</span></div>'
    )


def badge(url, css_class="badge"):
    if not (url or "").startswith("https://"):
        return f'<div class="{css_class} no-badge"></div>'
    return f'<img class="{css_class}" src="{escape(url, quote=True)}" alt="">'


def stats(items):
    """A row of (label, number) pairs that count up when they appear."""
    cells = "".join(
        f'<div><dd data-to="{value}">{value:,}</dd><dt>{escape(label)}</dt></div>'
        if isinstance(value, int)
        else f"<div><dd>{escape(value)}</dd><dt>{escape(label)}</dt></div>"
        for label, value in items
    )
    st.html(f'<dl class="stats">{cells}</dl>')
    st.html(COUNT_UP, unsafe_allow_javascript=True)


def open_player(tag):
    st.switch_page("views/player.py", query_params={"player": app.clean_tag(tag)})


def open_clan(tag):
    st.switch_page("views/clan.py", query_params={"clan": app.clean_tag(tag)})


def row(icon, name, note, tag, action, scope, value="", rank=None):
    """A whole-row button: the real button is stretched over the content."""
    with st.container(key=f"row-{scope}-{app.clean_tag(tag)}", gap=None):
        rank_html = f'<div class="rank">{int(rank)}</div>' if rank else ""
        value_html = f'<div class="value">{escape(value)}</div>' if value else ""
        st.html(
            f'<div class="row">{rank_html}{icon}<div class="who"><div class="name">{escape(name)}'
            f'</div><div class="note">{escape(note)}</div></div>{value_html}</div>'
        )
        if st.button(f"Open {name}", key=f"open-{scope}-{app.clean_tag(tag)}"):
            action(tag)


def player_note(player):
    clan = (player.get("clan") or {}).get("name")
    league = (player.get("leagueTier") or player.get("league") or {}).get("name", "Unranked")
    if clan:
        return f"{league}, {clan}"
    # Some boards list only a clan tag, so the name is unknown rather than missing.
    return league if player.get("clan_tag") else f"{league}, no clan"


def bar_chart(x, y, colour, hover, key, height=300, tick_format=None, axis_type="date"):
    figure = go.Figure(
        go.Bar(
            x=x,
            y=y,
            marker={"color": colour, "cornerradius": 4},
            hovertemplate=hover + "<extra></extra>",
        )
    )
    figure.update_layout(
        height=height,
        bargap=0.35,
        margin={"l": 0, "r": 0, "t": 8, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Rubik, sans-serif", "color": MUTED, "size": 13},
        hoverlabel={"bgcolor": "#2f2460", "bordercolor": "#5a48a3", "font": {"color": "#fff"}},
        dragmode=False,
        xaxis={"type": axis_type, "showgrid": False, "linecolor": GRID, "tickformat": tick_format, "automargin": True, "fixedrange": True},
        yaxis={
            "gridcolor": GRID,
            "zeroline": False,
            "automargin": True,
            "fixedrange": True,
            "nticks": 5,
            "rangemode": "tozero",
            "exponentformat": "SI",
        },
    )
    st.plotly_chart(figure, theme=None, key=key, config={"displayModeBar": False})


def service_down(key):
    """Shown when the stats service does not answer."""
    with st.container(key="empty", horizontal_alignment="center"):
        st.subheader("The stats service isn't answering", anchor=False)
        st.write("Wait a minute, then try again. You can also look around with a sample player.")
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button("Try again", type="primary", key=f"{key}-retry"):
                st.rerun()
            if st.button("Open sample player", key=f"{key}-sample"):
                open_player(app.SAMPLE_TAG)


def not_found(kind):
    with st.container(key="empty", horizontal_alignment="center"):
        st.subheader(f"No {kind} has that tag", anchor=False)
        st.write(f"Check the tag in the game, or search for the {kind} by name.")
        if st.button("Go to search", type="primary", key="missing-search"):
            st.switch_page("views/search.py")


def footer():
    st.html(
        '<footer class="footer">Stats by <a href="https://api.clashk.ing">ClashKing</a> '
        "(creator code ClashKing), collected by polling the official game API, so some may be missing. "
        "This material is unofficial and is not endorsed by Supercell. For more information see "
        '<a href="https://supercell.com/en/fan-content-policy/">Supercell\'s Fan Content Policy</a>.'
        "</footer>"
    )
