"""
Whale & Dolphin Tracker Dashboard — Streamlit dashboard
Run:  streamlit run app.py
"""
import base64
import html
import json
import os
import re

import folium
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

import data as d
import whale_regions as R   # region boundaries (named so it can't clash with other "regions" modules)

st.set_page_config(page_title="Whale & Dolphin Tracker Dashboard", layout="wide", initial_sidebar_state="collapsed")

GLOBAL = "Global"
DEEP, TEAL, SEAFOAM, MIST, SAND, CORAL = "#0E4D64", "#1B7F8C", "#4FB0A5", "#9FD3C7", "#E0A458", "#C8553D"
OCEAN = [DEEP, TEAL, SEAFOAM, SAND, CORAL, "#6C5B7B", "#355C7D", MIST, "#99B898"]
HEAT = ["#F2F7F8", MIST, TEAL, DEEP]
px.defaults.color_discrete_sequence = OCEAN
PLOT_CFG = {"displayModeBar": False}

st.markdown("""
<style>
html {font-size: 14px;}
.block-container, [data-testid="stMainBlockContainer"] {padding: calc(104px + 40px) 4.5rem 2rem calc(300px + 3rem); max-width: 100%;}
[data-testid="stVerticalBlock"] {gap: 0.55rem;}
[class*="st-key-card"] {background:#FFFFFF; border:1px solid #DCE7EA; border-radius:10px; padding:14px 16px 14px;}
[class*="st-key-card"] [data-testid="stVerticalBlock"] {gap: 0.5rem;}
[class*="st-key-card"] [data-testid="stMarkdownContainer"] p {margin-bottom: 0;}
.card-head {padding: 0 0 10px; line-height: 1.35;}
.card-title {font-size:0.92rem; font-weight:600; color:#12303B;}
.card-sub {color:#5B7680; font-size:0.74rem; line-height:1.35; margin:2px 0 0;}
[class*="st-key-card_kpi"] {padding:12px 16px 10px;}
[class*="st-key-card_kpi"] [data-testid="stMetricValue"] {font-size:1.4rem; color:#0E4D64;}
[class*="st-key-card_kpi"] [data-testid="stMetricLabel"] p {font-size:0.76rem; color:#5B7680;}
[class*="st-key-card_kpi"] [data-testid="stMetricDelta"] {font-size:0.72rem;}
.scope {color:#5B7680; font-size:0.82rem; margin:0.25rem 0 0;}
h1 {font-size:1.35rem !important; padding:0 !important;}
.snap {display:grid; grid-template-columns:1fr 1fr; gap:12px 14px; padding:0 0 14px;}
.snap span {display:block; color:#5B7680; font-size:0.72rem;}
.snap b {display:block; color:#0E4D64; font-size:1.05rem; font-weight:600; line-height:1.25;
         overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
/* Left panel: "Encounter Search". It's our own fixed container rather than Streamlit's sidebar,
   so it always sits under the blue header and can't be collapsed. */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] {display:none !important;}
.st-key-sidepanel {position:fixed !important; top:104px; left:0; bottom:0; width:300px !important;
                   z-index:900; overflow-y:auto; box-sizing:border-box; padding:16px 18px 24px;
                   background:#FFFFFF; border-right:1px solid #DCE7EA;
                   box-shadow:4px 0 16px rgba(6,26,48,0.10);}
.st-key-sidepanel [data-testid="stVerticalBlock"] {gap:0.6rem;}
.st-key-sidepanel [data-baseweb="select"] > div {background:#FFFFFF !important;
                                                 border:1px solid #C9D3D7 !important;}
.sb-title {font-size:1.2rem; color:#3E4F57; text-align:center; font-weight:500; margin:0 0 4px;}
/* Date / Location boxes drawn like a form fieldset: the label sits on the top border line */
.st-key-sb_date_box, .st-key-sb_loc_box {border:1px solid #D5DEE2; border-radius:6px;
                                         padding:12px 14px 14px; margin-top:14px; overflow:visible;}
.sb-legend {display:inline-block; position:relative; margin:-22px 0 10px -6px; padding:0 6px;
            background:#FFFFFF; font-size:0.9rem; font-weight:400; color:#5B7680; line-height:20px;}
.st-key-sb_reset button {color:#C8553D !important;}
/* Page background: one smooth gradient, light blue at the top to dark navy at the bottom */
[data-testid="stApp"] {background: #06142C;}   /* matches the bottom colour, so the page end blends in */
.block-container, [data-testid="stMainBlockContainer"] {
  min-height: 100vh;
  background: linear-gradient(180deg, #CFE9F7 0%, #A8D5EE 14%, #78B9DF 28%, #4A97C8 42%,
                              #2A74AA 56%, #1A5487 70%, #113964 84%, #06142C 100%);
}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {background: transparent;}
[data-testid="stAppViewContainer"], [data-testid="stMain"] {overflow-x: hidden;}
.brand {display:flex; align-items:center; gap:14px; flex-wrap:nowrap; padding:0 0 4px; min-width:0;}
/* Header bar: full width, flush with the top and sides, dark blue */
/* Header bar: fixed across the full top of the window, above the sidebar */
.st-key-header {background: linear-gradient(180deg, #1E5F8F 0%, #12446F 45%, #0B3358 100%);
                position: fixed !important; top: 0; left: 0; right: 0; z-index: 999;
                width: 100vw !important; max-width: 100vw; height: 104px; box-sizing: border-box;
                margin: 0 !important; padding: 30px 4.5rem 0; border-radius: 0;
                box-shadow: 0 6px 20px rgba(6,26,48,0.25);}
.st-key-header [data-baseweb="select"] > div {background: rgba(255,255,255,0.12) !important;
                                              border-color: rgba(255,255,255,0.25) !important;}
.st-key-header [data-baseweb="select"] > div:hover {background: rgba(255,255,255,0.2) !important;}
.st-key-header [data-baseweb="select"] div, .st-key-header [data-baseweb="select"] input,
.st-key-header [data-baseweb="select"] svg {color: #FFFFFF !important; fill: #FFFFFF !important;}
/* No Streamlit toolbar in the top-right: hides Fork / Share / GitHub and the ⋮ menu
   (Rerun, Settings, Print, Record a screencast, Clear cache...) */
[data-testid="stToolbar"], [data-testid="stToolbarActions"], [data-testid="stMainMenu"], #MainMenu,
[data-testid="stAppDeployButton"] {display:none !important;}
.brand-logo {height:56px; width:auto; display:block;}   /* Pacific Whale Foundation logo */
.brand-divider {width:1px; height:38px; background:rgba(255,255,255,0.35);}
.brand-logo, .brand-divider {flex-shrink:0;}
/* Whale & Dolphin Tracker logo: first in the header, then the Pacific Whale Foundation logo */
.brand-logo-right {height:42px; width:auto; display:block; flex-shrink:0;
                   position:relative; top:3px; left:0px;
                   filter:brightness(0) invert(1);}   /* shown in white so it stands out on the dark blue */
.summary {color:#C9DAE7; font-size:1.15rem; line-height:1.4; white-space:nowrap; overflow:hidden;
          text-overflow:ellipsis; min-width:0;}
.summary b {color:#FFFFFF; font-weight:700;}
.summary-dot {margin:0 12px; color:rgba(255,255,255,0.4);}
/* "About" on the right end of the header line; hover (or tab to it) to see the story */
.st-key-header [data-testid="stElementContainer"], .st-key-header [data-testid="stMarkdown"],
.st-key-header [data-testid="stMarkdownContainer"] {overflow:visible !important;}
.about {position:relative; margin-left:auto; margin-right:-30px; flex-shrink:0; padding:4px 2px; cursor:default;
        color:#C9DAE7; font-size:1.4rem; font-weight:600; letter-spacing:0.02em; outline:none;}
.about:hover, .about:focus-within {color:#FFFFFF;}
.about-pop {position:absolute; right:0; top:calc(100% + 12px); width:380px; z-index:1000;
            background:#FFFFFF; color:#12303B; font-size:0.84rem; font-weight:400; line-height:1.55;
            letter-spacing:0; padding:14px 16px; border-radius:10px; border:1px solid #DCE7EA;
            box-shadow:0 10px 30px rgba(6,26,48,0.28); white-space:normal;
            opacity:0; visibility:hidden; transform:translateY(-4px);
            transition:opacity .2s, transform .2s, visibility .2s;}
.about-pop b {display:block; color:#0E4D64; font-size:0.92rem; margin-bottom:6px;}
.about:hover .about-pop, .about:focus-within .about-pop {opacity:1; visibility:visible; transform:translateY(0);}
.st-key-header [data-testid="stWidgetLabel"] p {color: #C9DAE7 !important;}

.quote {font-size:2.4rem; font-weight:800; color:#0B2540; text-align:center; letter-spacing:0.02em;
        line-height:1.2; padding:10px 0;}
.quote-spaced {margin: 30px 0 34px;}
/* dotted trip route behind the "Make Your Trips Count" quote: start dot, winding path, finish marker */
.quote-path {background: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 600 200' preserveAspectRatio='none'><path d='M18,160 C90,150 120,70 210,88 C300,106 300,170 390,150 C470,132 470,52 582,42' fill='none' stroke='white' stroke-opacity='0.75' stroke-width='3.5' stroke-linecap='round' stroke-dasharray='0.5 13'/><circle cx='18' cy='160' r='6' fill='white' fill-opacity='0.85'/><circle cx='582' cy='42' r='8' fill='none' stroke='white' stroke-opacity='0.85' stroke-width='3'/><circle cx='582' cy='42' r='3' fill='white' fill-opacity='0.85'/></svg>") center / 100% 100% no-repeat; padding: 34px 0;}
/* photo beside the map, with the permit line underneath */
.side-img {display: block; width: 100%; height: 205px; object-fit: cover; border-radius: 10px;
           border: 1px solid rgba(255,255,255,0.6); box-shadow: 0 6px 18px rgba(6,26,48,0.22);}
.side-img-missing {display: flex; align-items: center; justify-content: center; color: #FFFFFF;
                   background: rgba(255,255,255,0.15); font-size: 0.8rem;}
.permit {font-size: 0.68rem; line-height: 1.3; color: rgba(255,255,255,0.9); text-align: center;
         margin-top: 6px; text-shadow: 0 1px 4px rgba(6,26,48,0.45);}
.quote-on-blue {color:#FFFFFF; text-shadow:0 2px 12px rgba(6,52,90,0.45);}
/* Dropdowns: see-through blue tint instead of solid white/grey */
[data-baseweb="select"] > div {background: rgba(42,120,174,0.12) !important;
                               border: 1px solid rgba(11,37,64,0.14) !important; border-radius: 8px !important;}
[data-baseweb="select"] > div:hover {background: rgba(42,120,174,0.2) !important;}
.st-key-kpi_row {margin-bottom: 22px;}
/* "Tips" box in the side panel, under Reset / Search */
.tips {background:#F2F7F8; border:1px solid #DCE7EA; border-radius:8px; padding:10px 12px 8px;
       margin-top:18px; font-size:0.8rem; line-height:1.45; color:#12303B;}
.tips-title {font-weight:600; color:#0E4D64; margin:0 0 4px;}
.tips ul {margin:0; padding-left:16px;}
.tips li {margin:0 0 4px;}
/* Swimming whale: starts parked top-right; the script below moves it and bounces it off the edges */
.whale-swim {position: fixed; top: 120px; right: 28px; z-index: 50; cursor: pointer; will-change: left, top;}
.whale-bob {animation: whale-bob 4s ease-in-out infinite;}
/* shown at its real size (never stretched bigger), so it stays sharp */
.whale-swim img {display: block; width: auto; height: auto; max-width: 220px; zoom: 0.7;}  /* 0.7 = 70% size */
[class*="st-key-card"] {transition: box-shadow .3s ease, border-color .3s ease;}
[class*="st-key-card"].Humphrey-highlight {border-color: #4FB0A5 !important;
    box-shadow: 0 0 0 3px rgba(79,176,165,0.55), 0 0 26px rgba(79,176,165,0.45) !important;}
/* Tables stay the size we set: hide the drag-to-resize handles on their edges and corner */
[data-testid="stDataFrameResizable"] div[style*="row-resize"],
[data-testid="stDataFrameResizable"] div[style*="col-resize"],
[data-testid="stDataFrameResizable"] div[style*="se-resize"],
[data-testid="stDataFrameResizable"] div[style*="ns-resize"],
[data-testid="stDataFrameResizable"] div[style*="ew-resize"],
[data-testid="stDataFrameResizable"] div[style*="nwse-resize"] {display: none !important; pointer-events: none !important;}
/* No fullscreen (enlarge) button on tables and charts */
[data-testid="stElementToolbar"] button[aria-label*="ullscreen" i],
[data-testid="stElementToolbar"] button[title*="ullscreen" i],
[data-testid="stElementToolbarButton"]:has(button[aria-label*="ullscreen" i]),
[data-testid="stElementToolbarButton"]:has(button[title*="ullscreen" i]) {display: none !important;}
.Humphrey-dock {position: fixed; left: -9999px; top: -9999px; z-index: 49; cursor: pointer;
               box-sizing: border-box; border-radius: 18px;
               background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.55);
               box-shadow: 0 6px 22px rgba(6,26,48,0.18), inset 0 1px 0 rgba(255,255,255,0.5);
               backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
               transition: background .25s, opacity .25s;}
.Humphrey-dock:hover {background: rgba(255,255,255,0.3);}
.Humphrey-dock span {position: absolute; left: 0; right: 0; bottom: 5px; text-align: center;
                   font-size: 0.85rem; font-weight: 600; letter-spacing: 0.04em; color: #0E4D64; opacity: 0.75;}
.Humphrey-dock.empty {background: rgba(255,255,255,0.10); opacity: 0.7;}   /* his empty home while he's out */
.Humphrey-lock {position: fixed; left: -9999px; top: -9999px; z-index: 51; width: 24px; height: 24px;
               padding: 0; border-radius: 50%; border: 1px solid rgba(14,77,100,0.25); cursor: pointer;
               display: flex; align-items: center; justify-content: center;
               background: rgba(255,255,255,0.85); color: #5B7680;
               box-shadow: 0 2px 8px rgba(6,26,48,0.2); transition: background .2s, color .2s;}
.Humphrey-lock:hover {background: #FFFFFF; color: #0E4D64;}
.Humphrey-lock.on {background: #0E4D64; color: #FFFFFF; border-color: #0E4D64;}
.Humphrey-bubble {position: fixed; left: -9999px; top: -9999px; z-index: 60; max-width: 250px;
                 background: #FFFFFF; color: #12303B; font-size: 0.82rem; line-height: 1.4;
                 padding: 9px 12px; border-radius: 12px; border: 1px solid #DCE7EA;
                 box-shadow: 0 8px 24px rgba(6,26,48,0.25); pointer-events: none;
                 opacity: 0; transform: translateY(6px); transition: opacity .25s, transform .25s;}
.Humphrey-bubble.show {opacity: 1; transform: translateY(0);}
.Humphrey-bubble b {color: #0E4D64;}
@keyframes whale-bob {0%, 100% {transform: translateY(0);} 50% {transform: translateY(-12px);}}
@media (prefers-reduced-motion: reduce) {.whale-bob {animation: none;}}
.st-key-more_btn button {background:#FFFFFF; border:1px solid #DCE7EA; border-radius:10px; min-height:2.4rem;}
.st-key-more_btn button:hover {border-color:#1B7F8C; color:#1B7F8C;}
.st-key-more_btn [data-testid="stIconMaterial"] {font-size:1.8rem;}
/* "Species: ..." tag on the charts that follow the header Species filter */
.sp-tag {color:#8AA0A8; font-size:0.74rem; line-height:1.4; margin:0 0 8px;}
.sp-tag b {font-weight:500; color:#6B848D;}
/* The four charts in the two rows under the quote: same card height, so each row lines up */
.st-key-card_activity, .st-key-card_species_list, .st-key-card_curve, .st-key-card_group {min-height:320px;}
/* The three cards under the arrow: same height */
.st-key-card_hot, .st-key-card_shift, .st-key-card_calf {min-height:316px;}
/* Top 5 Species table: plain HTML (always sorted by sightings, no menus), scrolls sideways if narrow */
.sptab-wrap {overflow-x:auto; border:1px solid #E3E9EC; border-radius:8px;}
.sptab-wrap .xtab td, .sptab-wrap .xtab th {padding:6px 10px;}
.spark {display:block;}
/* Static tables under the arrow: scroll inside, header stays put, only the Year order can change */
.xtab-wrap {overflow-y:auto; border:1px solid #E3E9EC; border-radius:8px;}
.xtab {width:100%; border-collapse:collapse; font-size:0.84rem; color:#12303B;}
.xtab th {position:sticky; top:0; background:#F2F6F7; text-align:left; font-weight:500; color:#5B7680;
          padding:7px 10px; border-bottom:1px solid #E3E9EC; white-space:nowrap;}
.xtab td {padding:7px 10px; border-bottom:1px solid #EEF2F4; white-space:nowrap;}
.xtab tr:last-child td {border-bottom:none;}
.xtab th.num, .xtab td.num {text-align:right;}
.xtab th.year-sort {cursor:pointer; user-select:none;}
.xtab th.year-sort:hover {color:#0E4D64;}
.xtab .bar {display:inline-block; vertical-align:middle; width:60px; height:6px; border-radius:3px;
            background:#E3EEF0; margin-right:8px; overflow:hidden;}
.xtab .bar i {display:block; height:100%; background:#1B7F8C;}
/* Top 5 contributors and Sightings by month (either side of the map): same height */
.st-key-card_contrib, .st-key-card_season {min-height:258px;}
/* Top 5 contributors (last 12 months): rank + username + sightings */
.ctab td.rk, .ctab th.rk {width:42px; color:#5B7680;}
.ctab {width:100%; border-collapse:collapse; font-size:0.86rem; color:#12303B;}
.ctab th {text-align:left; font-weight:500; color:#5B7680; padding:6px 8px 8px; border-bottom:1px solid #E3E9EC;}
.ctab td {padding:7px 8px; border-bottom:1px solid #E3E9EC;}
.ctab tr:last-child td {border-bottom:none;}
.ctab th.num, .ctab td.num {text-align:right;}
/* "Download the app" section at the bottom (sits on the page's own dark blue) */
.dl {margin:70px 0 20px; color:#FFFFFF;}
.dl-title {text-align:center; font-size:3.4rem; font-weight:800; line-height:1.1; letter-spacing:0.02em;
           margin:0 0 46px;}
.dl-title .outline {color:transparent; -webkit-text-stroke:1.5px #FFFFFF; font-weight:500;}
.dl-row {display:flex; align-items:center; justify-content:center; gap:60px; flex-wrap:wrap;}
.dl-logo {width:130px; height:auto; display:block; flex-shrink:0;}
.dl-text {font-size:1.15rem; line-height:1.5; margin:0 0 20px; color:#FFFFFF;}
.dl-badges {display:flex; gap:14px; align-items:center; flex-wrap:wrap;}
.dl-badges a {display:block; line-height:0;}
.dl-badges img {height:48px; width:auto; display:block;}
.dl-badges a.badge-apple {background:#000000; border-radius:8px; min-height:48px; min-width:144px;
                          display:flex; align-items:center; justify-content:center; text-decoration:none;}
.dl-badges a.badge-apple img {color:#FFFFFF; font-size:0.85rem; font-weight:600; line-height:1.2;
                              text-align:center;}   /* styles the fallback text if the image fails */
</style>
""", unsafe_allow_html=True)


ABOUT_TEXT = ("Whale & Dolphin Tracker originated from the realization that tour operators often spend more "
              "time at sea than researchers do. In the 1990s, we began data collection using paper datasheets and "
              "trained captains who recorded all their daily sightings. This then evolved to a mobile application "
              "allowing members of the public from all over the world to participate in citizen science by "
              "recording sightings of marine mammals. Contributors are now able to use their mobile phone to "
              "record the GPS location of the animals, group size, observed behaviors, as well as upload any "
              "photos they may have taken! This dashboard presents opportunistic data collected by community "
              "scientists from the Whale & Dolphin Tracker app.")


# ── Helpers ──────────────────────────────────────────────────────────────────
def card(key, title=None, sub=None):
    c = st.container(key=f"card_{key}")
    if title or sub:
        t = f"<div class='card-title'>{html.escape(title)}</div>" if title else ""
        s_ = f"<div class='card-sub'>{sub}</div>" if sub else ""
        c.markdown(f"<div class='card-head'>{t}{s_}</div>", unsafe_allow_html=True)
    return c


AXIS_FONT = dict(size=11, color="#0B2233")   # axis titles
TICK_FONT = dict(size=11, color="#0B2233")   # months / numbers along the axes


def style(fig, h=280, legend=False, x=None, y=None):
    fig.update_layout(height=h, margin=dict(l=4, r=4, t=6, b=4), title_text="",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="-apple-system, Segoe UI, Inter, sans-serif", size=11, color="#0B2233"),
                      showlegend=legend, legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
                      hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(showgrid=False, title_text=x or "", title_font=AXIS_FONT, title_standoff=14,
                     tickfont=TICK_FONT, linecolor="#B7C7CF", automargin=True)
    fig.update_yaxes(gridcolor="#EAF1F3", title_text=y or "", title_font=AXIS_FONT, title_standoff=14,
                     tickfont=TICK_FONT, zeroline=False, automargin=True)
    fig.update_layout(legend_font=dict(color="#0B2233", size=11))
    return fig


def sparkline(series, color=TEAL, h=40, axes=False, x=None, y=None):
    fig = go.Figure(go.Scatter(x=series.index, y=series.values, mode="lines", fill="tozeroy",
                               line=dict(color=color, width=2), fillcolor="rgba(79,176,165,0.18)",
                               hovertemplate="%{x|%b %Y}: %{y:,.0f}<extra></extra>"))
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    if axes:   # small month labels along the bottom and counts up the side
        fig.update_layout(margin=dict(l=52, r=10, t=6, b=42),
                          font=dict(family="-apple-system, Segoe UI, Inter, sans-serif", size=10, color="#0B2233"))
        fig.update_xaxes(visible=True, showgrid=False, linecolor="#DCE7EA", tickformat="%b %y", nticks=7, tickfont=TICK_FONT,
                         title_text=x or "", title_font=dict(size=11, color="#0B2233"), title_standoff=12,
                         automargin=True)
        fig.update_yaxes(visible=True, rangemode="tozero", gridcolor="#EAF1F3", nticks=4, zeroline=False, tickfont=TICK_FONT,
                         title_text=y or "", title_font=dict(size=11, color="#0B2233"), title_standoff=12,
                         automargin=True)
    else:
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False, rangemode="tozero")
    return fig


def logo_html(divider=True):
    """Logo from logo.svg or logo.png next to this file (white version suits the dark header)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name, mime in (("logo.svg", "image/svg+xml"), ("logo.png", "image/png")):
        path = os.path.join(here, name)
        if os.path.exists(path):
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return (f"<img class='brand-logo' src='data:{mime};base64,{b64}' alt='Pacific Whale Foundation'>"
                    + ("<span class='brand-divider'></span>" if divider else ""))
    return ""


WDT_LOGO_FILES = ("WDTlogo.png", "WDTLogo.png", "wdtlogo.png", "WDTlogo.PNG")      # bottom "download the app"
WDT_HEADER_LOGO_FILES = ("WDT_logo.png", "WDT_Logo.png", "wdt_logo.png", "WDT_logo.PNG") + WDT_LOGO_FILES


def wdt_logo_html(cls="brand-logo-right", names=WDT_LOGO_FILES):
    """Whale & Dolphin Tracker logo from the first of `names` found next to this file; empty if none."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name in names:
        path = os.path.join(here, name)
        if os.path.exists(path):
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f"<img class='{cls}' src='data:image/png;base64,{b64}' alt='Whale &amp; Dolphin Tracker'>"
    return ""


GOOGLE_PLAY_URL = "https://play.google.com/store/apps/details?id=org.pacificwhale.tracker"
APP_STORE_URL = ("https://itunes.apple.com/us/app/whale-and-dolphin-tracker/id1336754335"
                 "?mt=8&mc_cid=5dfd7f6e24&mc_eid=66257b110c")


def badge_src(local_names, fallback_url):
    """A store badge from a file next to app.py if there is one, else the store's official hosted badge."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name in local_names:
        path = os.path.join(here, name)
        if os.path.exists(path):
            mime = "image/svg+xml" if name.lower().endswith(".svg") else "image/png"
            with open(path, "rb") as f:
                return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"
    return fallback_url


def download_section_html():
    gp = badge_src(("googleplay.png", "googleplay.svg"),
                   "https://play.google.com/intl/en_us/badges/static/images/badges/en_badge_web_generic.png")
    ap = badge_src(("appstore.png", "appstore.svg"),
                   "https://developer.apple.com/assets/elements/badges/download-on-the-app-store.svg")
    return (
        "<div class='dl'>"
        "<div class='dl-title'>BE PART OF <span class='outline'>THE CHANGE</span></div>"
        f"<div class='dl-row'>{wdt_logo_html('dl-logo')}<div>"
        "<div class='dl-text'>Download the app from the App Store or from Google Play below</div>"
        "<div class='dl-badges'>"
        f"<a href='{html.escape(GOOGLE_PLAY_URL)}' target='_blank' rel='noopener'>"
        f"<img src='{gp}' alt='Get it on Google Play' style='height:70px;margin:-11px -10px'></a>"
        f"<a class='badge-apple' href='{html.escape(APP_STORE_URL)}' target='_blank' rel='noopener'>"
        f"<img src='{ap}' alt='Download on the App Store'></a>"
        "</div></div></div></div>")


def whale_gif_html():
    """A swimming whale from whalegif.gif (or .webp/.png) next to this file; empty if missing."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name, mime in (("whalegif.gif", "image/gif"), ("whalegif.GIF", "image/gif"),
                       ("whalegif.webp", "image/webp"), ("whalegif.png", "image/png")):
        path = os.path.join(here, name)
        if os.path.exists(path):
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return (f"<div class='whale-swim'><div class='whale-bob'>"
                    f"<img src='data:{mime};base64,{b64}' alt='Whale'></div></div>")
    return ""


def side_image_html():
    """The photo beside the map, from dashimg.JPG (or .jpg/.jpeg/.png) next to this file."""
    here = os.path.dirname(os.path.abspath(__file__))
    for name, mime in (("dashimg.JPG", "image/jpeg"), ("dashimg.jpg", "image/jpeg"),
                       ("dashimg.jpeg", "image/jpeg"), ("dashimg.JPEG", "image/jpeg"),
                       ("dashimg.png", "image/png"), ("dashimg.PNG", "image/png")):
        path = os.path.join(here, name)
        if os.path.exists(path):
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f"<img class='side-img' src='data:{mime};base64,{b64}' alt='Whale research photo'>"
    return "<div class='side-img side-img-missing'>Add dashimg.JPG next to app.py</div>"


# ── Humpback whales: split into North / South Pacific (dashboard only) ───────
HUMPBACK = "Humpback Whale"
HUMPBACK_N, HUMPBACK_S = "Humpback Whale (North Pacific)", "Humpback Whale (South Pacific)"


def in_pacific(lat, lon):
    """Rough Pacific Ocean test from position (degrees), tuned for the main whale-watching coasts."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    west = (lon >= 120) & ((lat >= -30) | (lon >= 146))   # Asia/Australia eastwards; south of 30°S only
                                                          # east of Bass Strait (Great Australian Bight = Indian)
    east_open = lon <= -100                               # Hawaii, Alaska, west coast of North America
    # Central America: a slanted line keeps the Caribbean coast (Limón, Bocas, Nicaragua) out
    central = (((lat >= 8.5) & (lat < 15) & (lon <= -82.9 - (lat - 8.5) * 0.4)) |
               ((lat >= 15) & (lat < 18) & (lon <= -91)))  # Guatemala / southern Mexico
    south_am = (lat < 8.5) & (lat >= -18) & (lon <= -77)  # Panama to Peru
    chile = (lat < -18) & (lon <= -70)                    # Chile
    return west | east_open | central | south_am | chile


def split_humpbacks(s):
    """Rename Pacific humpback sightings to a North or South Pacific species, by hemisphere.
    Humpbacks outside the Pacific (Atlantic, Indian Ocean) keep the plain name."""
    is_hb = s["species_name"].astype(str).str.strip().str.lower() == HUMPBACK.lower()
    if not is_hb.any():
        return s
    pac = is_hb & in_pacific(s["lat"], s["lon"])
    south = s["lat"] < 0
    # Pacific coast of Central America and Colombia (north of the equator) is shared: North Pacific
    # whales (Central America DPS) breed there in the northern winter, and South Pacific whales
    # breed there in the southern winter. So go by month: July-November = South Pacific.
    shared = pac & (s["lat"] >= 0) & (s["lat"] < 15) & (s["lon"] >= -92) & (s["lon"] <= -77)
    southern_season = s["ts"].dt.month.isin([7, 8, 9, 10, 11])
    south = south | (shared & southern_season)
    s = s.copy()
    s.loc[pac & ~south, "species_name"] = HUMPBACK_N
    s.loc[pac & south, "species_name"] = HUMPBACK_S
    return s


def plural(name):
    """d.plural, but keeps a bracketed population on the end: 'Humpback Whales (North Pacific)'."""
    m = re.match(r"^(.*?)\s*(\([^)]*\))$", str(name))
    return f"{d.plural(m.group(1))} {m.group(2)}" if m else d.plural(name)


def snapshot(items):
    cells = "".join(f"<div><span>{html.escape(k)}</span><b title='{html.escape(str(v))}'>{html.escape(str(v))}</b></div>"
                    for k, v in items)
    st.markdown(f"<div class='snap'>{cells}</div>", unsafe_allow_html=True)


def secret(name):
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def db_url():
    return secret("db_url")


def data_source():
    """'api' if Supabase URL + key are in secrets, 'live' for a database connection string, else 'demo'."""
    if secret("supabase_url") and secret("supabase_key"):
        return "api"
    return "live" if db_url() else "demo"


@st.cache_resource(show_spinner="Loading region boundaries (first run downloads them once)…")
def load_boundaries():
    try:
        return R.load_regions(), None
    except Exception as e:  # offline etc. — fall back to 1° grid squares
        return None, str(e)


@st.cache_resource(show_spinner="Loading coastlines (first run downloads them once)…")
def load_land():
    try:
        return R.load_land()
    except Exception:          # offline or shapely missing: keep every sighting rather than fail
        return None


@st.cache_data(ttl=3600, show_spinner="Loading sightings and trips…")   # fetch fresh data at most once an hour
def load(source: str):
    if source == "api":
        raw = d.load_api(secret("supabase_url"), secret("supabase_key"))
    elif source == "live":
        raw = d.load_db(db_url())
    else:
        raw = d.load_demo()
    s, t = d.prepare(*raw, real=(source != "demo"))
    s = split_humpbacks(s)                     # North / South Pacific humpbacks as two species
    land = load_land()
    if land is not None and len(s):            # only keep sightings on the water
        pts = s[["lat", "lon"]].round(4).drop_duplicates()
        pts["inland"] = R.inland_mask(pts["lat"], pts["lon"], land)
        s = (s.assign(_la=s["lat"].round(4), _lo=s["lon"].round(4))
              .merge(pts.rename(columns={"lat": "_la", "lon": "_lo"}), on=["_la", "_lo"], how="left"))
        s = s[~s["inland"].fillna(False).astype(bool)].drop(columns=["_la", "_lo", "inland"])
    regions, err = load_boundaries()
    if regions is None:
        regions = R.grid_regions(s["lat"], s["lon"])
    cells = s[["lat", "lon"]].round(2).drop_duplicates()
    cells["region"] = R.assign(cells["lat"], cells["lon"], regions)
    s = s.assign(_la=s["lat"].round(2), _lo=s["lon"].round(2)).merge(
        cells.rename(columns={"lat": "_la", "lon": "_lo"}), on=["_la", "_lo"], how="left").drop(columns=["_la", "_lo"])
    used = set(s["region"])
    return s, t, [r for r in regions if r["name"] in used], err


s_all, t_all, region_shapes, boundary_err = load(data_source())
shape_by_name = {r["name"]: r for r in region_shapes}
now = pd.Timestamp.now()
ss = st.session_state

PERIOD_OPTS = ["Last 12 months", *[str(y) for y in sorted(s_all["year"].unique(), reverse=True)], "All time"]
SPECIES_OPTS = s_all["species_name"].value_counts().index.tolist()
REGION_OPTS = [r for r in s_all["region"].value_counts().index if r != R.OPEN_OCEAN]
if R.OPEN_OCEAN in set(s_all["region"]):
    REGION_OPTS.append(R.OPEN_OCEAN)
REGION_COUNTS_ALL = s_all["region"].value_counts()
DATE_MODES = ["On", "Before", "After", "Between", "Preset"]
LOC_MODES = ["Whole world", "Region"]
DATA_MIN = s_all["ts"].min().date()
TODAY = now.date()

# Sidebar widgets (sb_*) can be changed freely; the dashboard only uses the "applied" copy,
# which is updated when Search is pressed (or by a map click / Reset).
DEFAULTS = {"sb_species": [], "sb_date_mode": "Preset", "sb_date": TODAY,
            "sb_range": (max(DATA_MIN, TODAY - pd.Timedelta(days=30).to_pytimedelta()), TODAY),
            "sb_preset": "All time", "sb_loc_mode": "Whole world",
            "sb_region": REGION_OPTS[0] if REGION_OPTS else None}
for k, v in DEFAULTS.items():
    ss.setdefault(k, v)
ss.setdefault("applied", {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()})


def apply_search():
    ss.applied = {k: ss.get(k, DEFAULTS[k]) for k in DEFAULTS}


def reset_search():
    for k, v in DEFAULTS.items():
        ss[k] = list(v) if isinstance(v, list) else v
    apply_search()


def set_location(region=None):
    """Used by map clicks and the map's Whole world button: changes the location and applies it."""
    if region is None:
        ss.sb_loc_mode = "Whole world"
    else:
        ss.sb_loc_mode, ss.sb_region = "Region", region
    ss.applied = {**ss.applied, "sb_loc_mode": ss.sb_loc_mode, "sb_region": ss.sb_region}


def go_global():
    set_location(None)


if "pending_region" in ss:                      # set by a map click on the previous run
    picked = ss.pop("pending_region")
    set_location(None if picked == GLOBAL else picked)

with st.container(key="sidepanel"):
    st.markdown("<div class='sb-title'>Encounter Search</div>",
                unsafe_allow_html=True)
    st.multiselect("Species", SPECIES_OPTS, key="sb_species", placeholder="Species",
                   label_visibility="collapsed")
    with st.container(key="sb_date_box"):
        st.markdown("<div class='sb-legend'>Date</div>", unsafe_allow_html=True)
        st.radio("Date", DATE_MODES, key="sb_date_mode", horizontal=True, label_visibility="collapsed")
        mode = ss.sb_date_mode
        if mode == "Preset":
            st.selectbox("Preset", PERIOD_OPTS, key="sb_preset", label_visibility="collapsed")
        elif mode == "Between":
            st.date_input("Dates", key="sb_range", min_value=DATA_MIN, max_value=TODAY,
                          format="MM/DD/YYYY", label_visibility="collapsed")
        else:
            st.date_input("Date", key="sb_date", min_value=DATA_MIN, max_value=TODAY,
                          format="MM/DD/YYYY", label_visibility="collapsed")
    with st.container(key="sb_loc_box"):
        st.markdown("<div class='sb-legend'>Location</div>", unsafe_allow_html=True)
        st.radio("Location", LOC_MODES, key="sb_loc_mode", label_visibility="collapsed")
        st.selectbox("Region", REGION_OPTS, key="sb_region", label_visibility="collapsed",
                     disabled=ss.sb_loc_mode != "Region", placeholder="Location e.g. California",
                     format_func=lambda r: f"{r}  ({int(REGION_COUNTS_ALL.get(r, 0)):,})")
    b1, b2 = st.columns(2)
    b1.button("Reset", key="sb_reset", on_click=reset_search, use_container_width=True)
    b2.button("Search", key="sb_search", on_click=apply_search, use_container_width=True)
    st.markdown("<div class='tips'><div class='tips-title'>Tips</div><ul>"
                "<li>Hover over any chart for exact numbers.</li>"
                "<li>On most charts, click and drag to zoom in. Double-click to zoom back out.</li>"
                "<li>Click a region on the map to see its stats.</li>"
                "<li>Click any card to hear a fact from Humphrey.</li></ul></div>", unsafe_allow_html=True)

A = ss.applied


# ── Header: title + filters ──────────────────────────────────────────────────
header_box = st.container(key="header")
brand_slot = header_box.empty()
who = "Everyone"            # no contributor filter; the contributor tables below are fixed
sp_filter = list(A["sb_species"])

# Date range from the sidebar
day = pd.Timedelta(days=1)
data_min_ts, tomorrow = s_all["ts"].min().normalize(), now.normalize() + day
fmt = lambda x: pd.Timestamp(x).strftime("%b %d, %Y").replace(" 0", " ")
mode = A["sb_date_mode"]
if mode == "Preset":
    window = A["sb_preset"]
    if window == "Last 12 months":
        start, end = (now - pd.DateOffset(years=1)).normalize(), now
        prev = (start - pd.DateOffset(years=1), start)
    elif window == "All time":
        start, end, prev = data_min_ts, tomorrow, None
    else:
        y = int(window)
        start, end = pd.Timestamp(y, 1, 1), pd.Timestamp(y + 1, 1, 1)
        prev = (pd.Timestamp(y - 1, 1, 1), start)
else:
    if mode == "Between":
        rng = A["sb_range"] if isinstance(A["sb_range"], (list, tuple)) else (A["sb_range"],)
        a_ = pd.Timestamp(rng[0]); b_ = pd.Timestamp(rng[-1])
        start, end, window = a_, b_ + day, f"{fmt(a_)} to {fmt(b_)}"
    else:
        d0 = pd.Timestamp(A["sb_date"])
        if mode == "On":
            start, end, window = d0, d0 + day, f"On {fmt(d0)}"
        elif mode == "Before":
            start, end, window = data_min_ts, d0, f"Before {fmt(d0)}"
        else:   # After
            start, end, window = d0 + day, tomorrow, f"After {fmt(d0)}"
    length = end - start
    prev = None if mode == "Before" or length <= pd.Timedelta(0) else (start - length, start)
hist_start, hist_end = s_all["ts"].min(), now + pd.Timedelta(days=1)

# Location from the sidebar
region_sel = A["sb_region"] if A["sb_loc_mode"] == "Region" and A["sb_region"] in REGION_OPTS else None


s, t = s_all, t_all
if sp_filter:
    s = s[s["species_name"].isin(sp_filter)]
if who != "Everyone":
    s, t = s[s["contributor"] == who], t[t["contributor"] == who]
follow = bool(sp_filter)
s_period, t_period = d.slice_data(s, t, start, end, tracks_follow_sightings=follow)
region_counts = s_period["region"].value_counts()

kpi_row = st.container(key="kpi_row")
left, center, right = st.columns([3, 4, 3])

# ── Center: region search + choropleth map ───────────────────────────────────
with center:
    with card("map"):
        st.markdown(f"<div class='card-title'>{html.escape(region_sel or 'Whole world')}</div>",
                    unsafe_allow_html=True)

        # Starts on the whole world; zoom 1 is needed so the full map fits inside the card
        m = folium.Map(location=[15, 0], zoom_start=1, tiles=None, world_copy_jump=True, min_zoom=1,
                       control_scale=True)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri — GEBCO, NOAA, Garmin, HERE and other contributors",
            name="Ocean", max_native_zoom=10, max_zoom=18).add_to(m)
        gj = R.to_geojson(region_shapes, region_counts, region_sel)
        vmax = np.log1p(max(1, region_counts.drop(R.OPEN_OCEAN, errors="ignore").max() if len(region_counts) else 1))
        scale = px.colors.sample_colorscale([[0, MIST], [0.5, TEAL], [1, DEEP]], 101)

        def region_style(feat):
            p = feat["properties"]
            colour = scale[int(round(100 * np.log1p(p["sightings"]) / vmax))]
            if p["selected"]:
                return {"fillColor": colour, "color": CORAL, "weight": 3, "fillOpacity": 0.8}
            return {"fillColor": colour, "color": "#FFFFFF", "weight": 1,
                    "fillOpacity": 0.3 if region_sel else 0.7}

        if gj["features"]:
            folium.GeoJson(gj, name="Regions", style_function=region_style,
                           highlight_function=lambda f: {"weight": 3, "color": DEEP, "fillOpacity": 0.85},
                           tooltip=folium.GeoJsonTooltip(fields=["region", "sightings"],
                                                         aliases=["", "Sightings"], localize=True)).add_to(m)
        if region_sel in shape_by_name:
            x0, y0, x1, y1 = shape_by_name[region_sel]["bbox"]
            m.fit_bounds([[y0, x0], [y1, x1]], padding=(20, 20))
        else:                                   # Whole world: fit every continent in the card
            m.fit_bounds([[-58, -180], [78, 180]])

        map_key = f"map_{region_sel or GLOBAL}"
        map_state = st_folium(m, key=map_key, height=400, use_container_width=True,
                              returned_objects=["last_active_drawing"])
        clicked = ((map_state or {}).get("last_active_drawing") or {}).get("properties", {}).get("region")
        if clicked and ss.get("last_click") != (map_key, clicked):
            ss.last_click = (map_key, clicked)
            ss.pending_region = GLOBAL if clicked == region_sel else clicked
            st.rerun()
        st.markdown("<div class='card-sub' style='padding-bottom:6px'>Click a region, or pick one in the sidebar, to see its "
                    "stats. Click it again, or choose Whole world in the sidebar, to go back.</div>", unsafe_allow_html=True)
        if boundary_err:
            st.caption("Couldn't download region boundaries, so 1° squares are shown instead.")

is_global = region_sel is None
short_name = GLOBAL if is_global else region_sel.split(",")[0]
s_reg = s if is_global else s[s["region"] == region_sel]
follow_r = follow or not is_global
s_scope, t_scope = d.slice_data(s_reg, t, start, end, tracks_follow_sightings=follow_r)
s_hist, t_hist = d.slice_data(s_reg, t, hist_start, hist_end, tracks_follow_sightings=follow_r)
s_hist_all = d.slice_data(s, t, hist_start, hist_end)[0]

# Same region + contributor, but ignoring the Species filter. Used for "how many different species"
# counts, which would otherwise just show 1 (or 2...) every month when species are filtered.
s_nosp = s_all if who == "Everyone" else s_all[s_all["contributor"] == who]
t_nosp = t_all if who == "Everyone" else t_all[t_all["contributor"] == who]
s_nosp_reg = s_nosp if is_global else s_nosp[s_nosp["region"] == region_sel]
s_hist_nosp, t_hist_nosp = d.slice_data(s_nosp_reg, t_nosp, hist_start, hist_end,
                                        tracks_follow_sightings=not is_global)


def scope_text(main, period=False, region=True):
    """Short chart subtitle: the main text, plus only the filters that are actually narrowing it
    (a picked region or contributor, and the Period for charts that use it). Species is shown
    separately by the small "Species:" line, so it's left out here."""
    bits = [main]
    if region and not is_global:
        bits.append(short_name)
    if who != "Everyone":
        bits.append(who)
    if period:
        bits.append(window)
    return html.escape(" · ".join(bits))

# ── Header: logo + one-line summary (replaces the old Global view box) ───────
rc = region_counts.drop(R.OPEN_OCEAN, errors="ignore")
esc = html.escape
if is_global:
    top_r = rc.index[0].split(",")[0] if len(rc) else "—"
    parts = ["<b>Global</b>",
             f"<b>{len(rc):,}</b> regions with sightings",
             f"Top region <b>{esc(top_r)}</b>",
             f"<b>{t_period['track_id'].nunique():,}</b> total trips",
             f"<b>{s_period['creator'].nunique():,}</b> contributors"]
else:
    rank = (list(rc.index).index(region_sel) + 1) if region_sel in rc.index else None
    first = s_hist["ts"].min()
    top_sp = s_scope["species_name"].mode().iat[0] if len(s_scope) else "—"
    parts = [f"<b>{esc(short_name)}</b>",
             f"<b>{t_scope['track_id'].nunique():,}</b> total trips",
             f"Ranked <b>#{rank}</b> of {len(rc)}" if rank else "Not ranked",
             f"Top species <b>{esc(top_sp)}</b>",
             f"First sighting <b>{first.strftime('%b %Y') if pd.notna(first) else '—'}</b>"]
summary = "<span class='summary-dot'>·</span>".join(parts)
tooltip = esc(re.sub(r"<[^>]+>", "", " · ".join(parts)))   # plain text shown on hover
brand_slot.markdown(f"<div class='brand'>{wdt_logo_html(names=WDT_HEADER_LOGO_FILES)}{logo_html(divider=False)}"
                    f"<span class='brand-divider'></span><div class='summary' title='{tooltip}'>"
                    f"{summary}</div>"
                    f"<div class='about' tabindex='0'>About<div class='about-pop'>"
                    f"<b>About Whale &amp; Dolphin Tracker</b>{html.escape(ABOUT_TEXT)}</div></div>"
                    f"</div>", unsafe_allow_html=True)


# ── KPI strip ────────────────────────────────────────────────────────────────
cur = d.kpis(s_scope, t_scope)
old = d.kpis(*d.slice_data(s_reg, t, *prev, tracks_follow_sightings=follow_r)) if prev else None
ms = d.monthly_series(s_scope, t_scope, start, end)


def delta(k):
    if not old or old[k] == 0:
        return None
    return f"{(cur[k] - old[k]) / old[k]:+.0%} vs prev."


with kpi_row:
    k_animals, k_quote = st.columns(2, vertical_alignment="center")
    with k_animals:
        with card("kpi_animals"):
            st.metric("Animals counted", f"{cur['animals']:,}", delta("animals"))
            st.plotly_chart(sparkline(ms["animals"], h=135, axes=True, x="Month", y="Animals"),
                            config=PLOT_CFG, theme=None, key="spark_animals")
    with k_quote:   # QUOTE 1
        st.markdown("<div class='quote quote-on-blue quote-spaced quote-path'><p style='font-size: 28px;'><i>Make Your Trips Count <br> with Whale &amp; Dolphin Tracker</i></p></div>",
            unsafe_allow_html=True)


# ── Left of map: top 5 contributors (red bars) + active users ────────────────
def top_contributors_last_12_months(n=5):
    """Fixed table: the people (app usernames) with the most sightings in the last 12 months,
    counted back from today, so it never resets on January 1. Ignores every filter."""
    recent = s_all[s_all["ts"] >= now - pd.DateOffset(years=1)]
    who_ = recent["contributor"].astype("string").str.strip()
    recent = recent[who_.notna() & (who_ != "")].assign(_who=who_)
    return recent.groupby("_who").size().sort_values(ascending=False).head(n)


tb = top_contributors_last_12_months()
with left:
    with card("contrib", "Top 5 Contributors (Last 12 Months)"):
        rows = "".join(f"<tr><td class='rk'>{i}</td><td>{html.escape(str(b))}</td><td class='num'>{int(n):,}</td></tr>"
                       for i, (b, n) in enumerate(tb.items(), 1)) or \
            "<tr><td colspan='3'>No sightings in the last 12 months.</td></tr>"
        st.markdown("<table class='ctab'><thead><tr><th class='rk'>Rank</th><th>Contributor</th>"
                    "<th class='num'>Sightings</th></tr></thead>"
                    f"<tbody>{rows}</tbody></table>", unsafe_allow_html=True)

    with card("kpi_users"):
        st.metric("Total users", f"{cur['users']:,}", delta("users"),
                  help="Everyone who logged at least one trip or sighting in the selected period. "
                       "The chart shows how many were active in each month.")
        st.markdown(f"<div class='card-sub'>{html.escape(window)} · chart: active users each month</div>",
                    unsafe_allow_html=True)
        st.plotly_chart(sparkline(ms["users"], h=135, axes=True, x="Month", y="Active users"),
                        config=PLOT_CFG, theme=None, key="spark_users")


def sparkline_svg(values, w=96, h=22):
    """Tiny filled line chart for the Trend column."""
    v = [float(x) for x in (values if values is not None else []) if pd.notna(x)]
    if len(v) < 2:
        return ""
    top = max(v) or 1.0
    pts = [(i * w / (len(v) - 1), h - 2 - (x / top) * (h - 4)) for i, x in enumerate(v)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f"<svg class='spark' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
            f"<polygon points='0,{h} {line} {w},{h}' fill='rgba(79,176,165,0.25)'/>"
            f"<polyline points='{line}' fill='none' stroke='{TEAL}' stroke-width='1.5'/></svg>")


def species_table_html(df):
    """Top 5 species as a plain table: bar + count for Sightings, a sparkline for Trend."""
    if df.empty:
        return "<div class='card-sub'>No species spotted for this period.</div>"
    top = max(1, int(df["Sightings"].max())) if "Sightings" in df.columns else 1
    names = {"Trend": "Trend (per month)"}
    head = "".join(f"<th>{html.escape(names.get(c, str(c)))}</th>" for c in df.columns)
    rows = []
    for _, r in df.iterrows():
        cells = []
        for c in df.columns:
            v = r[c]
            if c == "Sightings":
                cells.append(f"<td><span class='bar' style='width:90px'><i style='width:{100 * int(v) / top:.0f}%'></i>"
                             f"</span>{int(v):,}</td>")
            elif c == "Trend":
                cells.append(f"<td>{sparkline_svg(v)}</td>")
            elif isinstance(v, (list, tuple, np.ndarray)):
                cells.append(f"<td>{sparkline_svg(v)}</td>")
            else:
                cells.append(f"<td>{'' if v is None or (not isinstance(v, str) and pd.isna(v)) else html.escape(str(v))}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return (f"<div class='sptab-wrap'><table class='xtab'><thead><tr>{head}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


sp_rank = s_hist["species_name"].value_counts()
# The species charts follow the header Species filter (no dropdown of their own).
# Picking every species in the filter counts the same as picking none.
all_species_picked = not sp_filter or set(sp_filter) >= set(s_all["species_name"].dropna().unique())
if all_species_picked:
    sp_label, sp_plural = "All species", "Whales and dolphins"
    sp_names = "All species"
elif len(sp_filter) == 1:
    sp_label, sp_plural = sp_filter[0], plural(sp_filter[0])
    sp_names = sp_filter[0]
else:
    sp_label, sp_plural = f"{len(sp_filter)} selected species", "The selected species"
    # long lists: name the first three, then "and N more"
    sp_names = (", ".join(sp_filter) if len(sp_filter) <= 3
                else f"{', '.join(sp_filter[:3])} and {len(sp_filter) - 3} more")
sp_tag = f"<div class='sp-tag'>Species: <b>{html.escape(sp_names)}</b></div>"
# Seasonal charts (Sightings by month, Month with the most sightings, Calves) only make sense for one place:
# use the picked region, or for Whole world the region with the most sightings.
if is_global:
    _rc = s_hist["region"].value_counts().drop(R.OPEN_OCEAN, errors="ignore")
    season_region = _rc.index[0] if len(_rc) else None
else:
    season_region = region_sel
season_short = season_region.split(",")[0] if season_region else GLOBAL
season_note = " · region with the most sightings" if is_global and season_region else ""
s_season = s_hist[s_hist["region"] == season_region] if season_region else s_hist
data_start, data_end = s_all["ts"].min(), now

# ── Right of map: sightings by month + photo ─────────────────────────────────
with right:
    if sp_rank.empty:
        st.info("No sightings here yet. Pick another region or widen the filters.")
    else:
        # Called "Sightings by month", not "Best time to see": in places with few sightings the months
        # with most sightings may just be when someone happened to be out on the water.
        with card("season", f"Sightings by month ({season_short})",
                  scope_text("Sightings in a typical month", region=False) + season_note):
            st.markdown(sp_tag, unsafe_allow_html=True)
            sd = s_season                    # sidebar Species filter + the seasonal region
            tm = d.typical_month(sd, data_start, data_end)
            top3 = tm.nlargest(3, "Average")
            top3 = top3[top3["Average"] > 0]
            if len(top3):
                months_txt = ", ".join(top3.sort_values("month")["Month"].tolist()[:-1])
                months_txt = (f"{months_txt} and {top3.sort_values('month')['Month'].iloc[-1]}"
                              if len(top3) > 1 else top3["Month"].iloc[0])
                few = len(sd) < 50
                st.markdown(f"<div class='card-sub' style='font-size:0.82rem'>Most {html.escape(sp_plural.lower())} "
                            f"sightings here were reported in <b>{months_txt}</b>."
                            + (f" Only {len(sd):,} sightings so far, so this may not show the real season."
                               if few else "") + "</div>", unsafe_allow_html=True)
            tm["colour"] = np.where(tm["month"].isin(top3["month"]), "Most sightings", "Other months")
            fig = px.bar(tm, x="Month", y="Average", color="colour",
                         color_discrete_map={"Most sightings": DEEP, "Other months": MIST},
                         category_orders={"Month": d.MONTHS})
            fig.update_traces(hovertemplate="%{x}: about %{y:.0f} sightings in a typical year<extra></extra>")
            st.plotly_chart(style(fig, h=180, x="Month", y="Sightings (typical month)"),
                            config=PLOT_CFG, theme=None, key="season_best")

    st.markdown(f"{side_image_html()}"
                "<div class='permit'>Research activities authorized under NMFS/MMPA ESA permit # 21321</div>",
                unsafe_allow_html=True)


# QUOTE 2!!!!--------------------------------------------------------------------
st.markdown("<div class='quote quote-on-blue quote-spaced'><p style='font-size: 28px;'><i>&ldquo;By working together, we can track whales and dolphins throughout their ocean home!&rdquo;</i></p></div>",
            unsafe_allow_html=True)

# ── Row line 1: sightings over time + top 5 species ──────────────────────────

c_activity, c_best = st.columns([5, 5])

with c_activity:
    act_mode = ss.get("act_view") or "Sightings"              # known before the card header is drawn
    if act_mode == "Species":
        act_sub = scope_text("Species seen each year")
        if sp_filter:
            act_sub += " (all species)"
    else:
        act_sub = scope_text("Sightings per quarter")
    act_title = "Species count per year" if act_mode == "Species" else "Sightings over time"
    with card("activity", act_title, act_sub):
        what = st.segmented_control("Show", ["Sightings", "Species"], default="Sightings",
                                    key="act_view", label_visibility="collapsed") or "Sightings"
        fig = go.Figure()
        if what == "Sightings":
            ot = d.over_time(s_hist, t_hist, "Q")          # always grouped by quarter
            fig.add_bar(x=ot["period"], y=ot["Sightings"], name="Sightings", marker_color=TEAL,
                        hovertemplate="%{x|%b %Y}: %{y:,} sightings<extra></extra>")
            x_title, y_title = "Quarter", "Sightings"
            species_note = None
        else:
            # Number of different species seen each year; this year highlighted vs. the other years' average
            per_year = (s_hist_nosp.groupby("year")["species_name"].nunique()
                        .rename("Species").reset_index().sort_values("year"))
            per_year["year"] = per_year["year"].astype(int)
            this_year = int(now.year)
            others = per_year[per_year["year"] != this_year]
            avg_other = others["Species"].mean() if len(others) else None
            is_this = per_year["year"] == this_year
            fig.add_bar(x=per_year.loc[~is_this, "year"].astype(str), y=per_year.loc[~is_this, "Species"],
                        name="Other years", marker_color=MIST,
                        hovertemplate="%{x}: %{y} different species<extra></extra>")
            if is_this.any():
                fig.add_bar(x=per_year.loc[is_this, "year"].astype(str), y=per_year.loc[is_this, "Species"],
                            name=f"{this_year} (so far)", marker_color=DEEP,
                            hovertemplate="%{x} so far: %{y} different species<extra></extra>")
            if avg_other is not None:
                fig.add_hline(y=avg_other, line=dict(color=TEAL, width=2, dash="dot"),
                              annotation_text=f"Other years average: {avg_other:.0f}",
                              annotation_position="top left",
                              annotation_font=dict(size=10, color="#0B2233"))
            fig.update_xaxes(type="category", categoryorder="array",
                             categoryarray=per_year["year"].astype(str).tolist())
            x_title, y_title = "Year", "Number of species seen"
            species_note = None
            if is_this.any() and avg_other is not None:
                n_now = int(per_year.loc[is_this, "Species"].iloc[0])
                diff = n_now - avg_other
                trend = ("more than" if diff >= 0.5 else "fewer than" if diff <= -0.5 else "about the same as")
                species_note = (f"<b>{n_now}</b> different species seen in {this_year} so far, "
                                f"{trend} the average of <b>{avg_other:.0f}</b> in other years.")
        if species_note:
            st.markdown(f"<div class='card-sub' style='font-size:0.82rem'>{species_note}</div>",
                        unsafe_allow_html=True)
        st.plotly_chart(style(fig, h=207 if not species_note else 185, legend=(what == "Species"),
                              x=x_title, y=y_title),
                        config=PLOT_CFG, theme=None, key="activity_chart")

with c_best:
    with card("species_list", "Top 5 Species Spotted", scope_text("Most-sighted species", period=True)):
        sp_all = d.species_table(s_scope, start, end)      # every species, most-sighted first
        sp_tab = sp_all.head(5)
        st.markdown(species_table_html(sp_tab), unsafe_allow_html=True)
# ── Row line 2: this year vs past + typical group size ───────────────────────
c_year, c_group = st.columns([5, 5])
if sp_rank.empty:
    with c_year:
        st.info("No sightings here yet. Pick another region or widen the filters.")
else:
    with c_year:
        with card("curve", "Monthly sightings comparison",
                  scope_text("Sightings each month: one year vs. the average of other years", region=False)):
            st.markdown(sp_tag, unsafe_allow_html=True)
            # region picker: starts on the seasonal region, follows it when the sidebar location changes
            curve_opts = [r for r in s_hist_all["region"].value_counts().index if r != R.OPEN_OCEAN]
            if ss.get("curve_region_ctx") != season_region or ss.get("curve_region") not in curve_opts:
                ss["curve_region"] = (season_region if season_region in curve_opts
                                      else (curve_opts[0] if curve_opts else None))
                ss["curve_region_ctx"] = season_region
            cr1, cr2 = st.columns([3, 1.4])
            curve_region = cr1.selectbox("Region", curve_opts, key="curve_region", label_visibility="collapsed",
                                         format_func=lambda r: r.split(",")[0])
            sd_c = s_hist_all[s_hist_all["region"] == curve_region] if curve_region else s_hist_all
            yr_opts = sorted(sd_c["year"].unique().tolist(), reverse=True) or [now.year]
            if ss.get("curve_year") not in yr_opts:
                ss["curve_year"] = yr_opts[0]                  # newest year with sightings
            curve_year = cr2.selectbox("Year", yr_opts, key="curve_year", label_visibility="collapsed")
            ty = d.year_vs_others(sd_c, data_start, now, curve_year)
            fig = go.Figure()
            fig.add_scatter(x=ty["Month"], y=ty["Other years (average)"], name="Other years (average)", mode="lines",
                            line=dict(color=MIST, width=3, dash="dot"),
                            hovertemplate="%{x}: about %{y:.0f}<extra>Other years</extra>")
            fig.add_scatter(x=ty["Month"], y=ty["Selected year"], name=str(curve_year), mode="lines+markers",
                            line=dict(color=DEEP, width=2.5), marker=dict(size=6),
                            hovertemplate="%{x}: %{y:.0f}<extra>" + str(curve_year) + "</extra>")
            fig.update_xaxes(categoryorder="array", categoryarray=d.MONTHS)
            st.plotly_chart(style(fig, h=190, legend=True, x="Month", y="Sightings"), config=PLOT_CFG, theme=None, key="season_vs")

with c_group:
    with card("group", "Typical group size", scope_text("Median animals per sighting", period=True)):
        grp = (s_scope[s_scope["animals_total"] > 0].groupby("species_name")["animals_total"].median().dropna().sort_values().tail(8)
               .rename_axis("Species").reset_index(name="Median"))
        if grp.empty:
            st.caption("No group counts recorded.")
        else:
            fig = px.bar(grp, x="Median", y="Species", orientation="h", color_discrete_sequence=[SEAFOAM])
            fig.update_layout(bargap=0.45)   # more space between the bars
            fig.update_layout(dragmode=False)                       # static: no zoom, pan or click-select
            fig.update_xaxes(fixedrange=True); fig.update_yaxes(fixedrange=True)
            st.plotly_chart(style(fig, h=240, x="Median animals per sighting", y="Species"),
                            config={**PLOT_CFG, "doubleClick": False, "scrollZoom": False},   # hover still works
                            theme=None, key="group_size")

# ── Static tables (used under the arrow) ─────────────────────────────────────
def static_table(df, hide=(), pct=(), height=230):
    """A plain HTML table: no menus. Click the Year header to flip between newest and oldest first."""
    df = df.drop(columns=[c for c in hide if c in df.columns])
    yr = (pd.to_numeric(df["Year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce")
          if "Year" in df.columns else pd.Series(0, index=df.index))
    df = df.assign(_y=yr).sort_values("_y", ascending=False, kind="stable")        # newest first to start
    years = df.pop("_y")
    is_num = {c: pd.api.types.is_numeric_dtype(df[c]) and c != "Year" and c not in pct for c in df.columns}
    head = "".join(
        (f"<th class='year-sort' title='Click to change the order'>Year <span class='arrow'>↓</span></th>"
         if c == "Year" else f"<th class='{'num' if is_num[c] else ''}'>{html.escape(str(c))}</th>")
        for c in df.columns)

    def cell(c, v):
        if pd.isna(v):
            return "<td></td>"
        if c in pct:
            w = max(0.0, min(1.0, float(v))) * 100
            return f"<td><span class='bar'><i style='width:{w:.0f}%'></i></span>{float(v):.0%}</td>"
        if c == "Year":
            return f"<td>{html.escape(str(int(v)) if isinstance(v, (int, float, np.integer, np.floating)) else str(v))}</td>"
        if is_num[c]:
            txt = f"{int(v):,}" if float(v).is_integer() else f"{float(v):,.1f}"
            return f"<td class='num'>{txt}</td>"
        return f"<td>{html.escape(str(v))}</td>"

    body = "".join(f"<tr data-y='{0 if pd.isna(y) else int(y)}'>" + "".join(cell(c, r[c]) for c in df.columns) + "</tr>"
                   for (_, r), y in zip(df.iterrows(), years))
    if not body:
        body = f"<tr><td colspan='{len(df.columns)}'>No data yet.</td></tr>"
    return (f"<div class='xtab-wrap' style='max-height:{height}px'><table class='xtab'>"
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


# ── More charts (hidden until the button is pressed) ─────────────────────────
def toggle_more():
    ss.show_more = not ss.get("show_more", False)


st.button("", key="more_btn", on_click=toggle_more, use_container_width=True,
          icon=":material/keyboard_arrow_up:" if ss.get("show_more") else ":material/keyboard_arrow_down:",
          help="Hide extra charts" if ss.get("show_more") else "Show more charts")

if ss.get("show_more"):
    c_hot, c_peak, c_calf = st.columns([3.2, 2.4, 2.4])
    with c_hot:
        if is_global:
            with card("hot", "Region with the most sightings each year", scope_text("All years")):
                st.markdown(static_table(d.busiest_region_by_year(s_hist), hide=("Share of year",), height=249),
                            unsafe_allow_html=True)
        else:
            with card("hot", f"{short_name} vs. Global", scope_text("All years")):
                st.markdown(static_table(d.region_rank_by_year(s_hist_all, region_sel), pct=("Share of global",),
                                         height=249), unsafe_allow_html=True)

    with c_peak:
        with card("shift", f"Month with the most sightings each year ({season_short})",
                  scope_text("All years", region=False) + season_note):
            st.markdown(sp_tag, unsafe_allow_html=True)
            if sp_rank.empty:
                st.caption("No sightings here yet.")
            else:
                st.markdown(static_table(d.peak_month_by_year(sd, data_start, data_end)
                                         .rename(columns={"Busiest month": "Month with most sightings"}),
                                         hide=("Sightings that year",), height=230), unsafe_allow_html=True)

    with c_calf:
        with card("calf", f"Calves by month ({season_short})",
                  scope_text("Calves in a typical month", region=False) + season_note):
            st.markdown(sp_tag, unsafe_allow_html=True)
            if s_season["animals_calf"].sum() <= 0:
                st.caption("No calves have been recorded here yet.")
            else:
                tc_ = d.typical_calves(s_season, s_all["ts"].min(), now)
                best = tc_.loc[tc_["Calves"].idxmax(), "Month"]
                calf_who = "" if all_species_picked else f"{sp_label.lower()} "
                st.markdown(f"<div class='card-sub' style='font-size:0.82rem'>Most {html.escape(calf_who)}"
                            f"calves are spotted in <b>{best}</b>.</div>", unsafe_allow_html=True)
                fig = px.bar(tc_, x="Month", y="Calves", color_discrete_sequence=[SAND],
                             category_orders={"Month": d.MONTHS})
                fig.update_traces(hovertemplate="%{x}: about %{y:.0f} calves in a typical year<extra></extra>")
                fig.update_xaxes(tickangle=0, tickfont=dict(size=10, color="#0B2233"))
                st.plotly_chart(style(fig, h=220, x="Month", y="Calves (typical month)"), config=PLOT_CFG, theme=None, key="calf_chart")

# ── Download the app (bottom of the page) ────────────────────────────────────
st.markdown(download_section_html(), unsafe_allow_html=True)



# ── Humphrey's facts: what he says when you click each card ────────────────────
place = "around the world" if is_global else f"in {short_name}"
Humphrey = {
    "kpi_users": (f"{cur['users']:,} people logged trips or sightings {place} in total for this period. "
                  "The chart shows how many were active each month."),
    "kpi_animals": f"{cur['animals']:,} animals counted {place}!",
    "map": ("This map shows regions where sightings were collected on our Whale & Dolphin Tracker app."),
    "activity": ("Each bar is how many different species were seen that year. The dark bar is this year "
                 "so far, and the dotted line is the average of the other years." if what == "Species" else
                 "Each bar is the number of sightings in a quarter. Hover over a bar to see the exact count."),
    "hot": "Each row is one year and the place with the most sightings that year.",
    "shift": "This shows the month with the most sightings for the species you picked, year by year.",
    "calf": "Calves are baby whales and dolphins! This shows when the most are spotted.",
}
Humphrey["contrib"] = (f"These are our top spotters over the last 12 months. {tb.index[0]} leads with "
                       f"{int(tb.iloc[0]):,} sightings!" if len(tb)
                       else "No one has logged sightings in the last 12 months yet.")
if len(sp_tab):
    Humphrey["species_list"] = (f"These are the 5 most-spotted species {place} in the Whale & Dolphin Tracker app. "
                              f"The most common is the {sp_tab.iloc[0]['Species'].lower()}.")
else:
    Humphrey["species_list"] = f"No species spotted {place} yet for this period."
if not sp_rank.empty:
    best_txt = f" Most sightings were in {months_txt}." if len(top3) else ""
    Humphrey["season"] = f"This shows when {sp_plural.lower()} have been reported in {season_short}.{best_txt}"
    Humphrey["curve"] = (f"This is {str(ss.get('curve_region') or 'the world').split(',')[0]}. "
                         f"The dark line is {ss.get('curve_year', now.year)}, the dotted line is the average of "
                       f"all other years. Above the dots means a busier month than usual!")
if not grp.empty:
    Humphrey["group"] = (f"{plural(grp.iloc[-1]['Species'])} travel in the biggest groups, about "
                       f"{grp.iloc[-1]['Median']:.0f} per sighting.")
# bottom charts (under the arrow): live facts too, with a simple fallback if there's no data
try:
    if is_global:
        hr = d.busiest_region_by_year(s_hist)
        if len(hr):
            r0 = hr.iloc[0]
            Humphrey["hot"] = (f"In {int(r0['Year'])}, {r0['Region'].split(',')[0]} had the most sightings: "
                             f"{int(r0['Sightings']):,}. The top species there was the {str(r0['Top species']).lower()}.")
    else:
        rr = d.region_rank_by_year(s_hist_all, region_sel)
        if len(rr):
            r0 = rr.iloc[0]
            Humphrey["hot"] = (f"In {int(r0['Year'])}, {short_name} ranked {r0['Global rank']} worldwide "
                             f"with {int(r0['Sightings']):,} sightings.")
    if not sp_rank.empty:
        pk = d.peak_month_by_year(sd, data_start, data_end)
        if len(pk):
            p0 = pk.iloc[0]
            Humphrey["shift"] = (f"In {str(p0['Year']).split(' ')[0]}, {sp_plural.lower()} in {season_short} had the most sightings in {p0['Busiest month']}, "
                               f"with {int(p0['Sightings that month']):,} sightings that month.")
    if s_season["animals_calf"].sum() > 0:
        tcv = d.typical_calves(s_season, s_all["ts"].min(), now)
        calf_who = "" if all_species_picked else f"{sp_label.lower()} "
        Humphrey["calf"] = (f"In {season_short}, most {calf_who}calves are spotted in "
                            f"{tcv.loc[tcv['Calves'].idxmax(), 'Month']}.")
except Exception:
    pass   # keep the general messages set above

Humphrey_json = json.dumps(Humphrey).replace("</", "<\\/")

# ── Swimming whale (whalegif.gif next to app.py) ─────────────────────────────
st.markdown(whale_gif_html(), unsafe_allow_html=True)


components_whale = """
<script>
(function () {
  const win = window.parent, doc = win.document;
  // x = left edge on screen; py = top edge measured on the PAGE, so Humphrey scrolls with the content
  const st = win.__Humphrey || (win.__Humphrey = {x: null, py: null, vx: -95, vy: 32, running: false,
                                               goto: null, returning: false, greeting: false, bubbleUntil: 0});
  const GREETING = "Hi, I'm Humphrey! Click on a chart to hear some facts.";
  // his home: the top-right of the page, inside a see-through "dock" square
  const DOCK_PAD = 12;
  function home(bw, bh, scrollY) {
    return {x: Math.max(PAD + DOCK_PAD, win.innerWidth - bw - 28 - DOCK_PAD), y: 128, under: false};
  }
  const LOCKED_ICON = '<svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M7 10V7a5 5 0 0 1 10 0v3h1a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1h1zm2 0h6V7a3 3 0 0 0-6 0v3z"/></svg>';
  const OPEN_ICON = '<svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M9 10h9a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1h1V7a5 5 0 0 1 9.6-2l-1.8.9A3 3 0 0 0 9 7v3z"/></svg>';
  let lock = doc.querySelector(".Humphrey-lock");
  if (!lock) { lock = doc.createElement("button"); lock.className = "Humphrey-lock"; lock.type = "button"; doc.body.appendChild(lock); }
  function showLock() {
    lock.innerHTML = st.locked ? LOCKED_ICON : OPEN_ICON;
    lock.classList.toggle("on", !!st.locked);
    lock.title = st.locked ? "Humphrey stays home (click to let him swim to charts)"
                           : "Lock Humphrey at home";
  }
  showLock();
  if (lock.__HumphreyHandler) lock.removeEventListener("click", lock.__HumphreyHandler);
  lock.__HumphreyHandler = (e) => {
    e.stopPropagation();
    st.locked = !st.locked; showLock();
    if (st.locked && (st.goto || st.returning || st.bubbleUntil)) { hush(); st.goto = null; st.returning = true; }
  };
  lock.addEventListener("click", lock.__HumphreyHandler);
  let dock = doc.querySelector(".Humphrey-dock");
  if (!dock) {
    dock = doc.createElement("div"); dock.className = "Humphrey-dock";
    dock.innerHTML = "<span>Humphrey</span>";
    doc.body.appendChild(dock);
  }
  win.__HumphreyMsgs = __MSGS__;
  const loopId = (win.__whaleLoopId || 0) + 1;
  win.__whaleLoopId = loopId;
  const reduce = win.matchMedia && win.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const TOP_LIMIT = 116, PAD = 4, DASH = 340;   // DASH = speed (px/s) when swimming to a card
  let last = null;

  // whichever element actually scrolls (Streamlit scrolls an inner container, not the window)
  function scroller() {
    const c = [doc.querySelector('[data-testid="stMain"]'),
               doc.querySelector('[data-testid="stAppViewContainer"]'), doc.scrollingElement];
    for (const e of c) if (e && e.scrollTop > 0) return e;
    for (const e of c) if (e && e.scrollHeight > e.clientHeight + 1) return e;
    return doc.scrollingElement;
  }

  // speech bubble (one, shared)
  let bubble = doc.querySelector(".Humphrey-bubble");
  if (!bubble) { bubble = doc.createElement("div"); bubble.className = "Humphrey-bubble"; doc.body.appendChild(bubble); }
  function say(text) {
    bubble.innerHTML = "";
    const name = doc.createElement("b"); name.textContent = "Humphrey: ";
    bubble.appendChild(name); bubble.appendChild(doc.createTextNode(text));
    bubble.classList.add("show");
  }
  function hush() { bubble.classList.remove("show"); st.bubbleUntil = 0; st.greeting = false; }
  function unhighlight() {
    doc.querySelectorAll(".Humphrey-highlight").forEach((n) => n.classList.remove("Humphrey-highlight"));
  }

  // clicking a card sends Humphrey to it (one listener, always calls the latest handler)
  win.__HumphreyOnClick = function (e) {
    if (e.target.closest && e.target.closest(".whale-swim, .Humphrey-dock, .Humphrey-lock")) return;
    const card = e.target.closest && e.target.closest('[class*="st-key-card_"]');
    if (card) win.__HumphreyVisit(card);
  };
  // the map lives in its own frame, so the page never sees clicks inside it; instead we notice
  // the page losing focus to that frame and treat it as a click on the map card
  if (win.__HumphreyBlurHandler) win.removeEventListener("blur", win.__HumphreyBlurHandler);
  win.__HumphreyBlurHandler = () => setTimeout(() => {
    const a = doc.activeElement;
    if (!a || a.tagName !== "IFRAME") return;
    const card = a.closest('[class*="st-key-card_map"]');
    if (card) win.__HumphreyVisit(card);
  }, 0);
  win.addEventListener("blur", win.__HumphreyBlurHandler);

  win.__HumphreyVisit = function (card) {
    const m = card.className.match(/st-key-card_([A-Za-z0-9_-]+)/);
    if (!m) return;
    unhighlight(); card.classList.add("Humphrey-highlight");   // glow around the clicked card
    st.highlightUntil = win.performance.now() + 9000;
    if (!(m[1] in win.__HumphreyMsgs)) return;
    if (st.locked || reduce) {                    // locked: he stays home and tells you from there
      hush(); say(win.__HumphreyMsgs[m[1]]); st.bubbleUntil = win.performance.now() + 7000;
      return;
    }
    st.running = false; st.returning = false; st.goto = m[1]; hush();
  };
  // re-attach on every reload: a listener left over from an old copy of this script stops firing
  if (win.__HumphreyClickHandler) doc.removeEventListener("click", win.__HumphreyClickHandler, true);
  win.__HumphreyClickHandler = (e) => win.__HumphreyOnClick(e);
  doc.addEventListener("click", win.__HumphreyClickHandler, true);

  function wireDock(handler) {
    if (dock.dataset.wired === String(loopId)) return;
    if (dock.__HumphreyHandler) dock.removeEventListener("click", dock.__HumphreyHandler);
    dock.__HumphreyHandler = handler; dock.addEventListener("click", handler);
    dock.dataset.wired = String(loopId);
  }

  function el() {
    const w = doc.querySelector(".whale-swim");
    if (w && w.dataset.wired !== String(loopId)) {
      if (w.__HumphreyHandler) w.removeEventListener("click", w.__HumphreyHandler);
      w.__HumphreyHandler = () => {           // click Humphrey: say hello at home, or head home if he's out
        const busy = st.goto || st.bubbleUntil || st.returning;
        hush(); st.goto = null; st.running = false;
        if (busy) { st.returning = true; }
        else { say(GREETING); st.bubbleUntil = win.performance.now() + 6000; }
      };
      w.addEventListener("click", w.__HumphreyHandler);
      w.dataset.wired = String(loopId);
    }
    if (w && w.__HumphreyHandler) wireDock(w.__HumphreyHandler);
    return w;
  }

  function moveTo(tx, ty, dt) {               // glide toward a point; true once there
    const dx = tx - st.x, dy = ty - st.py, dist = Math.hypot(dx, dy);
    const step = Math.max(DASH, dist * 1.6) * dt;   // far away: swim faster
    if (Math.abs(dx) > 2) st.vx = dx < 0 ? -Math.abs(st.vx) : Math.abs(st.vx);   // face the way he swims
    if (dist <= step || dist < 2) { st.x = tx; st.py = ty; return true; }
    st.x += dx / dist * step; st.py += dy / dist * step; return false;
  }

  function frame(t) {
    if (win.__whaleLoopId !== loopId) return;            // a newer copy of this script took over
    const w = el();
    if (w) {
      const sc = scroller(), scrollY = sc ? sc.scrollTop : 0;
      const pageH = Math.max(sc ? sc.scrollHeight : 0, win.innerHeight);
      const bw = w.offsetWidth, bh = w.offsetHeight;
      const maxX = win.innerWidth - bw - PAD, maxPY = pageH - bh - PAD;
      const hm = home(bw, bh, scrollY), homeX = hm.x, homeY = hm.y;
      if (st.x === null) { st.x = homeX; st.py = homeY; }
      const dt = last === null ? 0 : Math.min((t - last) / 1000, 0.05);
      if (!win.__HumphreyGreeted && last !== null) {         // only when the page first loads
        win.__HumphreyGreeted = true;
        say(GREETING); st.bubbleUntil = t + 8000;
      }

      if (st.goto) {                                       // 1) swimming to a clicked card
        const card = doc.querySelector(".st-key-card_" + st.goto);
        if (!card) { st.goto = null; st.returning = true; }
        else {
          const r = card.getBoundingClientRect();
          let tx = r.right - bw * 0.55;                    // perch on the card's top-right corner...
          if (tx > maxX) tx = r.left - bw * 0.45;          // ...or top-left if there's no room
          let ty = r.top + scrollY - bh * 0.55;
          tx = Math.min(Math.max(tx, PAD), maxX);
          ty = Math.min(Math.max(ty, TOP_LIMIT), Math.max(TOP_LIMIT, maxPY));
          if (moveTo(tx, ty, dt)) {
            say(win.__HumphreyMsgs[st.goto] || "");
            st.goto = null; st.bubbleUntil = t + 7000;
          }
        }
      } else if (st.bubbleUntil) {                         // 2) talking about the card
        if (t > st.bubbleUntil) { hush(); st.returning = true; }
      } else if (st.returning) {                           // 3) done: swim back home
        if (moveTo(homeX, homeY, dt)) { st.returning = false; st.vx = -Math.abs(st.vx); }
      } else {                                             // 5) resting at home
        st.x = homeX; st.py = homeY;
      }
      if (st.highlightUntil && t > st.highlightUntil && !st.goto && !st.bubbleUntil) {
        unhighlight(); st.highlightUntil = 0;               // glow fades once Humphrey is done
      }
      st.x = Math.min(Math.max(st.x, PAD), Math.max(PAD, maxX));
      st.py = Math.min(Math.max(st.py, TOP_LIMIT), Math.max(TOP_LIMIT, maxPY));
      const y = st.py - scrollY;                           // page position -> screen position
      dock.style.left = (homeX - DOCK_PAD) + "px";
      dock.style.top = (homeY - DOCK_PAD - scrollY) + "px";
      dock.style.width = (bw + DOCK_PAD * 2) + "px";
      dock.style.height = (bh + DOCK_PAD * 2 + 14) + "px";
      lock.style.left = (homeX - DOCK_PAD + bw + DOCK_PAD * 2 - 14) + "px";
      lock.style.top = (homeY - DOCK_PAD - scrollY - 9) + "px";
      dock.classList.toggle("empty", !(Math.abs(st.x - homeX) < 3 && Math.abs(st.py - homeY) < 3));
      w.style.right = "auto"; w.style.left = st.x + "px"; w.style.top = y + "px";
      w.style.transform = st.vx < 0 ? "scaleX(1)" : "scaleX(-1)";   // the GIF faces left

      if (bubble.classList.contains("show")) {            // bubble above Humphrey, or beside him near the top
        const bwid = bubble.offsetWidth, bhgt = bubble.offsetHeight;
        let lx = st.x + bw / 2 - bwid / 2, ly = y - bhgt - 8;
        const atHome = hm.under && Math.abs(st.x - homeX) < 3 && Math.abs(st.py - homeY) < 3;
        if (atHome) {
          ly = y + bh + 8;                                 // below him, so it doesn't cover the table
        } else if (ly < 116) {                                    // would cover the header: put it at his side
          ly = y + bh / 2 - bhgt / 2;
          lx = st.x - bwid - 10;
          if (lx < 8) lx = st.x + bw + 10;
        }
        lx = Math.min(Math.max(lx, 8), win.innerWidth - bwid - 8);
        bubble.style.left = lx + "px"; bubble.style.top = ly + "px";
      }
    }
    last = t;
    win.requestAnimationFrame(frame);
  }
  win.requestAnimationFrame(frame);
})();
</script>
"""

# ── Trim the table column menu to: sort, pin, hide ───────────────────────────
# Streamlit has no option for this, so a tiny script hides the other menu rows
# (column name/copy row, Format, Autosize) whenever a column menu opens.
import streamlit.components.v1 as components  # noqa: E402

components.html(components_whale.replace("__MSGS__", Humphrey_json), height=0)

components.html("""
<script>
(function () {
  const doc = window.parent.document;
  if (window.parent.__menuTrimObserver) window.parent.__menuTrimObserver.disconnect();
  const KEEP = /Sort ascending|Sort descending|Pin column|Unpin column|Hide column/;
  const DROP = /Format|Autosize/;
  function prune(node) {
    for (const child of Array.from(node.children)) {
      const text = child.textContent || "";
      if (!KEEP.test(text)) child.style.display = "none";
      else if (DROP.test(text)) prune(child);
    }
  }
  function lca(a, b) {
    const seen = new Set();
    for (let n = a; n; n = n.parentElement) seen.add(n);
    for (let n = b; n; n = n.parentElement) if (seen.has(n)) return n;
    return null;
  }
  function findIn(root, label) {
    const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) if (n.nodeValue.trim() === label) return n.parentElement;
    return null;
  }
  function trim(root) {
    const a = findIn(root, "Sort ascending");
    const b = findIn(root, "Hide column") || findIn(root, "Pin column") || findIn(root, "Unpin column");
    if (!a || !b) return;
    const menu = lca(a, b);
    if (menu) prune(menu);
  }
  // Main menu: hide the System / Light / Dark theme picker so the theme never changes
  function hideThemePicker(root) {
    const sys = findIn(root, "System"), dark = findIn(root, "Dark");
    if (!sys || !dark) return;
    const row = lca(sys, dark);
    if (row) row.style.display = "none";
  }
  // Main menu: hide a single item (e.g. "Clear cache") without touching its neighbours
  function hideMenuItem(root, label) {
    let n = findIn(root, label);
    if (!n) return;
    // climb to the item row: the highest ancestor that still contains only this label
    while (n.parentElement && n.parentElement !== root &&
           (n.parentElement.textContent || "").trim().replace(/\\s*C$/, "") === label) n = n.parentElement;
    while (n.parentElement && n.parentElement !== root &&
           !/Rerun|Print/.test(n.parentElement.textContent || "")) n = n.parentElement;
    n.style.display = "none";
  }
  // Top-right toolbar: hide the icon-only buttons (favourite, edit, GitHub); keep "Share"
  function hideToolbarIcons() {
    doc.querySelectorAll('[data-testid="stToolbarActions"] button, [data-testid="stToolbarActions"] a')
      .forEach((b) => { if (!(b.textContent || "").trim()) b.style.display = "none"; });
  }
  hideToolbarIcons();
  const observer = new MutationObserver((records) => {
    hideToolbarIcons();
    for (const r of records) {
      for (const node of r.addedNodes) {
        if (node.nodeType !== 1) continue;
        const text = node.textContent || "";
        if (text.includes("Sort ascending")) trim(node);
        if (text.includes("System") && text.includes("Dark")) hideThemePicker(node);
        if (text.includes("Clear cache")) hideMenuItem(node, "Clear cache");
      }
    }
  });
  // Static tables: clicking the Year header flips the rows between newest-first and oldest-first
  if (window.parent.__yearSortHandler) doc.removeEventListener("click", window.parent.__yearSortHandler, true);
  window.parent.__yearSortHandler = (e) => {
    const th = e.target.closest && e.target.closest("th.year-sort");
    if (!th) return;
    const tbody = th.closest("table").querySelector("tbody");
    const rows = Array.from(tbody.querySelectorAll("tr[data-y]"));
    const asc = th.dataset.order !== "asc";            // next order
    rows.sort((a, b) => asc ? a.dataset.y - b.dataset.y : b.dataset.y - a.dataset.y);
    rows.forEach((r) => tbody.appendChild(r));
    th.dataset.order = asc ? "asc" : "desc";
    const arrow = th.querySelector(".arrow");
    if (arrow) arrow.textContent = asc ? "↑" : "↓";
  };
  doc.addEventListener("click", window.parent.__yearSortHandler, true);
  observer.observe(doc.body, { childList: true, subtree: true });
  window.parent.__menuTrimObserver = observer;
})();
</script>
""", height=0)