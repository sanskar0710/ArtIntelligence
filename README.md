# ArtIntelligence
### AI-Powered Content & Business Intelligence Platform

ArtIntelligence is an integrated analytics platform designed to improve content discovery, subscriber engagement, artwork-owner performance, and platform-level business decision-making.

The project combines real-world WikiArt artwork metadata with simulated platform activity to demonstrate an end-to-end content intelligence ecosystem.

## Key Features

### 1. Executive Overview
- Platform performance KPIs
- Subscriber and artwork statistics
- Monthly playback revenue trends
- Subscription distribution
- Category-level revenue analysis

### 2. Subscriber Intelligence
- Subscriber engagement segmentation
- Personalized artwork recommendations
- Category preferences and artist affinity
- Subscriber activity analytics

### 3. Artwork Owner Intelligence
- Artwork performance analysis
- Owner earnings and revenue insights
- Top-performing and underperforming artworks
- Performance-based business recommendations
- Owner revenue forecasting

### 4. Platform Administration
- Subscriber activity and churn-risk analysis
- Subscription performance
- Device utilization
- Playback anomaly detection
- Platform business recommendations

### 5. Revenue Intelligence
- Playback revenue analysis
- Owner and platform revenue distribution
- Regional revenue analysis
- Platform revenue forecasting

### 6. Machine Learning Prediction Centre
- Experimental artwork popularity classification
- Out-of-fold prediction analysis
- Artwork ranking and probability estimates
- Feature importance analysis
- Model evaluation and performance metrics

### 7. Conversational Analytics
- Rule-based natural-language query interface
- Subscriber and artwork statistics
- Revenue and category analytics
- Popular artwork ranking queries

### 8. Dashboard Experience
- Interactive charts and tables
- Seven integrated dashboard sections
- Light and Dark Mode toggle
- Streamlit-based interface

## Technology Stack

- Python
- Pandas and NumPy
- Scikit-learn
- Plotly
- Streamlit
- Matplotlib and Seaborn
- SQLAlchemy
- SQLite

## Dataset

The project uses:
- Real WikiArt artwork and artist metadata.
- Simulated subscribers, subscriptions, owners, devices, and playback activity.
- Simulated financial transactions and revenue assumptions.

The operational and financial datasets are synthetic and intended for demonstration, not actual commercial reporting.

## Machine Learning and Analytics

The project includes:
- Experimental artwork popularity prediction.
- Rule-based personalized recommendations.
- Rule-based subscriber churn-risk classification.
- Analytical playback anomaly detection.
- Revenue forecasting based on limited simulated history.

Model outputs are experimental and require validation against real platform data before production use.

## Revenue Assumptions

Playback revenue is calculated using artwork playback duration and an illustrative base rate.

The simulated playback revenue distribution uses:
- 70% artwork-owner earnings.
- 30% platform revenue.

Subscription revenue is calculated separately.

## Project Structure

```text
Artintelligence/
├── .streamlit/
├── api/
├── dashboard/
├── data/
│   ├── hybrid/
│   └── processed/
├── database/
├── models/
├── notebooks/
├── reports/
├── src/
│   ├── analytics/
│   ├── dashboard/
│   ├── data_processing/
│   └── predictions/
├── main.py
├── requirements.txt
└── README.md
```

## Run Locally

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Artintelligence
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the dashboard:

```bash
streamlit run src/dashboard/app.py
```

## Deployment

The dashboard is designed for deployment using Streamlit Community Cloud.

Application entry point:

```text
src/dashboard/app.py
```

## Project Disclaimer

This project is an analytical prototype developed using real artwork metadata and simulated platform operations.

Its recommendations, predictive outputs, churn classifications, anomaly detection, and financial forecasts should not be interpreted as validated production predictions.