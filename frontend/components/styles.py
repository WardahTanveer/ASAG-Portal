
import streamlit as st

CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,0,0&display=swap');

/* ---------------- GENERAL ---------------- */

header[data-testid="stHeader"] {
    background: transparent;
}

#MainMenu,
footer {
    visibility: hidden;
}

.block-container {
    padding-top: 1.5rem;
    max-width: 1150px;
}

/* Hide heading anchor/link icons */
[data-testid="stHeaderActionElements"] {
    display: none !important;
}

/* ---------------- AUTH PAGES ---------------- */

.auth-brand {
    text-align: center;
    margin: 2.5rem 0 2rem;
}

.auth-brand-mark {
    width: 58px;
    height: 58px;
    margin: 0 auto 12px;
    border-radius: 17px;
    background: #6555df;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
}

.auth-brand-mark .material-symbols-rounded {
    font-family: 'Material Symbols Rounded';
    font-size: 38px;
    line-height: 1;
}

.auth-brand-name {
    font-family: 'Manrope', sans-serif;
    font-size: 23px;
    font-weight: 800;
    color: #20213b;
}

.auth-brand-subtitle {
    font-size: 12px;
    color: #9a9aae;
    margin-top: 2px;
}

.auth-heading {
    text-align: center;
    margin-bottom: 1.5rem;
}

.auth-heading h2 {
    font-family: 'Manrope', sans-serif;
    font-size: 25px;
    font-weight: 800;
    color: #20213b;
    margin-bottom: 6px;
}

.auth-heading p {
    font-size: 13px;
    color: #89899e;
    margin: 0;
}

.auth-footer {
    text-align: center;
    color: #89899e;
    font-size: 13px;
    margin-top: 1.2rem;
}

/* Hide sidebar on authentication pages */
body:has(.auth-brand) [data-testid="stSidebar"] {
    display: none;
}

/* ---------------- SIDEBAR ---------------- */

[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid #ececf3;
    width: 248px !important;
    min-width: 248px !important;
    max-width: 248px !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    height: 100%;
}

[data-testid="stSidebarUserContent"] {
    min-height: 100%;
    display: flex;
    flex-direction: column;
    padding-top: 0 !important;
}

[data-testid="stSidebarUserContent"] > div:first-child {
    flex: 1 0 auto;
}

/* Fixed width: hide resize handle */
[data-testid="stSidebarResizer"] {
    display: none !important;
}

[data-testid="stSidebar"] > div:first-child {
    padding: 0 17px 14px !important;
    height: 100vh;
    overflow-y: auto !important;
}

[data-testid="stSidebarHeader"] {
    min-height: 0 !important;
    padding: 0 !important;
}

[data-testid="stSidebarUserContent"] {
    padding-top: 0 !important;
}

/* Brand header */

.brand-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 0 5px;
    margin: 0 0 27px;
}

.brand-mark {
    width: 48px;
    height: 48px;
    min-width: 48px;
    border-radius: 14px;
    background: #6555df;
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
}

.brand-mark .material-symbols-rounded {
    font-family: 'Material Symbols Rounded';
    font-size: 34px;
    font-weight: 500;
    line-height: 1;
}

.brand-text {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: flex-start;
    min-width: 0;
    transform: translateY(1px);
}

.brand-name {
    font-family: 'Manrope', sans-serif;
    font-size: 17px;
    font-weight: 800;
    color: #20213b;
    line-height: 1.35;
    white-space: nowrap;
}

.brand-subtitle {
    font-family: 'DM Sans', sans-serif;
    font-size: 10px;
    font-weight: 500;
    color: #9a9aae;
    line-height: 1.4;
    margin: 0 !important;
    padding: 0 !important;
    white-space: nowrap;
}

/* Purple brand icon */

[data-testid="stSidebar"] .st-key-brand_button [data-testid="stIconMaterial"] {
    background: #6555df;
    color: #ffffff;
    width: 44px;
    min-width: 44px;
    height: 44px;
    border-radius: 13px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    flex-shrink: 0;
}

/* Brand subtitle */

.brand-subtitle {
    color: #9a9aae;
    font-family: 'DM Sans', sans-serif;
    font-size: 10px;
    margin: -3px 0 27px 61px;
}

/* Navigation caption */

.sidebar-caption {
    color: #a0a0b2;
    font-family: 'DM Sans', sans-serif;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.15px;
    margin: 0 0 10px 11px;
}

/* Navigation buttons */

[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    border: none !important;
    border-radius: 9px;
    min-height: 40px;
    padding: 10px 11px;
    display: flex;
    align-items: center;
    justify-content: flex-start !important;
    text-align: left !important;
    gap: 12px;
    font-family: 'DM Sans', sans-serif;
    font-size: 13px;
    font-weight: 500;
    color: #77788e !important;
    background: transparent !important;
    box-shadow: none !important;
    transition: background 0.15s ease, color 0.15s ease;
}

[data-testid="stSidebar"] .stButton > button:hover {
    background: #f0eeff !important;
    color: #6555df !important;
}

/* Force navigation content to the left */

[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start !important;
    text-align: left !important;
}

[data-testid="stSidebar"] .stButton > button > div {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: flex-start !important;
    gap: 12px;
}

[data-testid="stSidebar"] .stButton > button p {
    text-align: left !important;
    margin: 0 !important;
}

/* Active navigation */

[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #f0eeff !important;
    color: #6555df !important;
    font-weight: 700;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    background: #e9e6ff !important;
    color: #5141c8 !important;
}

/* Navigation icons */

[data-testid="stSidebar"] .stButton [data-testid="stIconMaterial"] {
    font-size: 19px;
    flex-shrink: 0;
}

/* Settings */

[data-testid="stSidebar"] .st-key-settings_button > button {
    opacity: 0.45;
}



/* ---------------- PROFILE ---------------- */

.profile {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 5px 5px;
}

.avatar {
    width: 35px;
    height: 35px;
    min-width: 35px;
    border-radius: 50%;
    background: #eeeaff;
    color: #6555df;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'DM Sans', sans-serif;
    font-size: 11px;
    font-weight: 700;
}

.profile-info {
    flex: 1;
    min-width: 0;
}

.profile-name {
    font-family: 'DM Sans', sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #20213b;
}

.profile-role {
    display: block;
    font-family: 'DM Sans', sans-serif;
    font-size: 10px;
    color: #9a9aae;
    margin-top: 4px;
}


/* ---------------- PROFILE MENU ---------------- */

/* Profile row */
.profile {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 0;
    min-width: 0;
}

.avatar {
    width: 35px;
    height: 35px;
    min-width: 35px;
    border-radius: 50%;
    background: #eeeaff;
    color: #6555df;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'DM Sans', sans-serif;
    font-size: 11px;
    font-weight: 700;
}

.profile-info {
    flex: 1;
    min-width: 0;
}

.profile-name {
    font-family: 'DM Sans', sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #20213b;
    overflow-wrap: anywhere;
}

.profile-role {
    display: block;
    font-family: 'DM Sans', sans-serif;
    font-size: 10px;
    color: #9a9aae;
    margin-top: 4px;
}

/* Three-dot popover */
[data-testid="stSidebar"] [data-testid="stPopover"] > button {
    width: 34px !important;
    min-width: 34px !important;
    height: 34px !important;
    min-height: 34px !important;
    padding: 0 !important;
    border: none !important;
    border-radius: 8px !important;
    background: transparent !important;
    box-shadow: none !important;
    color: #9292a5 !important;
}

/* Hide only the expand_more Material Symbol */
[data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
    font-size: 20px;
}

[data-testid="stPopoverButton"] [data-testid="stIconMaterial"]:has(+ *) {
    display: inline-flex;
}

[data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
    line-height: 1;
}

/* Hide the second icon container */
[data-testid="stPopoverButton"] > div > div:last-child {
    display: none !important;
}

[data-testid="stSidebar"] [data-testid="stPopover"] > button:hover {
    background: #f0eeff !important;
    color: #6555df !important;
}

/* Popover content */
.profile-popover-email {
    font-family: 'DM Sans', sans-serif;
    font-size: 12px;
    color: #89899e;
    overflow-wrap: anywhere;
}

/* Center the three-dot icon in the popover button */
[data-testid="stSidebar"] [data-testid="stPopoverButton"] {
    padding: 0 !important;
}

[data-testid="stSidebar"] [data-testid="stPopoverButton"] > div {
    display: flex !important;
    justify-content: center !important;
    align-items: center !important;
    width: 100% !important;
}

[data-testid="stSidebar"] [data-testid="stPopoverButton"] > div > div:first-child {
    flex: 1 !important;
    display: flex !important;
    justify-content: center !important;
    align-items: center !important;
}

[data-testid="stSidebar"] [data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
    margin: 0 !important;
    padding: 0 !important;
    transform: translateX(-2px);
}

/* Logout */
[data-testid="stSidebar"] .st-key-sidebar_logout button {
    color: #d34b58 !important;
}

[data-testid="stSidebar"] .st-key-sidebar_logout button:hover {
    background: #fff0f0 !important;
}


/* ---------------- SHARED UI ---------------- */

[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px;
    border-color: #e8e6fb;
    background: #ffffff;
}

.banner {
    background: linear-gradient(90deg, #5b4fd6, #8b7cf6);
    color: #ffffff;
    border-radius: 16px;
    padding: 26px 32px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 18px;
}

.banner h2 {
    margin: 0 0 4px;
    color: #ffffff;
    font-size: 1.7rem;
}

.banner p {
    margin: 0;
    opacity: 0.92;
}

.banner .big {
    font-size: 3.2rem;
}

.stat {
    background: #ffffff;
    border: 1px solid #e8e6fb;
    border-radius: 14px;
    padding: 16px 18px;
    display: flex;
    gap: 14px;
    align-items: center;
}

.stat .ic {
    font-size: 1.6rem;
    background: #ece9ff;
    border-radius: 12px;
    padding: 8px 11px;
}

.stat .lb {
    font-size: 0.8rem;
    color: #6b7080;
}

.stat .vl {
    font-size: 1.6rem;
    font-weight: 700;
}

.pill {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
}

.timer {
    background: #ece9ff;
    color: #5b4fd6;
    border-radius: 999px;
    padding: 8px 14px;
    font-weight: 700;
    text-align: center;
}

.bar {
    background: #e6e3fb;
    border-radius: 99px;
    height: 10px;
    overflow: hidden;
}

.bar > div {
    background: #5b4fd6;
    height: 10px;
}

.hero {
    background: #e9e6fd;
    border-radius: 16px;
    padding: 20px 26px;
    display: flex;
    gap: 20px;
    align-items: center;
    margin-bottom: 10px;
}

.hero .ic {
    font-size: 2.6rem;
}

.hero h2 {
    margin: 0;
}

.hero p {
    margin: 2px 0 0;
    color: #4b4f6b;
}

table.bd {
    width: 100%;
    border-collapse: collapse;
    background: #ffffff;
    border: 1px solid #e8e6fb;
    border-radius: 12px;
}

table.bd td,
table.bd th {
    padding: 12px 14px;
    border-bottom: 1px solid #eeecfb;
    text-align: left;
    vertical-align: top;
    font-size: 0.92rem;
}

table.bd th {
    color: #6b7080;
    font-weight: 600;
    background: #faf9ff;
}

/* ---------------- COURSES ---------------- */

/* COURSE CARDS */
[class*="st-key-course-card-"],
[class*="st-key-course-card-dashboard-"],
[class*="st-key-student-course-card-"] {
    background: #ffffff !important;
    border: 1px solid #eceaf5 !important;
    border-radius: 14px !important;
}

[class*="st-key-course-card-"] [data-testid="stVerticalBlock"],
[class*="st-key-course-card-dashboard-"] [data-testid="stVerticalBlock"],
[class*="st-key-student-course-card-"] [data-testid="stVerticalBlock"] {
    background: #ffffff !important;
}

/* PAGE BANNER */
.page-banner {
    display: flex;
    align-items: center;
    gap: 16px;
    background: linear-gradient(110deg, #f1efff, #f8f7ff);
    border: 1px solid #ebe8ff;
    border-radius: 16px;
    padding: 22px 24px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
}

.page-banner-icon {
    width: 48px;
    height: 48px;
    min-width: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 13px;
    background: #e3dfff;
    color: #6555df;
}

.page-banner-icon span {
    font-size: 27px;
}

.page-banner-content {
    flex: 1;
}

.page-banner-title {
    font-family: 'Manrope', sans-serif;
    font-size: 23px;
    font-weight: 800;
    color: #292943;
}

.page-banner-subtitle {
    font-size: 13px;
    color: #85839e;
    margin-top: 3px;
}

.page-banner-decoration {
    color: #d4cef9;
    margin-right: 12px;
}

.page-banner-decoration span {
    font-size: 55px;
}


/* COURSE LANDING PAGE */

.course-workspace {
    background: linear-gradient(
        115deg,
        #e9e8ff 0%,
        #f2f0ff 52%,
        #f9f7ff 100%
    );
    border: 1px solid #e5e1ff;
    border-radius: 18px;
    padding: 27px 28px;
    margin: 8px 0 25px;
}

.course-workspace-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.1px;
    text-transform: uppercase;
    color: #7770c9;
    margin-bottom: 7px;
}

.course-workspace-title {
    font-family: 'Manrope', sans-serif;
    font-size: 26px;
    font-weight: 800;
    color: #292943;
    line-height: 1.25;
}

.course-workspace-description {
    font-size: 13px;
    color: #77758f;
    margin-top: 7px;
}

.course-workspace-stat {
    background: rgba(255,255,255,0.72);
    border: 1px solid #e5e1ff;
    border-radius: 13px;
    padding: 15px 20px;
    min-width: 105px;
    text-align: center;
}

.course-workspace-stat-value {
    font-family: 'Manrope', sans-serif;
    font-size: 25px;
    font-weight: 800;
    color: #6555df;
}

.course-workspace-stat-label {
    font-size: 11px;
    color: #85839e;
    font-weight: 600;
}


/* COURSE LANDING PAGE CARDS */

[class*="st-key-course-material-"],
[class*="st-key-course-assessment-"] {
    background: #ffffff !important;
    border: 1px solid #eceaf5 !important;
    border-radius: 14px !important;
}

[class*="st-key-course-material-"] [data-testid="stVerticalBlock"],
[class*="st-key-course-assessment-"] [data-testid="stVerticalBlock"] {
    background: #ffffff !important;
}

/* SOFT LAVENDER PRIMARY BUTTONS */

.stButton > button[kind="primary"],
.stLinkButton > a[kind="primary"],
[data-testid="stBaseButton-primary"] {
    background-color: #887BE8 !important;
    color: #ffffff !important;
    border: 1px solid #887BE8 !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
}

.stButton > button[kind="primary"]:hover,
.stLinkButton > a[kind="primary"]:hover,
[data-testid="stBaseButton-primary"]:hover {
    background-color: #7668D8 !important;
    border-color: #7668D8 !important;
    color: #ffffff !important;
}

</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)