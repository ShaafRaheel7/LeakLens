
import streamlit as st

st.set_page_config(
    page_title="LeakLens",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Global styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: radial-gradient(
        ellipse at 50% 100%,
        #073b50 0%, #101820 40%, #090b10 85%
    );
    color: #f5f7fa;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0b1018;
    border-right: 1px solid #202b38;
    min-width: 220px !important;
    max-width: 220px !important;
}

/* Sidebar content layout */
section[data-testid="stSidebar"] > div {
    display: flex;
    flex-direction: column;
    height: 100%;
}

/* Navigation spacing */
[data-testid="stSidebarNav"] {
    flex: 1;
}

/* Bottom branding */
.sidebar-footer {
    margin-top: auto;
    padding: 18px 8px 12px 8px;
    border-top: 1px solid #202b38;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 9px;
    font-size: 23px;
    font-weight: 800;
    letter-spacing: -0.8px;
    color: #f5f7fa;
}

.sidebar-brand .accent {
    color: #16c5e0;
}

.sidebar-icon {
    font-size: 23px;
}

.sidebar-tagline {
    text-align: center;
    font-size: 10px;
    letter-spacing: 1.5px;
    color: #718096;
    margin-top: 5px;
    text-transform: uppercase;
}

/* Main content */
.block-container {
    max-width: 1250px;
    padding-top: 2.2rem;
    padding-bottom: 4rem;
}

/* Headings */
h1, h2, h3 {
    color: #f5f7fa;
}

h1 {
    font-size: 28px !important;
    font-weight: 700 !important;
}

h2 {
    font-size: 26px !important;
    font-weight: 600 !important;
}

h3 {
    font-size: 22px !important;
    font-weight: 600 !important;
}

/* General text */
p, label {
    font-size: 16px;
    line-height: 1.6;
    overflow-wrap: anywhere;
}

/* Buttons */
div.stButton > button {
    background: linear-gradient(90deg, #087fa5, #13b9d4);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.6rem 1.1rem;
    font-size: 13px;
    font-weight: 600;
}

div.stButton > button:hover {
    background: #16c5e0;
    color: white;
    border: none;
}

/* Compact metric cards */
div[data-testid="stMetric"] {
    background: #111c28;
    border: 1px solid #263a4b;
    padding: 12px 14px;
    border-radius: 12px;
    min-width: 0;
    overflow: hidden;
}

/* Metric labels */
[data-testid="stMetricLabel"] {
    font-size: 11px !important;
    color: #9aabba !important;
}

[data-testid="stMetricLabel"] p {
    font-size: 11px !important;
    line-height: 1.4 !important;
}

/* Metric values */
[data-testid="stMetricValue"] {
    font-size: 21px !important;
    line-height: 1.3 !important;
    white-space: normal !important;
    overflow-wrap: anywhere !important;
    word-break: break-word !important;
}

[data-testid="stMetricValue"] div {
    font-size: 21px !important;
    white-space: normal !important;
    overflow-wrap: anywhere !important;
}

/* Metric delta */
[data-testid="stMetricDelta"] {
    font-size: 10px !important;
}

/* Dataframes */
div[data-testid="stDataFrame"] {
    border: 1px solid #263a4b;
    border-radius: 10px;
}

/* Expanders */
div[data-testid="stExpander"] {
    border: 1px solid #263a4b;
    border-radius: 10px;
    background: rgba(17, 28, 40, 0.55);
}

div[data-testid="stExpander"] summary {
    font-size: 13px;
}

/* Captions */
.stCaption {
    font-size: 11px !important;
    color: #8293a5 !important;
}

/* Mobile layout */
@media (max-width: 768px) {
    .block-container {
        padding: 1.2rem 1rem 3rem 1rem;
    }

    section[data-testid="stSidebar"] {
        min-width: 0 !important;
        max-width: 85vw !important;
    }

    h1 {
        font-size: 24px !important;
    }

    h2 {
        font-size: 20px !important;
    }

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        font-size: 18px !important;
    }
}
</style>
""", unsafe_allow_html=True)


# Shared session data
if "findings" not in st.session_state:
    st.session_state.findings = []

if "repo_info" not in st.session_state:
    st.session_state.repo_info = {}

if "repo_summary" not in st.session_state:
    st.session_state.repo_summary = {}

if "repo_intelligence" not in st.session_state:
    st.session_state.repo_intelligence = None

if "intelligence_error" not in st.session_state:
    st.session_state.intelligence_error = None


# Navigation
home = st.Page(
    "pages/home.py",
    title="Dashboard",
    icon="🏠",
    default=True
)

summary = st.Page(
    "pages/summary.py",
    title="Repository Summary",
    icon="🧠"
)

reports = st.Page(
    "pages/reports.py",
    title="Security Reports",
    icon="🛡️"
)

model_evaluation = st.Page(
    "pages/model_evaluation.py",
    title="Model Evaluation",
    icon="📊"
)


navigation = st.navigation(
    [home, summary, reports, model_evaluation],
    position="sidebar"
)


# Bottom sidebar branding
with st.sidebar:
    st.markdown("""
    <div class="sidebar-footer">
        <div class="sidebar-brand">
            <span class="sidebar-icon">🔐</span>
            <span><span class="accent">Leak</span>Lens</span>
        </div>
        <div class="sidebar-tagline">
            Repository Security Intelligence
        </div>
    </div>
    """, unsafe_allow_html=True)


navigation.run()
