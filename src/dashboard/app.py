
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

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
# DYNAMIC THEME STYLING
# --------------------------------------------------

st.markdown(f"""
<style>

    .stApp {{
        background-color: {page_bg};
        color: {text_color};
    }}

    [data-testid="stHeader"] {{
        background-color: {page_bg};
    }}

    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg};
    }}

    [data-testid="stMetric"] {{
        background-color: {card_bg};
        padding: 18px;
        border-radius: 12px;
        border: 1px solid {border_color};
    }}

    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {{
        color: {text_color};
    }}

    h1, h2, h3, h4, p, label {{
        color: {text_color};
    }}

    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid {border_color};
        border-radius: 10px;
    }}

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
            template="plotly_white",
            xaxis_title="Month",
            yaxis_title="Revenue"
        )

        st.plotly_chart(fig, use_container_width=True)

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

        st.plotly_chart(fig, use_container_width=True)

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

                st.plotly_chart(
                    fig, use_container_width=True
                )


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

            st.plotly_chart(fig, use_container_width=True)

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

            st.plotly_chart(fig, use_container_width=True)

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

        st.plotly_chart(fig, use_container_width=True)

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

        st.plotly_chart(fig, use_container_width=True)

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

            st.plotly_chart(fig, use_container_width=True)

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

        st.plotly_chart(fig, use_container_width=True)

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

            st.plotly_chart(fig, use_container_width=True)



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
                template="plotly_white",
                xaxis_title="Feature Importance",
                yaxis_title="Model Feature"
            )

            st.plotly_chart(fig, use_container_width=True)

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
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.line(
                ranking_data,
                x="Top Ranked Segment",
                y="Lift",
                markers=True,
                title="Ranking Lift Analysis"
            )
            st.plotly_chart(fig, use_container_width=True)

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
# CONVERSATIONAL ANALYTICS
# --------------------------------------------------

elif page == "Conversational Analytics":

    st.title("Conversational Analytics")
    st.caption(
        "Ask questions about subscribers, artwork, revenue "
        "and platform performance."
    )

    st.info(
        "This analytics assistant uses a rule-based query engine "
        "to calculate answers from the available project datasets."
    )

    question = st.text_input(
        "Ask a question about your platform",
        placeholder="Example: How many active subscribers do we have?"
    )

    ask_button = st.button("Analyze Question", type="primary")

    if ask_button:

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            q = question.lower().strip()
            answered = False

            subscribers = data["subscribers"]
            admin_metrics = data["admin_metrics"]
            churn = data["churn"]

            # CHURN ANALYTICS

            if "churn" in q or (
                "risk" in q and "subscriber" in q
            ):

                if (
                    not churn.empty
                    and "churn_risk_level" in churn.columns
                ):

                    high_risk = (
                        churn["churn_risk_level"]
                        .astype(str)
                        .str.strip()
                        .str.lower()
                        .eq("high")
                        .sum()
                    )

                    st.success(
                        f"There are {high_risk:,} subscribers "
                        f"classified as high churn risk."
                    )

                    answered = True

                else:
                    st.warning("Churn risk data is unavailable.")
                    answered = True

            # ACTIVE SUBSCRIBER ANALYTICS

            if not answered and (
                "active subscriber" in q
                or "active user" in q
            ):

                if not admin_metrics.empty:

                    value = metric_value(
                        admin_metrics,
                        "active_subscribers",
                        0
                    )

                    st.success(
                        f"The platform currently has "
                        f"{int(value):,} active subscribers."
                    )

                    answered = True

            # HIGHLY ENGAGED SUBSCRIBER ANALYTICS

            if not answered and (
                "highly engaged" in q
                or "high engagement" in q
            ):

                activity = data["subscriber_activity"]

                if (
                    not activity.empty
                    and "engagement_level" in activity.columns
                ):

                    highly_engaged = (
                        activity["engagement_level"]
                        .astype(str)
                        .str.strip()
                        .str.lower()
                        .eq("high")
                        .sum()
                    )

                    st.success(
                        f"The platform has {highly_engaged:,} "
                        f"highly engaged subscribers."
                    )

                    answered = True

                else:
                    st.warning(
                        "Subscriber engagement data is unavailable."
                    )
                    answered = True

            # GENERAL SUBSCRIBER ANALYTICS

            if not answered and (
                "subscriber" in q or "user" in q
            ):

                if not subscribers.empty:

                    count = subscribers["subscriber_id"].nunique()

                    st.success(
                        f"The platform has {count:,} "
                        f"registered subscribers."
                    )

                    answered = True

            # ARTWORK ANALYTICS

            artworks = data["artworks"]
            predictions = data["ml_predictions"]

            if not answered and (
                "artwork" in q
                and (
                    "total" in q
                    or "how many" in q
                    or "count" in q
                    or "catalogue" in q
                )
            ):

                if not artworks.empty:

                    count = artworks["artwork_id"].nunique()

                    st.success(
                        f"The artwork catalogue contains "
                        f"{count:,} unique artworks."
                    )

                    answered = True

            # TOP ARTWORK ANALYTICS

            if not answered and (
                "top artwork" in q
                or "popular artwork" in q
                or "highest ranked artwork" in q
            ):

                if not predictions.empty:

                    top = predictions.sort_values(
                        "ranking_position"
                    ).head(10)

                    st.subheader("Top 10 Ranked Artworks")

                    st.dataframe(
                        top[
                            [
                                "ranking_position",
                                "artwork_title",
                                "artist_name",
                                "probability_of_play",
                                "predicted_class"
                            ]
                        ],
                        use_container_width=True,
                        hide_index=True
                    )

                    st.caption(
                        "Rankings are experimental out-of-fold "
                        "model predictions, not guaranteed popularity."
                    )

                    answered = True

            # CATEGORY ANALYTICS

            category = data["category_revenue"]

            if not answered and (
                "categor" in q or "genre" in q
            ):

                if not category.empty:

                    category_column = next(
                        (
                            c for c in [
                                "platform_category",
                                "category"
                            ] if c in category.columns
                        ),
                        None
                    )

                    value_column = next(
                        (
                            c for c in [
                                "gross_revenue",
                                "platform_revenue"
                            ] if c in category.columns
                        ),
                        None
                    )

                    if category_column and value_column:

                        top_categories = category.sort_values(
                            value_column,
                            ascending=False
                        ).head(10)

                        st.subheader("Category Revenue Analysis")

                        st.dataframe(
                            top_categories[
                                [category_column, value_column]
                            ],
                            use_container_width=True,
                            hide_index=True
                        )

                        answered = True

            # REVENUE ANALYTICS

            monthly = data["monthly_revenue"]

            if not answered and (
                "revenue" in q or "earnings" in q
            ):

                if not monthly.empty:

                    if "gross_revenue" in monthly.columns:

                        gross = monthly["gross_revenue"].sum()

                        st.metric(
                            "Total Gross Playback Revenue",
                            f"₹{gross:,.2f}"
                        )

                    if "platform_revenue" in monthly.columns:

                        platform = monthly["platform_revenue"].sum()

                        st.metric(
                            "Platform Playback Revenue",
                            f"₹{platform:,.2f}"
                        )

                    if "owner_earnings" in monthly.columns:

                        owner = monthly["owner_earnings"].sum()

                        st.metric(
                            "Artwork Owner Earnings",
                            f"₹{owner:,.2f}"
                        )

                    answered = True

            # PLAYBACK ANALYTICS

            playbacks = data["playbacks"]

            if not answered and (
                "total subscriber" in q
                or "registered subscriber" in q
                or "total user" in q
                or "registered user" in q
            ):

                st.success(
                    f"The platform has {len(playbacks):,} "
                    f"simulated playback records."
                )

                answered = True

            # FALLBACK

            if not answered:

                st.warning(
                    "I couldn't identify that question. "
                    "Try one of the supported questions below."
                )

    st.divider()

    st.subheader("Example Questions")

    examples = [
        "How many total subscribers are there?",
        "How many active subscribers do we have?",
        "How many highly engaged subscribers do we have?",
        "How many artworks are in the catalogue?",
        "How many playback records are available?",
        "Show me the top 10 popular artworks.",
        "How much total playback revenue was generated?",
        "Which categories generate the most revenue?",
        "How many subscribers are at high churn risk?"
    ]

    for example in examples:
        st.markdown(f"- {example}")

    st.caption(
        "Note: Answers are calculated from available datasets. "
        "This is a rule-based analytics interface, not a generative "
        "AI chatbot. Platform activity and financial data are simulated."
    )
