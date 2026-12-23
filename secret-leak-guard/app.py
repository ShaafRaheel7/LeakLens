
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

/* Narrow sidebar */
section[data-testid="stSidebar"] {
    background: #0b1018;
    border-right: 1px solid #202b38;
    min-width: 220px !important;
    max-width: 220px !important;
}

/* Sidebar branding */
.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 4px 28px 4px;
    font-size: 25px;
    font-weight: 800;
    color: #f5f7fa;
}

.sidebar-brand span {
    color: #16c5e0;
}

.block-container {
    max-width: 1250px;
    padding-top: 2.5rem;
    padding-bottom: 4rem;
}

h1, h2, h3 {
    color: #f5f7fa;
}

div.stButton > button {
    background: linear-gradient(90deg, #087fa5, #13b9d4);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 600;
}

div.stButton > button:hover {
    background: #16c5e0;
    color: white;
    border: none;
}

div[data-testid="stMetric"] {
    background: #111c28;
    border: 1px solid #263a4b;
    padding: 16px;
    border-radius: 12px;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #263a4b;
    border-radius: 10px;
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

# Sidebar branding
with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        🔐 <span>Leak</span>Lens
    </div>
    """, unsafe_allow_html=True)

    st.caption("AI Security Intelligence")
    st.divider()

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

navigation = st.navigation(
    [home, summary, reports],
    position="sidebar"
)

navigation.run()
