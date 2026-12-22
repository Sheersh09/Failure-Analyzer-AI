# From Uiverse.io by PriyanshuGupta28 - https://uiverse.io/PriyanshuGupta28/calm-earwig-94
# MIT License, Copyright (c) PriyanshuGupta28 (Priyanshu Gupta)

from contextlib import contextmanager
import html
import json
import os
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

STYLES = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
:root {
    --ink: #172033;
    --muted: #667085;
    --line: #E6E8EC;
    --paper: #F6F4F1;
    --panel: #FFFFFF;
    --accent: #4F46E5;
    --accent-soft: #EEF2FF;
    --nav: #0F172A;
}

@keyframes va-fade-up {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes va-pulse-green {
    0% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.65); }
    70% { box-shadow: 0 0 0 8px rgba(34, 197, 94, 0); }
    100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
}

@keyframes va-pulse-red {
    0% { box-shadow: 0 0 0 0 rgba(248, 113, 113, 0.55); }
    70% { box-shadow: 0 0 0 7px rgba(248, 113, 113, 0); }
    100% { box-shadow: 0 0 0 0 rgba(248, 113, 113, 0); }
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: var(--ink);
}
body {
    background: var(--paper);
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F172A 0%, #111827 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #C9D2E3;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.12);
}
section[data-testid="stSidebar"] .stButton button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 2.6rem;
    transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                background-color 0.2s ease,
                border-color 0.2s ease,
                box-shadow 0.2s ease;
}
section[data-testid="stSidebar"] button[kind="secondary"],
section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
    background: rgba(255, 255, 255, 0.04);
    color: #E8EDF5;
    border: 1px solid rgba(255, 255, 255, 0.12);
}
section[data-testid="stSidebar"] button[kind="secondary"]:hover,
section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
    background: rgba(99, 102, 241, 0.16);
    border-color: rgba(129, 140, 248, 0.55);
    color: #FFFFFF;
    transform: translateX(3px);
}
section[data-testid="stSidebar"] button[kind="primary"],
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
    color: #FFFFFF;
    border: 1px solid rgba(165, 180, 252, 0.45);
    box-shadow: 0 6px 18px rgba(79, 70, 229, 0.35);
}
section[data-testid="stSidebar"] button[kind="primary"]:hover,
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover {
    transform: translateX(2px);
    box-shadow: 0 8px 22px rgba(79, 70, 229, 0.45);
}

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3.5rem;
    max-width: 1180px;
}

.va-brand-lockup {
    display: flex;
    gap: 11px;
    align-items: center;
    margin-bottom: 18px;
}
.va-mark {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%);
    color: #fff;
    font: 800 12px Manrope, sans-serif;
    letter-spacing: -0.06em;
    box-shadow: 0 4px 14px rgba(99, 102, 241, 0.4);
}
.va-brand {
    color: #FFFFFF;
    font-size: 1.25rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.2;
}
.va-brand-sub {
    color: #94A3B8;
    font-size: 0.82rem;
    margin: 3px 0 0;
}
.va-nav-label {
    color: #8B97B3;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 8px;
}
.va-status {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    padding: 7px 12px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #E2E8F0;
    font-size: 0.83rem;
    font-weight: 600;
}
.va-status-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    display: inline-block;
    flex-shrink: 0;
}
.va-status-dot-live {
    animation: va-pulse-green 1.8s infinite;
}
.va-status-dot-down {
    animation: va-pulse-red 2s infinite;
}
.va-sidebar-chip {
    margin-top: 10px;
    padding: 8px 12px;
    border-radius: 10px;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(129, 140, 248, 0.28);
    color: #E0E7FF;
    font-size: 0.8rem;
    line-height: 1.35;
}

/* Executive Hero Header */
.va-hero {
    position: relative;
    padding: 20px 24px 18px;
    margin-bottom: 18px;
    border-radius: 14px;
    background: linear-gradient(135deg, #FFFFFF 0%, #F5F6FF 100%);
    border: 1px solid #E2E5F1;
    border-left: 4px solid #4F46E5;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    animation: va-fade-up 0.3s ease-out;
}
.va-kicker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: #4F46E5;
    background: #EEF2FF;
    border: 1px solid #E0E7FF;
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    margin: 0 0 8px;
}
.va-title {
    color: #0F172A;
    font-family: Manrope, sans-serif;
    font-size: 2.15rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin: 0 0 6px;
}
.va-page-intro {
    color: #475467;
    max-width: 760px;
    margin: 0;
    font-size: 0.98rem;
    line-height: 1.5;
}
.va-result-title {
    color: #0F172A;
    font-family: Manrope, sans-serif;
    font-size: 1.45rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0.4rem 0 0.2rem;
}

/* Interactive Score Cards (Uiverse hover-lift card) */
.va-score {
    position: relative;
    overflow: hidden;
    text-align: center;
    padding: 20px 16px 16px;
    border: 1px solid #E6E8EC;
    border-top: 4px solid #4F46E5;
    border-radius: 14px;
    background: #FFFFFF;
    box-shadow: 0 2px 12px rgba(16, 24, 40, 0.04);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 0.22s ease,
                border-color 0.22s ease;
    animation: va-fade-up 0.32s ease-out;
}
.va-score:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 26px -6px rgba(15, 23, 42, 0.12);
}
.va-score-label {
    color: #64748B;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.va-score-value {
    font-family: Manrope, sans-serif;
    font-size: 2.85rem;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
    line-height: 1.1;
    margin: 6px 0 8px;
}
.va-score-caption {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: rgba(15, 23, 42, 0.04);
}

/* Interactive SWOT cards */
.va-swot {
    border-radius: 14px;
    padding: 18px 18px 12px;
    min-height: 174px;
    border: 1px solid rgba(15, 23, 42, 0.06);
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.22s ease;
    margin-bottom: 12px;
}
.va-swot:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 22px -6px rgba(15, 23, 42, 0.1);
}
.va-swot-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
}
.va-swot-title {
    font-family: Manrope, sans-serif;
    font-weight: 700;
    font-size: 1.02rem;
}
.va-swot-count {
    font-size: 0.74rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.65);
}
.va-swot ul {
    margin: 8px 0 0 18px;
    padding: 0;
}
.va-swot li {
    margin-bottom: 5px;
    line-height: 1.45;
}

.va-footer {
    text-align: center;
    color: #64748B;
    font-size: 0.8rem;
    margin: 0;
}

/* Bordered containers with Uiverse subtle hover glow */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border: 1px solid #E6E8EC;
    border-radius: 14px;
    box-shadow: 0 2px 10px rgba(16, 24, 40, 0.025);
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.2s ease,
                box-shadow 0.2s ease;
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: #CBD5E1;
    box-shadow: 0 8px 22px -8px rgba(15, 23, 42, 0.09);
}

.va-section-label {
    color: #4F46E5;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    margin: 0 0 4px;
}

/* Interactive Stat Tiles */
.va-stat {
    padding: 16px 18px;
    border: 1px solid #E6E8EC;
    border-radius: 14px;
    background: #FFFFFF;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.2s ease,
                box-shadow 0.2s ease;
}
.va-stat:hover {
    transform: translateY(-2px);
    border-color: rgba(79, 70, 229, 0.35);
    box-shadow: 0 10px 22px -8px rgba(79, 70, 229, 0.14);
}
.va-stat-label {
    color: #667085;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.va-stat-value {
    color: #0F172A;
    font: 800 1.55rem Manrope, sans-serif;
    font-variant-numeric: tabular-nums;
    margin-top: 5px;
}
.va-table-note {
    color: #667085;
    font-size: 0.85rem;
    margin: 0 0 10px;
}
.va-empty {
    border: 1px dashed #CBD0D8;
    border-radius: 14px;
    padding: 36px;
    text-align: center;
    background: #FFFFFF;
    transition: border-color 0.2s ease;
}
.va-empty:hover {
    border-color: #6366F1;
}
.va-callout {
    border-left: 4px solid #4F46E5;
    background: linear-gradient(90deg, #F5F4FF 0%, #FFFFFF 100%);
    padding: 13px 16px;
    border-radius: 0 10px 10px 0;
    color: #312E81;
    border-top: 1px solid #E0E7FF;
    border-right: 1px solid #E0E7FF;
    border-bottom: 1px solid #E0E7FF;
}

/* Badges & Pills */
.va-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.015em;
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}
.va-pill:hover {
    transform: translateY(-1px);
}

.va-output-kicker {
    color: #667085;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    line-height: 1.4;
    text-transform: uppercase;
    margin-bottom: 2px;
}

/* Form Stepper Chips */
.va-stepper {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin: 6px 0 14px;
}
@media (max-width: 768px) {
    .va-stepper { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.va-step-chip {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid #E2E8F0;
    background: #FFFFFF;
    font-size: 0.82rem;
    font-weight: 600;
    color: #475467;
    transition: all 0.2s ease;
}
.va-step-chip.done {
    border-color: rgba(21, 128, 61, 0.3);
    background: #F0FDF4;
    color: #166534;
}
.va-step-num {
    display: inline-grid;
    place-items: center;
    width: 22px;
    height: 22px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 800;
    background: #EEF2FF;
    color: #4F46E5;
    flex-shrink: 0;
}
.va-step-chip.done .va-step-num {
    background: #16A34A;
    color: #FFFFFF;
}

/* Section number badge inside form cards */
.va-sec-tag {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #4F46E5;
    background: #EEF2FF;
    padding: 2px 9px;
    border-radius: 999px;
    margin-bottom: 4px;
}

/* Main workspace interactive buttons (Uiverse elevated button) */
section.main .stButton button,
section.main .stDownloadButton button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 2.55rem;
    transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 0.2s ease,
                border-color 0.2s ease,
                background 0.2s ease;
}
section.main button[kind="primary"],
section.main button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
    color: #FFFFFF;
    border: 1px solid #4F46E5;
    box-shadow: 0 4px 14px rgba(79, 70, 229, 0.25);
}
section.main button[kind="primary"]:hover:not(:disabled),
section.main button[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(79, 70, 229, 0.36);
}
section.main button[kind="primary"]:active:not(:disabled),
section.main button[data-testid="stBaseButton-primary"]:active:not(:disabled) {
    transform: translateY(0);
}
section.main button[kind="secondary"],
section.main button[data-testid="stBaseButton-secondary"],
section.main .stDownloadButton button {
    background: #FFFFFF;
    color: #1E293B;
    border: 1px solid #D0D5DD;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
section.main button[kind="secondary"]:hover:not(:disabled),
section.main button[data-testid="stBaseButton-secondary"]:hover:not(:disabled),
section.main .stDownloadButton button:hover:not(:disabled) {
    transform: translateY(-1px);
    border-color: #4F46E5;
    color: #4338CA;
    background: #F5F3FF;
    box-shadow: 0 6px 16px rgba(79, 70, 229, 0.12);
}

/* Input focus rings */
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div,
div[data-baseweb="select"] > div {
    border-radius: 10px !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="textarea"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #4F46E5 !important;
    box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.13) !important;
}

/* Progress bar styling */
div[data-testid="stProgress"] > div > div > div {
    background: linear-gradient(90deg, #4F46E5 0%, #6366F1 100%);
    border-radius: 999px;
}

/* Dataframe & Expander polish */
div[data-testid="stDataFrame"] {
    border: 1px solid #E6E8EC;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}
details[data-testid="stExpander"] {
    border-radius: 12px;
    border: 1px solid #E6E8EC;
    background: #FFFFFF;
}
label[data-testid="stWidgetLabel"] p {
    font-weight: 600;
    color: #344054;
}

/* Opening Landing Page (Uiverse-inspired showcase) */
.va-landing-hero {
    position: relative;
    overflow: hidden;
    padding: 44px 44px 36px;
    border-radius: 20px;
    background: radial-gradient(circle at top right, rgba(99, 102, 241, 0.14) 0%, rgba(255, 255, 255, 0) 52%),
                linear-gradient(135deg, #FFFFFF 0%, #F4F5FF 65%, #EEF2FF 100%);
    border: 1px solid #DCE0F3;
    box-shadow: 0 18px 40px -18px rgba(79, 70, 229, 0.22), 0 4px 16px rgba(15, 23, 42, 0.04);
    margin-bottom: 22px;
    animation: va-fade-up 0.35s ease-out;
}
.va-landing-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 999px;
    background: rgba(79, 70, 229, 0.1);
    border: 1px solid rgba(79, 70, 229, 0.25);
    color: #4338CA;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 16px;
}
.va-landing-title {
    font-family: Manrope, sans-serif;
    font-size: 3.1rem;
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 1.08;
    color: #0F172A;
    margin: 0 0 12px;
}
.va-landing-title span {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.va-landing-subtitle {
    color: #475467;
    font-size: 1.08rem;
    line-height: 1.6;
    max-width: 960px;
    margin: 0 0 24px;
}
.va-landing-metrics {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-top: 8px;
}
@media (max-width: 820px) {
    .va-landing-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .va-landing-title { font-size: 2.3rem; }
}
.va-landing-metric {
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(79, 70, 229, 0.14);
    transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}
.va-landing-metric:hover {
    transform: translateY(-2px);
    border-color: rgba(79, 70, 229, 0.4);
    box-shadow: 0 8px 18px -6px rgba(79, 70, 229, 0.18);
}
.va-landing-metric-num {
    font-family: Manrope, sans-serif;
    font-size: 1.3rem;
    font-weight: 800;
    color: #4F46E5;
    line-height: 1.2;
}
.va-landing-metric-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: #475467;
    margin-top: 2px;
}
.va-feature-card {
    padding: 18px 18px 14px;
    border-radius: 14px;
    background: #FFFFFF;
    border: 1px solid #E6E8EC;
    border-top: 3px solid #4F46E5;
    min-height: 158px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.22s ease,
                box-shadow 0.22s ease;
    margin-bottom: 8px;
}
.va-feature-card:hover {
    transform: translateY(-3px);
    border-color: rgba(79, 70, 229, 0.45);
    box-shadow: 0 14px 28px -10px rgba(79, 70, 229, 0.18);
}
.va-feature-step {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #4F46E5;
    background: #EEF2FF;
    padding: 3px 9px;
    border-radius: 999px;
    margin-bottom: 10px;
}
.va-feature-title {
    font-family: Manrope, sans-serif;
    font-size: 1.05rem;
    font-weight: 700;
    color: #0F172A;
    margin: 0 0 6px;
}
.va-feature-desc {
    font-size: 0.88rem;
    color: #475467;
    line-height: 1.5;
    margin: 0;
}

/* Scoped Uiverse.io loader (calm-earwig-94) */
.va-loader-box {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 14px 18px;
    margin: 8px 0 12px;
    border-radius: 12px;
    background: #FFFFFF;
    border: 1px solid #DCE0F3;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
}
.va-uiverse-spinner-wrap {
    position: relative;
    width: 40px;
    height: 40px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.va-uiverse-spinner {
    position: absolute;
    width: 9px;
    height: 9px;
}
.va-uiverse-spinner div {
    position: absolute;
    width: 50%;
    height: 150%;
    background: #000000;
    transform: rotate(calc(var(--rotation) * 1deg)) translate(0, calc(var(--translation) * 1%));
    animation: va-uiverse-spinner-fzua35 1s calc(var(--delay) * 1s) infinite ease;
}
.va-uiverse-spinner div:nth-child(1) { --delay: 0.1; --rotation: 36; --translation: 150; }
.va-uiverse-spinner div:nth-child(2) { --delay: 0.2; --rotation: 72; --translation: 150; }
.va-uiverse-spinner div:nth-child(3) { --delay: 0.3; --rotation: 108; --translation: 150; }
.va-uiverse-spinner div:nth-child(4) { --delay: 0.4; --rotation: 144; --translation: 150; }
.va-uiverse-spinner div:nth-child(5) { --delay: 0.5; --rotation: 180; --translation: 150; }
.va-uiverse-spinner div:nth-child(6) { --delay: 0.6; --rotation: 216; --translation: 150; }
.va-uiverse-spinner div:nth-child(7) { --delay: 0.7; --rotation: 252; --translation: 150; }
.va-uiverse-spinner div:nth-child(8) { --delay: 0.8; --rotation: 288; --translation: 150; }
.va-uiverse-spinner div:nth-child(9) { --delay: 0.9; --rotation: 324; --translation: 150; }
.va-uiverse-spinner div:nth-child(10) { --delay: 1; --rotation: 360; --translation: 150; }
@keyframes va-uiverse-spinner-fzua35 {
    0%, 10%, 20%, 30%, 50%, 60%, 70%, 80%, 90%, 100% {
        transform: rotate(calc(var(--rotation) * 1deg)) translate(0, calc(var(--translation) * 1%));
    }
    50% {
        transform: rotate(calc(var(--rotation) * 1deg)) translate(0, calc(var(--translation) * 1.5%));
    }
}
.va-loader-text {
    font-size: 0.94rem;
    font-weight: 600;
    color: #172033;
}
</style>
"""


def inject_styles():
    st.markdown(STYLES, unsafe_allow_html=True)


def navigate_to(target_page: str):
    """Switch pages while recording the previous page in session history."""
    history = st.session_state.setdefault("page_history", [])
    current = st.session_state.get("page")
    if current and current != target_page:
        history.append(current)
        if len(history) > 30:
            del history[:-30]
    st.session_state["page"] = target_page
    st.rerun()


def navigate_back():
    """Return to the most recently visited page, falling back to Home."""
    history = st.session_state.get("page_history") or []
    st.session_state["page"] = history.pop() if history else "Home"
    st.rerun()


_UIVERSE_SPINNER_BARS = "<div></div>" * 10


@contextmanager
def va_loader(message: str = "Loading..."):
    """Display the Uiverse.io 10-bar spinner while a blocking operation runs."""
    slot = st.empty()
    slot.markdown(
        "<div class='va-loader-box' role='status' aria-live='polite'>"
        "<div class='va-uiverse-spinner-wrap'>"
        f"<div class='va-uiverse-spinner'>{_UIVERSE_SPINNER_BARS}</div>"
        "</div>"
        f"<div class='va-loader-text'>{html.escape(message)}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    try:
        yield
    finally:
        slot.empty()


def page_header(title: str, description: str):
    st.markdown(
        f"<div class='va-hero'>"
        f"<p class='va-kicker'>VentureAnalyzer</p>"
        f"<h1 class='va-title'>{html.escape(title)}</h1>"
        f"<p class='va-page-intro'>{html.escape(description)}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def score_card(label: str, value: str, caption: str, color: str):
    safe_color = html.escape(color)
    st.markdown(
        f"<div class='va-score' style='border-top-color:{safe_color}'>"
        f"<div class='va-score-label'>{html.escape(label)}</div>"
        f"<div class='va-score-value' style='color:{safe_color}'>{html.escape(value)}</div>"
        f"<div class='va-score-caption' style='color:{safe_color};border:1px solid {safe_color}22'>{html.escape(caption)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def count_chart(title: str, labels, values):
    if not values or not any(values):
        return
    try:
        import pandas as pd
    except ImportError:
        return
    frame = pd.DataFrame({"Category": list(labels), "Count": list(values)})
    st.markdown(f"**{html.escape(title)}**")
    try:
        st.bar_chart(frame, x="Category", y="Count", height=240)
    except TypeError:
        st.bar_chart(frame.set_index("Category"))


def call_api(path, method="GET", data=None, timeout=15):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = Request(f"{API_URL}{path}", data=body, headers=headers, method=method)
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def call_api_bytes(path, method="GET", data=None, timeout=15):
    """Call an API endpoint that returns binary content such as a PDF."""
    body = json.dumps(data).encode("utf-8") if data is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = Request(f"{API_URL}{path}", data=body, headers=headers, method=method)
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def _badge(label: str, color: str) -> str:
    safe_color = html.escape(color)
    return (
        f'<span class="va-pill" style="background-color:{safe_color}16;color:{safe_color};'
        f'border:1px solid {safe_color}40">'
        f'<span style="width:6px;height:6px;border-radius:999px;background:{safe_color};display:inline-block"></span>'
        f"{html.escape(label)}</span>"
    )


def confidence_badge(level: str) -> str:
    colors = {"high": "#15803D", "medium": "#D97706", "low": "#DC2626"}
    label = str(level or "unknown")
    color = colors.get(label.lower(), "#6B7280")
    return _badge(label.title(), color)


def status_badge(status: str) -> str:
    colors = {
        "found": "#15803D",
        "complete": "#15803D",
        "partial": "#D97706",
        "insufficient": "#6B7280",
        "unavailable": "#6B7280",
        "pending": "#4F46E5",
        "failed": "#DC2626",
    }
    label = str(status or "unknown")
    color = colors.get(label.lower(), "#6B7280")
    return _badge(label.title(), color)


def _label(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _valid_url(value) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _render_list(items):
    if not items:
        st.caption("None provided")
    elif all(not isinstance(item, dict) for item in items):
        for item in items:
            st.markdown(f"- {item}")
    else:
        for item in items:
            if isinstance(item, dict):
                for key, value in item.items():
                    if value is None or value == "":
                        continue
                    if key in {"source", "source_url", "url"} and _valid_url(value):
                        st.markdown(f"[Source]({value})")
                    elif isinstance(value, (str, int, float, bool)):
                        st.markdown(f"**{_label(key)}:** {value}")
                    elif isinstance(value, list):
                        st.markdown(f"**{_label(key)}**")
                        _render_list(value)
            else:
                st.markdown(f"- {item}")


def _confidence_counts(analysis, market, competition):
    found = []
    overall = analysis.get("overall_confidence")
    if overall:
        found.append(str(overall))
    size = market.get("market_size") or {}
    if size.get("confidence"):
        found.append(str(size["confidence"]))
    for trend in market.get("growth_trends") or []:
        if isinstance(trend, dict) and trend.get("confidence"):
            found.append(str(trend["confidence"]))
    for competitor in competition.get("competitors") or []:
        if isinstance(competitor, dict) and competitor.get("confidence"):
            found.append(str(competitor["confidence"]))

    order = ("high", "medium", "low")
    counts = {name: 0 for name in order}
    other = 0
    for label in found:
        key = label.lower()
        if key in counts:
            counts[key] += 1
        else:
            other += 1
    labels = ["High", "Medium", "Low"]
    values = [counts["high"], counts["medium"], counts["low"]]
    if other:
        labels.append("Other")
        values.append(other)
    return labels, values


def _format_amount(value, currency="") -> str:
    """Compact money format, e.g. 12000000 INR -> 'INR 12.0M'."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return "N/A"
    for limit, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= limit:
            return f"{currency} {value / limit:.1f}{suffix}".strip()
    return f"{currency} {value:,.0f}".strip()


def _source_registry(analysis):
    return {
        item.get("source_id"): item
        for item in (analysis.get("quality_metadata") or {}).get("sources", [])
        if isinstance(item, dict) and item.get("source_id")
    }


def _source_links(source_ids, sources):
    links = []
    for source_id in source_ids or []:
        source = sources.get(source_id) or {}
        url = source.get("url")
        title = source.get("title") or source_id
        if _valid_url(str(url)):
            links.append(f"[{html.escape(str(title))}]({html.escape(str(url))})")
        else:
            links.append(html.escape(str(source_id)))
    return ", ".join(links)


def _render_v2_finding(finding, sources):
    if not isinstance(finding, dict):
        st.write(finding)
        return
    title = finding.get("title") or "Finding"
    st.markdown(f"**{html.escape(str(title))}**")
    if finding.get("description"):
        st.write(finding["description"])
    metadata = []
    if finding.get("evidence_status"):
        metadata.append(f"Evidence: {finding['evidence_status']}")
    if finding.get("confidence_level"):
        metadata.append(f"Confidence: {finding['confidence_level']}")
    if metadata:
        st.caption(" · ".join(metadata))
    if finding.get("source_ids"):
        st.markdown(f"Sources: {_source_links(finding['source_ids'], sources)}")
    for limitation in finding.get("limitations") or []:
        st.caption(f"Limitation: {limitation}")


def _show_analysis_v2(analysis: dict, project_name=None, analysis_status="complete"):
    market = analysis.get("market_analysis") or {}
    competition = analysis.get("competitor_analysis") or {}
    quality = analysis.get("quality_metadata") or {}
    sources = _source_registry(analysis)
    title = project_name or f"Project #{analysis.get('project_id', '')}".strip()

    st.markdown(f"<h2 class='va-result-title'>{html.escape(title)}</h2>", unsafe_allow_html=True)
    status_col, research_col, confidence_col = st.columns(3)
    with status_col:
        with st.container(border=True):
            st.caption("Analysis status")
            st.markdown(status_badge(analysis_status), unsafe_allow_html=True)
    with research_col:
        with st.container(border=True):
            st.caption("Research")
            st.markdown(status_badge(analysis.get("research_status")), unsafe_allow_html=True)
    with confidence_col:
        with st.container(border=True):
            st.caption("Evidence confidence")
            st.markdown(confidence_badge(quality.get("overall_confidence_level")), unsafe_allow_html=True)

    if market.get("summary"):
        with st.container(border=True):
            st.subheader("Executive Summary")
            st.write(market["summary"])

    left, right = st.columns([1.15, 0.85])
    with left:
        st.header("Market Analysis")
        if market.get("target_market_description"):
            st.subheader("Target Customers")
            st.write(market["target_market_description"])

        market_size = market.get("market_size") or {}
        estimates = [(key.upper(), market_size.get(key)) for key in ("tam", "sam", "som")]
        if any(value for _, value in estimates) or market_size.get("cagr_pct") is not None:
            st.subheader("Market Size")
            cols = st.columns(3)
            for col, (label, estimate) in zip(cols, estimates):
                with col:
                    if estimate:
                        value = estimate.get("value_usd") or estimate.get("value")
                        currency = "USD" if estimate.get("value_usd") is not None else estimate.get("currency") or ""
                        st.markdown(f"<div class='va-stat'><div class='va-stat-label'>{label}</div><div class='va-stat-value'>{html.escape(_format_amount(value, currency))}</div></div>", unsafe_allow_html=True)
                        if estimate.get("evidence_status") == "estimate":
                            st.caption(f"AI estimate · {estimate.get('confidence_level') or 'low'} confidence")
                        if estimate.get("source_ids"):
                            st.caption(f"Sources: {_source_links(estimate['source_ids'], sources)}")
                    else:
                        st.markdown(f"<div class='va-stat'><div class='va-stat-label'>{label}</div><div class='va-stat-value'>N/A</div></div>", unsafe_allow_html=True)
            if market_size.get("cagr_pct") is not None:
                st.caption(f"CAGR: {market_size['cagr_pct']}% {market_size.get('cagr_period') or ''}")
            methods = [estimate.get("methodology") for _, estimate in estimates if estimate and estimate.get("methodology")]
            if methods:
                st.caption("Method: " + "; ".join(methods))
            notes = next((estimate.get("limitations") for _, estimate in estimates if estimate and estimate.get("limitations")), [])
            if notes:
                with st.expander("Market size assumptions"):
                    _render_list(notes)

        trends = market.get("growth_trends") or {}
        if trends.get("summary") or trends.get("yearly_series"):
            st.subheader("Growth Trends")
            if trends.get("summary"):
                st.write(trends["summary"])
            observations = trends.get("yearly_series") or []
            if observations:
                st.dataframe(observations, use_container_width=True, hide_index=True)

        for key, heading in (("opportunities", "Growth Opportunities"), ("challenges", "Market Challenges")):
            findings = market.get(key) or []
            if findings:
                st.subheader(heading)
                for finding in findings:
                    with st.container(border=True):
                        _render_v2_finding(finding, sources)

        domains = analysis.get("domain_signals") or {}
        if domains:
            st.subheader("Domain Signals")
            rows = [{"Signal": _label(name), "Level": (value or {}).get("level", "unknown"), "Rationale": (value or {}).get("rationale", "")} for name, value in domains.items()]
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with right:
        st.header("Competitor Analysis")
        st.markdown(status_badge(competition.get("status")), unsafe_allow_html=True)
        if competition.get("status_reason"):
            st.write(competition["status_reason"])
        if competition.get("saturation_level"):
            st.caption(f"Saturation: {competition['saturation_level']}")
        for competitor in competition.get("competitors") or []:
            with st.container(border=True):
                st.markdown(f"**{html.escape(str(competitor.get('name') or 'Competitor'))}**")
                for key in ("competitor_type", "product_or_service", "positioning", "key_advantage", "key_gap", "market_position_description"):
                    if competitor.get(key):
                        st.markdown(f"**{_label(key)}:** {competitor[key]}")
                if competitor.get("source_ids"):
                    st.markdown(f"Sources: {_source_links(competitor['source_ids'], sources)}")
        diff = competition.get("differentiation_assessment") or {}
        if diff:
            st.subheader("Differentiation")
            st.write(diff.get("rationale") or "No differentiation rationale returned.")
            st.caption(f"Level: {diff.get('level', 'unknown')}")

    st.divider()
    missing = list(dict.fromkeys((quality.get("missing_information") or []) + (analysis.get("missing_information") or [])))
    assumptions = list(dict.fromkeys((quality.get("assumptions") or []) + (analysis.get("assumptions") or [])))
    missing_col, assumptions_col = st.columns(2)
    with missing_col:
        with st.container(border=True):
            st.subheader("Information Needed")
            _render_list(missing or ["None identified"])
    with assumptions_col:
        with st.container(border=True):
            st.subheader("Assumptions & Limitations")
            _render_list(assumptions or ["None identified"])
            for limitation in quality.get("research_limitations") or []:
                st.caption(limitation)

    if sources:
        st.subheader("Sources & Evidence")
        for source_id, source in sources.items():
            url = source.get("url")
            if _valid_url(str(url)):
                st.markdown(f"- [{html.escape(str(source.get('title') or source_id))}]({html.escape(str(url))})")
            else:
                st.markdown(f"- {html.escape(str(source.get('title') or source_id))}")

    with st.expander("Developer: Raw Analysis JSON", expanded=False):
        st.json(analysis)


def show_analysis(analysis: dict, project_name=None, analysis_status="complete"):
    analysis = analysis if isinstance(analysis, dict) else {}
    if analysis.get("schema_version") == "2.0" and "quality_metadata" in analysis:
        return _show_analysis_v2(analysis, project_name, analysis_status)
    market = analysis.get("market_analysis") or {}
    competition = analysis.get("competitor_analysis") or {}
    sources = []
    title = project_name or f"Project #{analysis.get('project_id', '')}".strip()

    st.markdown(f"<h2 class='va-result-title'>{html.escape(title)}</h2>", unsafe_allow_html=True)
    st.caption("Project analysis overview")
    status_col, confidence_col, model_col = st.columns(3)
    with status_col:
        with st.container(border=True):
            st.caption("Status")
            st.markdown(status_badge(analysis_status), unsafe_allow_html=True)
    with confidence_col:
        with st.container(border=True):
            st.caption("Overall confidence")
            st.markdown(
                confidence_badge(analysis.get("overall_confidence")),
                unsafe_allow_html=True,
            )
    with model_col:
        with st.container(border=True):
            st.caption("Model")
            st.write(analysis.get("model") or "Not provided")

    chart_labels, chart_values = _confidence_counts(analysis, market, competition)
    if any(chart_values):
        count_chart("Confidence signals in this analysis", chart_labels, chart_values)

    summary = market.get("market_summary")
    if summary:
        with st.container(border=True):
            st.subheader("Executive Summary")
            st.write(summary)

    st.divider()
    left, right = st.columns([1.15, 0.85])
    with left:
        st.header("Market Analysis")
        if market.get("target_market_description"):
            st.subheader("Target Customers")
            st.write(market["target_market_description"])

        size = market.get("market_size") or {}
        if any(size.get(key) is not None for key in ("value", "unit", "source", "confidence")):
            st.subheader("Market Size")
            with st.container(border=True):
                if size.get("value") is not None:
                    st.markdown(
                        f"<div class='va-score-value' style='font-size:1.8rem;color:#1B2430'>"
                        f"{html.escape(str(size['value']))} {html.escape(str(size.get('unit') or ''))}</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption("No market-size estimate provided")
                if size.get("confidence"):
                    st.markdown(confidence_badge(size["confidence"]), unsafe_allow_html=True)
                if size.get("source"):
                    if _valid_url(size["source"]):
                        st.markdown(f"[View source]({size['source']})")
                        sources.append(("Market size", size["source"]))
                    else:
                        st.caption(f"Source: {size['source']}")

        trends = market.get("growth_trends") or []
        if trends:
            st.subheader("Growth Trends")
            for trend in trends:
                with st.container(border=True):
                    if trend.get("trend"):
                        st.markdown(f"**{trend['trend']}**")
                    if trend.get("evidence"):
                        st.write(trend["evidence"])
                    if trend.get("confidence"):
                        st.markdown(confidence_badge(trend["confidence"]), unsafe_allow_html=True)
                    if trend.get("source_url") and _valid_url(trend["source_url"]):
                        st.markdown(f"[Evidence source]({trend['source_url']})")
                        sources.append((trend.get("trend") or "Growth trend", trend["source_url"]))

        opportunities = market.get("opportunities") or []
        if opportunities:
            st.subheader("Growth Opportunities")
            _render_list(opportunities)

        if market.get("data_date_range"):
            st.caption(f"Data period: {market['data_date_range']}")

    with right:
        st.header("Risks & Challenges")
        challenges = market.get("challenges") or []
        if not challenges:
            st.caption("No challenges were provided in this analysis.")
        for challenge in challenges:
            with st.container(border=True):
                if isinstance(challenge, dict):
                    title = challenge.get("challenge") or challenge.get("title")
                    if title:
                        st.markdown(f"**{title}**")
                    for key, value in challenge.items():
                        if key in {"challenge", "title"} or value is None or value == "":
                            continue
                        if key in {"source", "source_url", "url"} and _valid_url(value):
                            st.markdown(f"[Supporting source]({value})")
                            sources.append((title or "Challenge", value))
                        elif key.lower() in {"severity", "impact"}:
                            st.markdown(
                                f'<span style="background:#6B7280;color:white;border-radius:999px;'
                                f'padding:4px 10px;font-size:0.75rem;font-weight:600">'
                                f'{html.escape(_label(key))}: {html.escape(str(value))}</span>',
                                unsafe_allow_html=True,
                            )
                        elif isinstance(value, (str, int, float, bool)):
                            st.markdown(f"**{_label(key)}:** {value}")
                else:
                    st.write(challenge)

        st.header("Competitor Analysis")
        st.markdown(status_badge(competition.get("status")), unsafe_allow_html=True)
        if competition.get("status_reason"):
            st.write(competition["status_reason"])
        competitors = competition.get("competitors") or []
        if not competitors:
            st.info("Insufficient verified competitor information is available.")
        for competitor in competitors:
            with st.container(border=True):
                name = competitor.get("name") or "Competitor"
                if _valid_url(competitor.get("source_url")):
                    st.markdown(f"### [{name}]({competitor['source_url']})")
                    sources.append((name, competitor["source_url"]))
                else:
                    st.markdown(f"### {name}")
                for key in (
                    "description",
                    "positioning",
                    "products_or_services",
                    "strengths",
                    "weaknesses",
                    "gaps",
                ):
                    value = competitor.get(key)
                    if value:
                        st.markdown(f"**{_label(key)}**")
                        _render_list(value if isinstance(value, list) else [value])
                if competitor.get("confidence"):
                    st.markdown(confidence_badge(competitor["confidence"]), unsafe_allow_html=True)
                if "verified_from_search" in competitor:
                    st.caption(
                        "Verified from search"
                        if competitor["verified_from_search"]
                        else "Not verified from search"
                    )

        comparison = competition.get("comparison") or []
        if comparison:
            st.subheader("Competitive Comparison")
            if all(isinstance(row, dict) for row in comparison):
                st.dataframe(comparison, use_container_width=True, hide_index=True)
            else:
                _render_list(comparison)

        for key, heading in (
            ("competitive_advantages", "Competitive Strengths"),
            ("competitive_gaps", "Competitive Gaps"),
        ):
            values = competition.get(key) or []
            if values:
                st.subheader(heading)
                _render_list(values)

    st.divider()
    missing = analysis.get("missing_information") or []
    assumptions = analysis.get("assumptions") or []
    missing_col, assumptions_col = st.columns(2)
    with missing_col:
        with st.container(border=True):
            st.subheader("Information Needed")
            if missing:
                st.warning("These project details are missing or uncertain.")
                _render_list(missing)
            else:
                st.write("None identified")
    with assumptions_col:
        with st.container(border=True):
            st.subheader("Assumptions")
            if assumptions:
                st.caption("AI-generated assumptions — validate these before relying on them.")
                _render_list(assumptions)
            else:
                st.write("None identified")

    if sources:
        st.subheader("Sources & Evidence")
        for label, source in sources:
            st.markdown(f"- [{label}]({source})")

    with st.expander("Developer: Raw Analysis JSON", expanded=False):
        st.json(analysis)
