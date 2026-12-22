from datetime import datetime, timezone
from html import escape

import streamlit as st

import app
import ui

METRICS = {
    "Gold": ("gold", "#d9a02b"),
    "Elixir": ("elixir", "#c45cff"),
    "Dark elixir": ("darkElixir", "#7f7bf0"),
    "Donations": ("donated", "#2fa37c"),
}
ATTACKS = ("farmingAttacks", "rankedAttacks", "legendAttacks")


def war_result(war):
    ends = datetime.strptime(war["endTime"], "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)
    if ends > datetime.now(timezone.utc):
        return "In progress", "live", ends
    ours, theirs = (
        (side["stars"], side["destructionPercentage"]) for side in (war["clan"], war["opponent"])
    )
    if ours == theirs:
        return "Draw", "draw", ends
    return ("Won", "won", ends) if ours > theirs else ("Lost", "lost", ends)


def stars(count):
    return (
        f'<span class="stars" role="img" aria-label="{count} of 3 stars">'
        f'{"★" * count}<i>{"★" * (3 - count)}</i></span>'
    )


def show_activity(activity):
    st.header("Last 30 days", anchor=False)
    if activity is None:
        st.info("Activity didn't load. Refresh the page to try again.")
        return
    attacks = sum(int(activity[field]) for field in ATTACKS)
    totals = {label: int(activity[field]) for label, (field, _) in METRICS.items()}
    if not attacks and not any(totals.values()):
        st.info("No activity recorded for this player in the last 30 days.")
        return
    ui.stats([("Home village attacks", attacks), *((label, n) for label, n in totals.items())])
    metric = st.pills(
        "Daily", list(METRICS), default="Gold", required=True, key="metric",
        label_visibility="collapsed",
    )
    field, colour = METRICS[metric]
    days = [day["from"][:10] for day in activity["days"]]
    values = [int(day[field]) for day in activity["days"]]
    ui.bar_chart(
        days, values, colour, f"%{{x|%d %b}}<br><b>%{{y:,}}</b> {metric.lower()}",
        f"daily-{field}", height=260, tick_format="%d %b",
    )
    with st.expander("See as a table"):
        st.dataframe(
            {"Day": days, metric: values}, hide_index=True,
        )


def show_wars(wars):
    st.header("Recent wars", anchor=False)
    if wars is None:
        st.info("Wars didn't load. Refresh the page to try again.")
        return
    if not wars:
        st.info("No wars recorded for this player yet.")
        return
    attacks = [attack for war in wars for attack in war["attacks"]]
    if attacks:
        triples = sum(attack["stars"] == 3 for attack in attacks)
        average = sum(attack["stars"] for attack in attacks) / len(attacks)
        st.write(
            f"**{average:.2f} stars** per attack and a three-star on **{triples / len(attacks):.0%}** "
            f"of {len(attacks)} attacks."
        )
    cards = []
    for war in wars[:6]:
        label, state, ends = war_result(war)
        hits = "".join(stars(attack["stars"]) for attack in war["attacks"]) or "No attacks used"
        cards.append(
            f'<li class="war {state}"><div class="war-top"><b>{label}</b>'
            f'<time>{ends:%d %b %Y}</time></div>'
            f'<div class="versus">{escape(war["clan"]["name"])} '
            f'<strong>{int(war["clan"]["stars"])} : {int(war["opponent"]["stars"])}</strong> '
            f'{escape(war["opponent"]["name"])}</div>'
            f'<div class="hits"><span>Attacks</span> {hits}</div></li>'
        )
    st.html(f'<ul class="wars">{"".join(cards)}</ul>')


def duration(minutes):
    days = minutes // 1440
    if days >= 365:
        return f"{days / 365:.1f} years"
    if days >= 1:
        return "1 day" if days == 1 else f"{days} days"
    return "Under a day"


def show_clans(clans):
    if not clans:
        return
    st.header("Clan loyalty", anchor=False)
    longest = clans[0]["minutes"] or 1
    bars = "".join(
        f'<li><div><span>{escape(stay["clan"]["name"])}</span><b>{duration(stay["minutes"])}</b></div>'
        f'<div class="track"><div style="width:{max(2, stay["minutes"] / longest * 100):.0f}%"></div>'
        "</div></li>"
        for stay in clans[:5]
    )
    st.html(f'<ol class="stays">{bars}</ol>')
    if len(clans) > 5:
        st.caption(f"Plus {len(clans) - 5} other clans.")


tag = st.query_params.get("player", "")
try:
    with st.spinner("Scouting the village"):
        data = app.player(tag) if tag else None
except app.ApiError:
    ui.service_down("player")
    st.stop()
if data is None:
    ui.not_found("player")
    st.stop()

profile = data["profile"]
clan = profile.get("clan") or {}

if app.clean_tag(tag) == app.SAMPLE_TAG:
    st.warning("This is a made-up sample player, not live data.", icon=":material/science:")

with st.container(key="player-hero"):
    st.html(
        f'<div class="profile">{ui.town_hall(profile.get("townHallLevel"))}<div>'
        f'<h1>{escape(profile["name"])}</h1><p>{escape(ui.player_note(profile))}</p>'
        f'<p class="tag">{escape(profile["tag"])}</p></div></div>'
    )
    if clan.get("tag") and app.clean_tag(tag) != app.SAMPLE_TAG:
        if st.button(f"See clan {clan['name']}", icon=":material/shield:", key="see-clan"):
            ui.open_clan(clan["tag"])

show_activity(data["activity"])
war_column, clan_column = st.columns([1.6, 1], gap="large")
with war_column:
    show_wars(data["wars"])
with clan_column:
    show_clans(sorted(data["clans"] or [], key=lambda stay: -stay["minutes"]))
