LCARS_CSS = """
<style>
    .stApp {
        background-color: #05070d;
        color: #f8fafc;
        font-family: 'Segoe UI', 'Roboto', sans-serif;
    }
    [data-testid="stSidebar"] {
        background-color: #0a0e1a;
        border-right: 4px solid #ff9900;
    }
    .lcars-header {
        background: linear-gradient(90deg, #ff9900 0%, #ff9900 18%, #9999ff 18.5%, #9999ff 82%, #cc6699 82.5%, #cc6699 100%);
        padding: 3px;
        border-radius: 20px 6px 6px 20px;
        margin-bottom: 14px;
    }
    .lcars-header-inner {
        background-color: #05070d;
        border-radius: 17px 4px 4px 17px;
        padding: 12px 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .lcars-title {
        color: #ff9900;
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: 2.5px;
        text-transform: uppercase;
        margin: 0;
    }
    .lcars-subtitle {
        color: #9999ff;
        font-size: 0.85rem;
        letter-spacing: 1.5px;
        text-transform: uppercase;
    }
    .lcars-pill {
        background-color: #ff9900;
        color: #05070d;
        font-weight: 800;
        padding: 4px 14px;
        border-radius: 14px;
        font-size: 0.82rem;
        letter-spacing: 1px;
        text-transform: uppercase;
    }
    div[data-testid="metric-container"] {
        background-color: #0d1324;
        border-left: 6px solid #ff9900;
        border-top: 1px solid #1e293b;
        border-right: 1px solid #1e293b;
        border-bottom: 1px solid #1e293b;
        padding: 12px 16px;
        border-radius: 4px 12px 12px 4px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #111827;
        border: 1px solid #334155;
        border-radius: 14px 14px 2px 2px;
        padding: 8px 16px;
        color: #9999ff;
        font-weight: 700;
        letter-spacing: 0.6px;
        text-transform: uppercase;
        font-size: 0.80rem;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ff9900 !important;
        color: #05070d !important;
        border-color: #ff9900 !important;
    }
    .lcars-card {
        background-color: #0d1324;
        border: 1px solid #334155;
        border-left: 8px solid #9999ff;
        border-radius: 6px 14px 14px 6px;
        padding: 14px 18px;
        margin-top: 10px;
    }
</style>
"""
