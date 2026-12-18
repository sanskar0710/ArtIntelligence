import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from analytics.conversational_analytics_engine import ask_analytics

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

HYBRID_DIR = PROJECT_ROOT / "data" / "hybrid"
REVENUE_DIR = PROJECT_ROOT / "reports" / "revenue"

SUBSCRIBER_DIR = PROJECT_ROOT / "reports" / "subscriber_intelligence"
OWNER_DIR = PROJECT_ROOT / "reports" / "artwork_owner_intelligence"
ADMIN_DIR = PROJECT_ROOT / "reports" / "platform_admin_intelligence"

st.set_page_config(
    page_title="ArtIntelligence | Business Intelligence",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# THEME SETTINGS
# --------------------------------------------------

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

st.sidebar.toggle(
    "Dark Mode",
    key="dark_mode"
)

is_dark = st.session_state.dark_mode

if is_dark:
    page_bg = "#0e1117"
    card_bg = "#1e2533"
    sidebar_bg = "#161b26"
    text_color = "#f0f2f6"
    border_color = "#343b4a"
    chart_template = "plotly_dark"
else:
    page_bg = "#f7f8fc"
    card_bg = "#ffffff"
    sidebar_bg = "#ffffff"
    text_color = "#20243a"
    border_color = "#e8eaf2"
    chart_template = "plotly_white"

px.defaults.template = chart_template


# --------------------------------------------------
# DARK MODE FIX: CHART RENDER HELPER
# --------------------------------------------------
# Streamlit's default plotly theme ("streamlit") overrides the plotly
# template colours with Streamlit's own (light) theme, which makes chart
# titles, axis labels and tick labels dark-on-dark. In dark mode we switch
# that override off (theme=None) and apply explicit text/grid colours.
# In light mode behaviour is unchanged.

def render_chart(fig):  # DARK MODE FIX
    if is_dark:
        fig.update_layout(
            template=chart_template,
            font=dict(color=text_color),
            title_font=dict(color=text_color),
            legend=dict(font=dict(color=text_color)),
            paper_bgcolor=page_bg,
            plot_bgcolor=card_bg
        )
        fig.update_xaxes(
            color=text_color,
            gridcolor=border_color,
            linecolor=border_color,
            zerolinecolor=border_color,
            tickfont=dict(color=text_color),
            title_font=dict(color=text_color)
        )
        fig.update_yaxes(
            color=text_color,
            gridcolor=border_color,
            linecolor=border_color,
            zerolinecolor=border_color,
            tickfont=dict(color=text_color),
            title_font=dict(color=text_color)
        )
        st.plotly_chart(fig, use_container_width=True, theme=None)
    else:
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# DARK MODE FIX: EXTRA CSS (DARK MODE ONLY)
# --------------------------------------------------
# - st.info / st.warning / st.success / st.error boxes keep Streamlit's
#   light backgrounds while their text is light -> unreadable.
# - Text input wrapper and placeholder are dark-on-dark.

dark_extra_css = ""

if is_dark:
    dark_extra_css = f"""
    /* ---------- Alerts (info / warning / success / error) ---------- */
    [data-testid="stAlert"],
    [data-testid="stAlert"] > div,
    [data-testid="stAlert"] [data-baseweb="notification"],
    [data-testid="stAlertContainer"] {{
        background-color: {card_bg} !important;
        border: 1px solid {border_color} !important;
        border-radius: 10px;
    }}

    [data-testid="stAlert"] *,
    [data-testid="stAlertContainer"] * {{
        color: {text_color} !important;
    }}

    /* Info */
    [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]),
    [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) > div,
    [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) [data-baseweb="notification"] {{
        background-color: #12304d !important;
        border: 1px solid #1c6ea4 !important;
    }}

    /* Warning */
    [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]),
    [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) > div,
    [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) [data-baseweb="notification"] {{
        background-color: #3d3213 !important;
        border: 1px solid #a8861f !important;
    }}

    /* Success */
    [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]),
    [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) > div,
    [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) [data-baseweb="notification"] {{
        background-color: #12351f !important;
        border: 1px solid #2e8b4f !important;
    }}

    /* Error */
    [data-testid="stAlert"]:has([data-testid="stAlertContentError"]),
    [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) > div,
    [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) [data-baseweb="notification"] {{
        background-color: #3d1a1a !important;
        border: 1px solid #b03a3a !important;
    }}

    /* ---------- Text input ---------- */
    [data-testid="stTextInput"] [data-baseweb="input"],
    [data-testid="stTextInput"] [data-baseweb="base-input"] {{
        background-color: {card_bg} !important;
        border-color: {border_color} !important;
    }}

    [data-testid="stTextInput"] input {{
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
        caret-color: {text_color} !important;
    }}

    [data-testid="stTextInput"] input::placeholder {{
        color: #9aa3b5 !important;
        -webkit-text-fill-color: #9aa3b5 !important;
        opacity: 1 !important;
    }}
    """


# --------------------------------------------------
# DYNAMIC THEME STYLING
# --------------------------------------------------

st.markdown(f"""
<style>

    /* Main application */
    .stApp {{
        background-color: {page_bg};
        color: {text_color};
    }}

    [data-testid="stHeader"] {{
        background-color: {page_bg};
    }}

    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg} !important;
    }}

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        color: {text_color} !important;
    }}

    /* Main content text */
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp p,
    .stApp li,
    .stApp label,
    .stApp [data-testid="stMarkdownContainer"] {{
        color: {text_color};
    }}

    /* Metric cards */
    [data-testid="stMetric"] {{
        background-color: {card_bg};
        padding: 18px;
        border-radius: 12px;
        border: 1px solid {border_color};
    }}

    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {{
        color: {text_color} !important;
    }}

    /* Text inputs and text areas */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input {{
        background-color: {card_bg};
        color: {text_color} !important;
        border: 1px solid {border_color};
    }}

    /* Dropdowns and select boxes */
    [data-baseweb="select"] > div {{
        background-color: {card_bg};
        color: {text_color};
        border-color: {border_color};
    }}

    [data-baseweb="select"] span,
    [data-baseweb="select"] input {{
        color: {text_color} !important;
    }}

    [data-baseweb="popover"],
    [data-baseweb="menu"] {{
        background-color: {card_bg};
    }}

    [role="option"] {{
        color: {text_color} !important;
        background-color: {card_bg};
    }}

    /* Buttons */
    [data-testid="stButton"] button {{
        background-color: {card_bg};
        color: {text_color} !important;
        border: 1px solid {border_color};
        border-radius: 8px;
    }}

    [data-testid="stButton"] button:hover {{
        border-color: {text_color};
    }}

    /* Tabs */
    [data-testid="stTabs"] button {{
        color: {text_color} !important;
    }}

    /* Expanders */
    [data-testid="stExpander"] {{
        background-color: {card_bg};
        border: 1px solid {border_color};
        border-radius: 10px;
    }}

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p {{
        color: {text_color} !important;
    }}

    /* Radio buttons and checkboxes */
    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label,
    [data-testid="stToggle"] label {{
        color: {text_color} !important;
    }}

    /* Data tables */
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {{
        border: 1px solid {border_color};
        border-radius: 10px;
    }}

    /* Alerts and information messages */
    [data-testid="stAlert"] {{
        border-radius: 10px;
    }}

    [data-testid="stAlert"] [data-testid="stMarkdownContainer"],
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {{
        color: {text_color} !important;
    }}

    /* Form labels and help text */
    [data-testid="stWidgetLabel"],
    [data-testid="stHelp"],
    .stTooltipIcon {{
        color: {text_color} !important;
    }}

    {dark_extra_css}

</style>
""", unsafe_allow_html=True)



# --------------------------------------------------
# DATA LOADER
# --------------------------------------------------

@st.cache_data
def load_csv(path):
    path = Path(path)

    if path.exists():
        return pd.read_csv(path)

    return pd.DataFrame()


def metric_value(df, column, default=0):
    if df.empty or column not in df.columns:
        return default
    return df[column].iloc[0]


# --------------------------------------------------
# LOAD REPORTS
# --------------------------------------------------

@st.cache_data
def load_dashboard_data():

    data = {
        "subscribers": load_csv(HYBRID_DIR / "subscribers.csv"),
        "subscriptions": load_csv(HYBRID_DIR / "subscriptions.csv"),
        "artworks": load_csv(HYBRID_DIR / "artworks.csv"),
        "owners": load_csv(HYBRID_DIR / "owners.csv"),
        "devices": load_csv(HYBRID_DIR / "devices.csv"),
        "playbacks": load_csv(HYBRID_DIR / "playbacks.csv"),

        "subscriber_activity": load_csv(
            SUBSCRIBER_DIR / "subscriber_engagement_summary.csv"
        ),
        "recommendations": load_csv(
            SUBSCRIBER_DIR / "personalized_recommendations.csv"
        ),

        "owner_performance": load_csv(
            OWNER_DIR / "owner_performance.csv"
        ),
        "top_artworks": load_csv(
            OWNER_DIR / "top_performing_artworks.csv"
        ),
        "owner_earnings": load_csv(
            OWNER_DIR / "owner_revenue_summary.csv"
        ),

        "admin_metrics": load_csv(
            ADMIN_DIR / "platform_subscription_metrics.csv"
        ),
        "churn": load_csv(
            ADMIN_DIR / "subscriber_churn_risk.csv"
        ),
        "devices_analysis": load_csv(
            ADMIN_DIR / "device_utilization.csv"
        ),
        "anomalies": load_csv(
            ADMIN_DIR / "playback_anomalies.csv"
        ),
        "subscription_performance": load_csv(
            ADMIN_DIR / "subscription_performance.csv"
        ),
        "forecast": load_csv(
            ADMIN_DIR / "platform_revenue_forecast.csv"
        ),
        "business_recommendations": load_csv(
            ADMIN_DIR / "platform_business_recommendations.csv"
        ),

        "monthly_revenue": load_csv(
            REVENUE_DIR / "monthly_playback_revenue.csv"
        ),
        "category_revenue": load_csv(
            REVENUE_DIR / "category_revenue.csv"
        ),

        "regional_revenue": load_csv(
            REVENUE_DIR / "regional_revenue.csv"
        ),

        "ml_predictions": load_csv(
            PROJECT_ROOT / "data" / "processed" /
            "artwork_popularity_oof_predictions.csv"
        ),

        "ml_feature_importance": load_csv(
            PROJECT_ROOT / "reports" / "ml" /
            "artwork_popularity_binary_feature_importance.csv"
        )
    }

    return data


data = load_dashboard_data()


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("🎨 ArtIntelligence")
st.sidebar.caption("AI-Powered Content & Business Intelligence")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Subscriber Intelligence",
        "Artwork Owner Intelligence",
        "Platform Administration",
        "Revenue Intelligence",
        "ML Prediction Centre",
        "Conversational Analytics"
    ]
)

st.sidebar.divider()

st.sidebar.caption("Data Information")
st.sidebar.write("Artwork catalogue: Real WikiArt metadata")
st.sidebar.write("Platform activity: Simulated data")

st.sidebar.caption("ArtIntelligence | 2026")


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

if page == "Executive Overview":

    st.title("Executive Overview")
    st.caption(
        "A unified view of content performance, subscribers, "
        "artwork owners and platform revenue."
    )

    subscribers = data["subscribers"]
    artworks = data["artworks"]
    playbacks = data["playbacks"]
    owners = data["owners"]
    subscriptions = data["subscriptions"]

    admin_metrics = data["admin_metrics"]

    total_subscribers = (
        subscribers["subscriber_id"].nunique()
        if not subscribers.empty else 0
    )

    total_artworks = (
        artworks["artwork_id"].nunique()
        if not artworks.empty else 0
    )

    total_playbacks = len(playbacks)

    total_owners = (
        owners["owner_id"].nunique()
        if not owners.empty else 0
    )

    active_subscribers = metric_value(
        admin_metrics, "active_subscribers"
    )

    subscription_mrr = metric_value(
        admin_metrics, "active_subscription_mrr"
    )

    st.subheader("Platform Performance")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Subscribers", f"{total_subscribers:,}")
    col2.metric("Active Subscribers", f"{int(active_subscribers):,}")
    col3.metric("Total Artworks", f"{total_artworks:,}")

    col4, col5, col6 = st.columns(3)

    col4.metric("Total Playbacks", f"{total_playbacks:,}")
    col5.metric("Artwork Owners", f"{total_owners:,}")
    col6.metric("Subscription MRR", f"₹{subscription_mrr:,.2f}")

    st.divider()

    # Monthly Revenue

    st.subheader("Monthly Playback Revenue")

    monthly = data["monthly_revenue"]

    if not monthly.empty and "month" in monthly.columns:

        monthly["month"] = pd.to_datetime(
            monthly["month"], errors="coerce"
        )

        monthly = monthly.dropna(subset=["month"])

        revenue_column = (
            "platform_revenue"
            if "platform_revenue" in monthly.columns
            else "gross_revenue"
        )

        fig = px.line(
            monthly,
            x="month",
            y=revenue_column,
            markers=True,
            title="Monthly Platform Playback Revenue"
        )

        fig.update_layout(
            template=chart_template,  # DARK MODE FIX (was hard-coded "plotly_white")
            xaxis_title="Month",
            yaxis_title="Revenue"
        )

        render_chart(fig)  # DARK MODE FIX

    else:
        st.info("Monthly revenue data is unavailable.")

    # Subscription distribution

    st.subheader("Subscription Distribution")

    if not subscriptions.empty:

        plan_counts = subscriptions.groupby(
            "subscription_type"
        ).size().reset_index(name="subscribers")

        fig = px.pie(
            plan_counts,
            names="subscription_type",
            values="subscribers",
            hole=0.45,
            title="Subscribers by Subscription Plan"
        )

        render_chart(fig)  # DARK MODE FIX

    # Category revenue

    st.subheader("Content Category Performance")

    category = data["category_revenue"]

    if not category.empty:

        category_column = (
            "platform_category"
            if "platform_category" in category.columns
            else "category"
        )

        if category_column in category.columns:

            value_column = (
                "gross_revenue"
                if "gross_revenue" in category.columns
                else "platform_revenue"
            )

            if value_column in category.columns:

                fig = px.bar(
                    category.sort_values(
                        value_column, ascending=False
                    ),
                    x=category_column,
                    y=value_column,
                    title="Revenue by Artwork Category"
                )

                render_chart(fig)  # DARK MODE FIX


# --------------------------------------------------
# SUBSCRIBER INTELLIGENCE
# --------------------------------------------------

elif page == "Subscriber Intelligence":

    st.title("Subscriber Intelligence")
    st.caption("Understand subscriber behaviour and content preferences.")

    activity = data["subscriber_activity"]
    recommendations = data["recommendations"]

    if not activity.empty:

        col1, col2, col3 = st.columns(3)

        col1.metric("Analyzed Subscribers", f"{len(activity):,}")

        engaged = (
    activity["engagement_level"]
    .astype(str)
    .str.strip()
    .str.lower()
    .eq("high")
    .sum()
    if "engagement_level" in activity.columns else 0
)

        col2.metric("Engaged Subscribers", f"{engaged:,}")

        col3.metric(
            "Recommendations Generated",
            f"{len(recommendations):,}"
        )

        if "engagement_level" in activity.columns:

            segments = activity["engagement_level"].value_counts(
            ).reset_index()

            segments.columns = ["Engagement Level", "Subscribers"]

            fig = px.bar(
                segments,
                x="Engagement Level",
                y="Subscribers",
                color="Engagement Level",
                title="Subscriber Engagement level"
            )

            render_chart(fig)  # DARK MODE FIX

        st.subheader("Subscriber Activity")

        st.dataframe(
            activity.head(100),
            use_container_width=True
        )

    else:
        st.warning("Subscriber intelligence reports not found.")

    if not recommendations.empty:

        st.subheader("Personalized Artwork Recommendations")

        st.dataframe(
            recommendations.head(100),
            use_container_width=True
        )


# --------------------------------------------------
# ARTWORK OWNER INTELLIGENCE
# --------------------------------------------------

elif page == "Artwork Owner Intelligence":

    st.title("Artwork Owner Intelligence")
    st.caption("Explore artwork performance and owner earnings.")

    owners = data["owner_performance"]
    top_artworks = data["top_artworks"]

    if not owners.empty:

        col1, col2, col3 = st.columns(3)

        col1.metric("Owners Analyzed", f"{len(owners):,}")

        earnings_column = (
            "owner_earnings"
            if "owner_earnings" in owners.columns
            else None
        )

        total_earnings = (
            owners[earnings_column].sum()
            if earnings_column else 0
        )

        col2.metric("Total Owner Earnings", f"₹{total_earnings:,.2f}")

        col3.metric(
            "Top Artwork Records",
            f"{len(top_artworks):,}"
        )

        if earnings_column and "owner_name" in owners.columns:

            chart_data = owners.nlargest(
                10, earnings_column
            )

            fig = px.bar(
                chart_data,
                x="owner_name",
                y=earnings_column,
                title="Top 10 Artwork Owners by Earnings"
            )

            render_chart(fig)  # DARK MODE FIX

        st.subheader("Owner Performance")

        st.dataframe(
            owners,
            use_container_width=True
        )

    else:
        st.warning("Artwork owner reports not found.")

    if not top_artworks.empty:

        st.subheader("Top Performing Artworks")

        owner_display_columns = [
            "performance_rank",
            "artwork_title",
            "artist_name",
            "platform_category",
            "owner_id",
            "total_playbacks",
            "gross_revenue",
            "owner_earnings",
            "performance_status"
        ]

        available_columns = [
            col for col in owner_display_columns
            if col in top_artworks.columns
        ]

        st.dataframe(
            top_artworks[available_columns].head(100),
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# PLATFORM ADMINISTRATION
# --------------------------------------------------

elif page == "Platform Administration":

    st.title("Platform Administration")
    st.caption("Monitor subscriptions, churn risk, devices and anomalies.")

    metrics = data["admin_metrics"]
    churn = data["churn"]
    devices = data["devices_analysis"]
    anomalies = data["anomalies"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Subscribers",
        f"{int(metric_value(metrics, 'total_subscribers')):,}"
    )
    
    col2.metric(
    "Active Subscribers",
    f"{int(metric_value(metrics, 'active_subscribers')):,}"
    ) 

    col3.metric(
        "High Churn Risk",
        f"{(churn['churn_risk_level'] == 'High').sum():,}"
        if not churn.empty and "churn_risk_level" in churn.columns
        else "0"
    )

    col4.metric("Subscription MRR", f"₹{metric_value(metrics, 'active_subscription_mrr'):,.2f}")

    if not churn.empty and "churn_risk_level" in churn.columns:

        st.subheader("Subscriber Churn Risk")

        risk_counts = churn["churn_risk_level"].value_counts(
        ).reset_index()

        risk_counts.columns = ["Risk Level", "Subscribers"]

        fig = px.pie(
            risk_counts,
            names="Risk Level",
            values="Subscribers",
            hole=0.4
        )

        render_chart(fig)  # DARK MODE FIX

        st.dataframe(
            churn.head(100),
            use_container_width=True
        )

    if not devices.empty:

        st.subheader("Device Utilization")

        device_counts = devices[
            "device_activity_status"
        ].value_counts().reset_index()

        device_counts.columns = ["Status", "Devices"]

        fig = px.bar(
            device_counts,
            x="Status",
            y="Devices",
            title="Device Activity Status"
        )

        render_chart(fig)  # DARK MODE FIX

    if not anomalies.empty:

        st.subheader("Playback Anomaly Records")

        st.dataframe(
            anomalies.head(100),
            use_container_width=True
        )

    recommendations = data["business_recommendations"]

    if not recommendations.empty:

        st.subheader("Platform Business Recommendations")

        st.dataframe(
            recommendations,
            use_container_width=True
        )


# --------------------------------------------------
# REVENUE INTELLIGENCE
# --------------------------------------------------

elif page == "Revenue Intelligence":

    st.title("Revenue Intelligence")
    st.caption("Explore platform revenue, owner earnings and forecasts.")

    monthly = data["monthly_revenue"]
    forecast = data["forecast"]
    regional = data["regional_revenue"]

    if not monthly.empty:

        revenue_column = (
            "gross_revenue"
            if "gross_revenue" in monthly.columns
            else "platform_revenue"
        )

        if revenue_column in monthly.columns:

            st.metric(
                "Total Historical Playback Revenue",
                f"₹{monthly[revenue_column].sum():,.2f}"
            )

            monthly["month"] = pd.to_datetime(
                monthly["month"], errors="coerce"
            )

            fig = px.bar(
                monthly,
                x="month",
                y=revenue_column,
                title="Historical Monthly Playback Revenue"
            )

            render_chart(fig)  # DARK MODE FIX

    if not forecast.empty:

        st.subheader("Three-Month Platform Revenue Forecast")

        st.dataframe(
            forecast,
            use_container_width=True
        )

        fig = px.line(
            forecast,
            x="forecast_month",
            y="forecast_platform_revenue",
            markers=True,
            title="Forecast Platform Revenue"
        )

        render_chart(fig)  # DARK MODE FIX

    if not regional.empty:

        st.subheader("Regional Revenue Analysis")

        if "country" in regional.columns and "gross_revenue" in regional.columns:

            regional_chart = regional.groupby(
                "country", as_index=False
            )["gross_revenue"].sum()

            
            top_regions = regional_chart.nlargest(
            10, "gross_revenue"
        )
  
            fig = px.bar(
                top_regions,
                x="country",
                y="gross_revenue",
                title="Top 10 Countries by Gross Revenuey"
            )

            render_chart(fig)  # DARK MODE FIX



# --------------------------------------------------
# ML PREDICTION CENTRE
# --------------------------------------------------

elif page == "ML Prediction Centre":

    st.title("ML Prediction Centre")
    st.caption(
        "Experimental artwork popularity analysis using "
        "out-of-fold machine learning predictions."
    )

    predictions = data["ml_predictions"].copy()
    importance = data["ml_feature_importance"].copy()

    if predictions.empty:
        st.error("Artwork prediction dataset not found.")

    else:
        # MODEL PERFORMANCE

        st.subheader("Model Performance")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("ROC-AUC", "0.650")
        col2.metric("Average Precision", "0.075")
        col3.metric("F1 Score", "0.127")
        col4.metric("Balanced Accuracy", "0.619")

        st.caption(
            "Metrics are from the experimental 5-fold "
            "out-of-fold evaluation."
        )

        st.divider()

        # PREDICTION SUMMARY

        st.subheader("Prediction Overview")

        total_artworks = len(predictions)

        played_count = (
            predictions["future_play_count"].gt(0).sum()
            if "future_play_count" in predictions.columns else 0
        )

        low_count = total_artworks - played_count

        avg_probability = (
            predictions["probability_of_play"].mean()
            if "probability_of_play" in predictions.columns else 0
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Artworks Evaluated", f"{total_artworks:,}")
        col2.metric("Actually Played", f"{played_count:,}")
        col3.metric("Not Played", f"{low_count:,}")
        col4.metric("Average Predicted Probability",
                    f"{avg_probability:.2%}")

        st.divider()

        # ARTWORK SEARCH

        st.subheader("Artwork Popularity Explorer")

        search_term = st.text_input(
            "Search artwork by title or artist"
        )

        filtered = predictions.copy()

        if search_term:
            title_match = filtered["artwork_title"].astype(str).str.contains(
                search_term, case=False, na=False
            )
            artist_match = filtered["artist_name"].astype(str).str.contains(
                search_term, case=False, na=False
            )
            filtered = filtered[title_match | artist_match]

        if "platform_category" in filtered.columns:
            categories = ["All Categories"] + sorted(
                filtered["platform_category"].dropna().unique().tolist()
            )

            selected_category = st.selectbox(
                "Filter by artwork category",
                categories
            )

            if selected_category != "All Categories":
                filtered = filtered[
                    filtered["platform_category"] == selected_category
                ]

        if not filtered.empty:

            selected_artwork = st.selectbox(
                "Select an artwork",
                filtered["artwork_title"].dropna().unique().tolist()
            )

            artwork = filtered[
                filtered["artwork_title"] == selected_artwork
            ].iloc[0]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Predicted Play Probability",
                f"{artwork['probability_of_play']:.2%}"
            )

            col2.metric(
                "Predicted Class",
                str(artwork["predicted_class"])
            )

            col3.metric(
                "Ranking Position",
                f"{int(artwork['ranking_position']):,}"
            )

            st.write("**Artist:**", artwork["artist_name"])
            st.write("**Category:**", artwork["platform_category"])
            st.write("**Genre:**", artwork["primary_genre"])
            st.write("**Historical Plays:**",
                     int(artwork["historical_play_count"]))
            st.write("**Actual Future Plays:**",
                     int(artwork["future_play_count"]))

        else:
            st.warning("No artworks match your search.")

        st.divider()

        # TOP RANKED ARTWORKS

        st.subheader("Highest-Ranked Artworks")

        top_artworks = predictions.sort_values(
            "ranking_position", ascending=True
        ).head(20)

        st.dataframe(
            top_artworks[
                [
                    "ranking_position",
                    "artwork_title",
                    "artist_name",
                    "platform_category",
                    "probability_of_play",
                    "predicted_class"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        # FEATURE IMPORTANCE

        st.divider()

        st.subheader("Model Feature Importance")

        if not importance.empty:

            importance_chart = importance.sort_values(
                "importance", ascending=False
            ).head(15).copy()

            importance_chart["feature"] = (
                importance_chart["feature"]
                .str.replace("categorical__", "", regex=False)
                .str.replace("numeric__", "", regex=False)
            )

            fig = px.bar(
                importance_chart.sort_values(
                    "importance", ascending=True
                ),
                x="importance",
                y="feature",
                orientation="h",
                title="Top 15 Features Influencing Model Predictions"
            )

            fig.update_layout(
                template=chart_template,
                xaxis_title="Feature Importance",
                yaxis_title="Model Feature",
                font=dict(color=text_color),
                paper_bgcolor=page_bg,
                plot_bgcolor=card_bg
            )

            render_chart(fig)  # DARK MODE FIX

        else:
            st.info("Feature importance data is unavailable.")

        # MODEL EVALUATION

        st.divider()

        st.subheader("Ranking Performance")

        ranking_data = pd.DataFrame({
            "Top Ranked Segment": [
                "Top 1%", "Top 3%", "Top 5%", "Top 10%", "Top 20%"
            ],
            "Precision (%)": [
                15.42, 11.76, 10.53, 9.21, 7.70
            ],
            "Lift": [
                4.14, 3.16, 2.83, 2.47, 2.07
            ]
        })

        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(
                ranking_data,
                x="Top Ranked Segment",
                y="Precision (%)",
                title="Precision at Top Ranking Segments"
            )
            
            fig.update_layout(
                template=chart_template,
                font=dict(color=text_color),
                paper_bgcolor=page_bg,
                plot_bgcolor=card_bg
            )
            render_chart(fig)  # DARK MODE FIX

        with col2:
            fig = px.line(
                ranking_data,
                x="Top Ranked Segment",
                y="Lift",
                markers=True,
                title="Ranking Lift Analysis"
            )
            
            
            fig.update_layout(
                template=chart_template,
                font=dict(color=text_color),
                paper_bgcolor=page_bg,
                plot_bgcolor=card_bg
            )
            
            render_chart(fig)  # DARK MODE FIX

        # MODEL LIMITATIONS

        st.divider()

        st.subheader("Model Interpretation & Limitations")

        st.info(
            "This is an experimental artwork popularity ranking model. "
            "It uses 5-fold out-of-fold predictions and simulated "
            "platform activity signals. The model identifies ranking "
            "patterns, not guaranteed future popularity."
        )

        st.warning(
            "The target dataset is highly imbalanced: approximately "
            "96.27% of artworks were not played in the evaluation "
            "period. Predictions should support prioritisation and "
            "content discovery, not automated business decisions."
        )






# --------------------------------------------------
# CONVERSATIONAL ANALYTICS - OLLAMA AI
# --------------------------------------------------

elif page == "Conversational Analytics":

    st.title("Conversational Analytics")

    st.caption(
        "AI-powered analytics assistant for subscribers, "
        "artworks, revenue, owners and platform performance."
    )

    st.info(
        "Powered by hybrid analytics: Python-based deterministic "
        "calculations combined with OpenRouter-powered AI explanations "
        "for flexible natural-language analytics. If AI generation is "
        "unavailable, the system falls back to Python-generated answers. "
        "All calculations use actual project datasets."
    )

    # --------------------------------------------------
    # SESSION STATE
    # --------------------------------------------------

    if "analytics_history" not in st.session_state:
        st.session_state.analytics_history = []

    # --------------------------------------------------
    # QUESTION INPUT
    # --------------------------------------------------

    st.subheader("Ask Your Analytics Assistant")

    with st.form("analytics_question_form"):

        question = st.text_input(
            "Enter your question",
            placeholder=(
                "Example: What percentage of subscribers "
                "have high churn risk?"
            )
        )

        submitted = st.form_submit_button(
            "Analyze Question",
            type="primary",
            use_container_width=True
        )

    # --------------------------------------------------
    # PROCESS QUESTION
    # --------------------------------------------------

    if submitted:

        if not question.strip():

            st.warning("Please enter an analytics question.")

        else:

            with st.spinner(
                "AI is interpreting your question and "
                "analyzing the platform data..."
            ):

                response = ask_analytics(question)

            st.session_state.analytics_history.append({
                "question": question,
                "response": response
            })

    # --------------------------------------------------
    # DISPLAY LATEST ANSWER
    # --------------------------------------------------

    if st.session_state.analytics_history:

        latest = st.session_state.analytics_history[-1]

        st.divider()

        st.subheader("Analytics Result")

        st.markdown(
            f"**Your question:** {latest['question']}"
        )

        response = latest["response"]

        if response.get("success"):

            st.success("Analysis completed successfully.")

            st.markdown("### AI Answer")

            st.markdown(response.get("answer", ""))

            # --------------------------------------------------
            # DISPLAY STRUCTURED RESULTS
            # --------------------------------------------------

            execution = response.get("execution", {})
            result = execution.get("result", {})

            if isinstance(result, dict):

                groups = result.get("groups")

                if groups:

                    st.markdown("### Detailed Results")

                    results_df = pd.DataFrame(groups)

                    st.dataframe(
                        results_df,
                        use_container_width=True,
                        hide_index=True
                    )

                    if "percentage" in results_df.columns:

                        percentage_columns = [
                            column
                            for column in results_df.columns
                            if column == "percentage"
                        ]

                        st.caption(
                            "Percentages are calculated from "
                            "the filtered dataset."
                        )

                elif result:

                    st.json(result)

            elif isinstance(result, list) and result:

                st.dataframe(
                    pd.DataFrame(result),
                    use_container_width=True,
                    hide_index=True
                )

            # --------------------------------------------------
            # QUERY DETAILS
            # --------------------------------------------------

            with st.expander("View AI Query Interpretation"):

                st.json(response.get("query", {}))

            # --------------------------------------------------
            # EXECUTION DETAILS
            # --------------------------------------------------

            with st.expander("View Calculation Details"):

                st.json(execution)

        elif response.get("needs_clarification"):

            st.warning(
                response.get(
                    "message",
                    "Please clarify your question."
                )
            )

        else:

            st.error(
                response.get(
                    "message",
                    "Unable to process your question."
                )
            )

    # --------------------------------------------------
    # CONVERSATION HISTORY
    # --------------------------------------------------

    if st.session_state.analytics_history:

        st.divider()

        st.subheader("Conversation History")

        for index, item in enumerate(
            reversed(st.session_state.analytics_history)
        ):

            with st.expander(
                f"Q{len(st.session_state.analytics_history) - index}: "
                f"{item['question']}"
            ):

                historical_response = item["response"]

                if historical_response.get("success"):

                    st.markdown(
                        historical_response.get("answer", "")
                    )

                else:

                    st.warning(
                        historical_response.get(
                            "message",
                            "No answer available."
                        )
                    )

        if st.button(
            "Clear Conversation History",
            use_container_width=True
        ):

            st.session_state.analytics_history = []
            st.rerun()

    # --------------------------------------------------
    # EXAMPLE QUESTIONS
    # --------------------------------------------------

    st.divider()

    st.subheader("Explore Example Questions")

    st.markdown("**Subscriber Intelligence**")

    st.markdown(
        """
        - How many active subscribers do we have?
        - What percentage of subscribers are highly engaged?
        - Which categories are most preferred?
        - Show subscriber engagement distribution.
        """
    )

    st.markdown("**Artwork and Owner Intelligence**")

    st.markdown(
        """
        - Show the top 10 performing artworks.
        - Which artwork owners generate the most earnings?
        - How many artworks are underperforming?
        - Which artists have the highest subscriber affinity?
        """
    )

    st.markdown("**Revenue Intelligence**")

    st.markdown(
        """
        - What is the total playback revenue?
        - Which categories generate the most revenue?
        - Show monthly playback revenue trends.
        - Which regions generate the highest revenue?
        """
    )

    st.markdown("**Platform Administration**")

    st.markdown(
        """
        - What percentage of subscribers have high churn risk?
        - Show the complete churn risk distribution.
        - How many playback anomalies were detected?
        - What is the platform's monthly recurring revenue?
        """
    )

    st.markdown("**Machine Learning Intelligence**")

    st.markdown(
        """
        - Which features are most important for artwork popularity?
        - Compare the artwork popularity models.
        - What is the ranking lift in the top 10%?
        - Show the model evaluation metrics.
        """
    )

    st.caption(
        "Platform activity and financial figures are simulated. "
        "Artwork metadata is sourced from WikiArt. "
        "AI-generated explanations use calculated dataset results."
    )
