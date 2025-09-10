import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import altair as alt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import base64
from io import BytesIO
import json  # For parsing JSON mapping
import requests  # <-- NEW: to handle HTTP requests

# Set page configuration
st.set_page_config(layout="wide", page_title="Marketing AI Customer Segments")

# Function to create a custom theme
def set_custom_theme():
    st.markdown("""
    <style>
    /* Main page background and text */
    .stApp {
        background-color: #121212;
        color: #f3f4f6;
    }
    /* Sidebar */
    .css-1d391kg {
        background-color: #1e1e1e;
    }
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #f3f4f6 !important;
    }
    /* Metric cards */
    .css-1xarl3l {
        background-color: #2a2a2a;
        border: 1px solid #333;
        border-radius: 0.5rem;
        padding: 1rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    /* Dropdown and select boxes */
    .stSelectbox > div > div {
        background-color: #2a2a2a;
        color: #f3f4f6;
        border: 1px solid #333;
    }
    /* Buttons */
    .stButton > button {
        background-color: #2563eb;
        color: white;
        border: none;
        border-radius: 0.375rem;
        font-weight: 500;
    }
    .stButton > button:hover {
        background-color: #3b82f6;
    }
    /* Checkbox */
    .stCheckbox > div > label {
        color: #f3f4f6 !important;
    }
    /* Custom cards */
    .metric-card {
        background-color: #2a2a2a;
        border-radius: 0.5rem;
        padding: 1.5rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 600;
        color: #f3f4f6;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #8b8b8b;
    }
    /* Chart container */
    .chart-container {
        background-color: #2a2a2a;
        border-radius: 0.5rem;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    /* Custom header with gradient */
    .gradient-header {
        background: linear-gradient(90deg, #1e40af, #2563eb);
        padding: 1rem;
        border-radius: 0.5rem 0.5rem 0 0;
        color: white;
        font-weight: 600;
        text-align: center;
    }
    /* Dividers */
    hr {
        border-color: #333;
    }
    /* Data tables */
    .stDataFrame {
        background-color: #2a2a2a;
    }
    .stDataFrame [data-testid="stTable"] {
        background-color: #2a2a2a;
    }
    /* Ensure plotly charts have transparent backgrounds */
    .js-plotly-plot .plotly .main-svg {
        background-color: transparent !important;
    }
    .js-plotly-plot .plotly .modebar {
        background-color: transparent !important;
    }
    </style>
    """, unsafe_allow_html=True)

# Apply custom theme
set_custom_theme()

# Function to load and prepare data
@st.cache_data
def load_data(file_path):
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path)
        else:
            st.error("Unsupported file format. Please upload a CSV or Excel file.")
            return None

        df.columns = df.columns.str.strip().str.lower()
        rename_map = {
            'incomelevel': 'income',
            'lifetimevalue': 'spent',
            'dayssincelastpurchase': 'recency',
            'emailopenrate': 'response'
        }
        df = df.rename(columns=lambda c: rename_map.get(c, c))
        df = df.loc[:, ~df.columns.duplicated()]

        if 'segment_name' not in df.columns:
            df = create_segments(df)
        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None

# Function to create segments if they don't exist
def create_segments(df):
    try:
        df_segmented = df.copy()
        numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns.tolist()
        if 'spent' in numeric_cols:
            spent_bins = [
                0, 
                df['spent'].quantile(0.25), 
                df['spent'].quantile(0.5), 
                df['spent'].quantile(0.75), 
                float('inf')
            ]
            spent_labels = ['Low Spender', 'Moderate Spender', 'High Spender', 'Premium Spender']
            df_segmented['spending_segment'] = pd.cut(df['spent'], bins=spent_bins, labels=spent_labels)

        if 'age' in numeric_cols:
            age_bins = [0, 30, 45, 60, float('inf')]
            age_labels = ['Young Adult', 'Adult', 'Middle Aged', 'Senior']
            df_segmented['age_segment'] = pd.cut(df['age'], bins=age_bins, labels=age_labels)

        segment_cols = [col for col in df_segmented.columns if col.endswith('_segment')]
        if segment_cols:
            df_segmented['segment_name'] = df_segmented[segment_cols].apply(
                lambda x: ' & '.join(x.dropna().astype(str)), axis=1
            )
        else:
            df_segmented['segment_name'] = np.random.choice(
                ['Segment A', 'Segment B', 'Segment C'], size=len(df)
            )
        return df_segmented
    except Exception as e:
        st.error(f"Error creating segments: {e}")
        df['segment_name'] = 'Default Segment'
        return df

# Function to generate summary metrics
def get_segment_metrics(df, segment=None):
    segment_data = df if segment is None else df[df['segment_name'] == segment]
    metrics = {}
    if 'spent' in segment_data.columns:
        metrics['avg_spent'] = segment_data['spent'].mean()
        metrics['total_spent'] = segment_data['spent'].sum()
    if 'income' in segment_data.columns:
        metrics['avg_income'] = segment_data['income'].mean()
    if 'age' in segment_data.columns:
        metrics['avg_age'] = segment_data['age'].mean()

    metrics['count'] = len(segment_data)

    engagement_cols = ['purchasefrequency6mo']
    if any(col in segment_data.columns for col in engagement_cols):
        metrics['total_purchases'] = segment_data[engagement_cols].sum(axis=1).mean()

    campaign_cols = [col for col in segment_data.columns if col.startswith('clickedrecentcampaign')]
    if campaign_cols:
        metrics['campaign_acceptance'] = segment_data[campaign_cols].mean().mean() * 100

    if 'response' in segment_data.columns:
        metrics['response_rate'] = segment_data['response'].mean() * 100

    return metrics

# Function to create charts based on data types
def create_charts(df, segment=None, compare_segment=None):
    charts = {}
    segment_data = df if segment is None else df[df['segment_name'] == segment]
    title_suffix = f" - {segment}" if segment else ""

    if compare_segment:
        compare_data = df[df['segment_name'] == compare_segment]

    # 1. Demographic distribution charts
    demographic_cols = ['gender', 'location', 'primaryspendingcategory']
    available_demo_cols = [col for col in demographic_cols if col in segment_data.columns]

    for col in available_demo_cols:
        if segment_data[col].nunique() <= 10:
            if compare_segment:
                fig = go.Figure()
                segment_counts = segment_data[col].value_counts(normalize=True) * 100
                fig.add_trace(go.Bar(
                    x=segment_counts.index.astype(str),
                    y=segment_counts.values,
                    name=segment,
                    marker_color='#2563eb'
                ))
                compare_counts = compare_data[col].value_counts(normalize=True) * 100
                fig.add_trace(go.Bar(
                    x=compare_counts.index.astype(str),
                    y=compare_counts.values,
                    name=compare_segment,
                    marker_color='#059669'
                ))
                fig.update_layout(
                    title=f"{col} Distribution - Comparison",
                    xaxis_title=col,
                    yaxis_title="Percentage (%)",
                    legend_title="Segment",
                    template="plotly_dark",
                    plot_bgcolor='rgba(42,42,42,1)',
                    paper_bgcolor='rgba(42,42,42,1)',
                    font=dict(color='#f3f4f6')
                )
            else:
                counts = segment_data[col].value_counts()
                fig = px.pie(
                    values=counts.values,
                    names=counts.index.astype(str),
                    title=f"{col} Distribution{title_suffix}",
                    color_discrete_sequence=px.colors.sequential.Blues_r,
                    hole=0.4
                )
                fig.update_layout(
                    template="plotly_dark",
                    plot_bgcolor='rgba(42,42,42,1)',
                    paper_bgcolor='rgba(42,42,42,1)',
                    font=dict(color='#f3f4f6')
                )
            charts[f"{col}_distribution"] = fig

    # 2. Numeric distribution charts
    numeric_cols = ['income', 'age', 'spent', 'purchasefrequency6mo', 'recency']
    available_num_cols = [col for col in numeric_cols if col in segment_data.columns]

    for col in available_num_cols:
        if compare_segment:
            fig = go.Figure()
            fig.add_trace(go.Histogram(
                x=segment_data[col],
                name=segment,
                marker_color='#2563eb',
                opacity=0.7,
                nbinsx=20
            ))
            fig.add_trace(go.Histogram(
                x=compare_data[col],
                name=compare_segment,
                marker_color='#059669',
                opacity=0.7,
                nbinsx=20
            ))
            fig.update_layout(
                title=f"{col} Distribution - Comparison",
                xaxis_title=col,
                yaxis_title="Count",
                barmode='overlay',
                legend_title="Segment",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        else:
            fig = px.histogram(
                segment_data,
                x=col,
                title=f"{col} Distribution{title_suffix}",
                color_discrete_sequence=['#2563eb'],
                nbins=20
            )
            fig.update_layout(
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        charts[f"{col}_distribution"] = fig

    # 3. Purchase behavior radar chart
    purchase_cols = ['averageordervalue', 'purchasefrequency6mo']
    available_purchase_cols = [col for col in purchase_cols if col in segment_data.columns]
    if available_purchase_cols:
        if compare_segment:
            categories = available_purchase_cols
            segment_means = [segment_data[col].mean() for col in categories]
            compare_means = [compare_data[col].mean() for col in categories]
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(
                r=segment_means,
                theta=categories,
                fill='toself',
                name=segment,
                line_color='#2563eb'
            ))
            fig.add_trace(go.Scatterpolar(
                r=compare_means,
                theta=categories,
                fill='toself',
                name=compare_segment,
                line_color='#059669'
            ))
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True)),
                title="Purchase Behavior Comparison",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        else:
            categories = available_purchase_cols
            values = [segment_data[col].mean() for col in categories]
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=categories,
                fill='toself',
                line_color='#2563eb'
            ))
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True)),
                title=f"Purchase Behavior{title_suffix}",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        charts['purchase_behavior'] = fig

    # 4. Campaign acceptance chart (as bar chart)
    campaign_cols = [col for col in segment_data.columns if col.startswith('clickedrecentcampaign')]
    if campaign_cols:
        if compare_segment:
            fig = go.Figure()
            segment_rates = [segment_data[col].mean() * 100 for col in campaign_cols]
            compare_rates = [compare_data[col].mean() * 100 for col in campaign_cols]
            campaign_names = [col.replace('clickedrecentcampaign', 'Campaign ') for col in campaign_cols]
            fig.add_trace(go.Bar(
                x=campaign_names,
                y=segment_rates,
                name=segment,
                marker_color='#2563eb'
            ))
            fig.add_trace(go.Bar(
                x=campaign_names,
                y=compare_rates,
                name=compare_segment,
                marker_color='#059669'
            ))
            fig.update_layout(
                title="Campaign Acceptance Rate Comparison",
                xaxis_title="Campaign",
                yaxis_title="Acceptance Rate (%)",
                legend_title="Segment",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        else:
            acceptance_rates = [segment_data[col].mean() * 100 for col in campaign_cols]
            campaign_names = [col.replace('clickedrecentcampaign', 'Campaign ') for col in campaign_cols]
            fig = go.Figure(go.Bar(
                x=campaign_names,
                y=acceptance_rates,
                marker_color='#2563eb'
            ))
            fig.update_layout(
                title=f"Campaign Acceptance Rates{title_suffix}",
                xaxis_title="Campaign",
                yaxis_title="Acceptance Rate (%)",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        charts['campaign_acceptance'] = fig

    # 5. Gauge indicator for Response Rate (NPS-like)
    if 'response' in segment_data.columns:
        if compare_segment:
            # Create a 2x2 grid of indicators using "indicator" type for each cell.
            fig = make_subplots(
                rows=2, cols=2,
                specs=[[{"type": "indicator"}, {"type": "indicator"}],
                       [{"type": "indicator"}, {"type": "indicator"}]],
                subplot_titles=(
                    f"Campaign Acceptance - {segment}",
                    f"Campaign Acceptance - {compare_segment}",
                    f"Response Rate - {segment}",
                    f"Response Rate - {compare_segment}"
                )
            )
            # Retrieve metrics for both segments.
            metrics_selected = get_segment_metrics(df, segment)
            metrics_compare = get_segment_metrics(df, compare_segment)
            ca_selected = metrics_selected.get('campaign_acceptance', 0)
            ca_compare = metrics_compare.get('campaign_acceptance', 0)
            rr_selected = metrics_selected.get('response_rate', 0)
            rr_compare = metrics_compare.get('response_rate', 0)
            # Add gauges for Campaign Acceptance.
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=ca_selected,
                    title={'text': "Campaign Acceptance"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=1, col=1
            )
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=ca_compare,
                    title={'text': "Campaign Acceptance"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#059669"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=1, col=2
            )
            # Add gauges for Response Rate.
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=rr_selected,
                    title={'text': "Response Rate"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=2, col=1
            )
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=rr_compare,
                    title={'text': "Response Rate"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#059669"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=2, col=2
            )
            fig.update_layout(
                title="Campaign Acceptance & Response Rates Comparison",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6'),
                height=600
            )
        else:
            rr = get_segment_metrics(df, segment).get('response_rate', 0)
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=rr,
                title={'text': f"Response Rate{title_suffix}"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "#2563eb"},
                    'steps': [
                        {'range': [0, 33], 'color': "#ef4444"},
                        {'range': [33, 66], 'color': "#f59e0b"},
                        {'range': [66, 100], 'color': "#10b981"}
                    ]
                }
            ))
            fig.update_layout(
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6')
            )
        charts['response_gauge'] = fig

    # 6. Customer base composition (pie chart)
    if not compare_segment:
        segment_counts = df['segment_name'].value_counts()
        fig = px.pie(
            values=segment_counts.values,
            names=segment_counts.index,
            title="Customer Segment Distribution",
            color_discrete_sequence=px.colors.sequential.Blues_r,
            hole=0.4
        )
        fig.update_layout(
            template="plotly_dark",
            plot_bgcolor='rgba(42,42,42,1)',
            paper_bgcolor='rgba(42,42,42,1)',
            font=dict(color='#f3f4f6')
        )
        charts['segment_distribution'] = fig

    return charts

# Main app
def main():
    # Initialize key variables to ensure they're defined in the function scope.
    selected_segment = None
    compare_enabled = False
    compare_segment = None
    metrics = {}

    st.markdown('<div class="gradient-header"><h1>Marketing Customer Segments Analysis</h1></div>', unsafe_allow_html=True)
    try:
        df = DATA_DF
    except NameError:
        sample_data = {
            'customerid': [1001, 1002, 1003, 1004, 1005],
            'age': [34, 45, 29, 52, 40],
            'gender': ['Male', 'Female', 'Female', 'Male', 'Female'],
            'location': ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix'],
            'incomelevel': [55000, 72000, 48000, 68000, 60000],
            'purchasefrequency6mo': [10, 5, 8, 2, 12],
            'dayssincelastemailopen': [3, 7, 1, 5, 2],
            'emailopenrate': [0.75, 0.60, 0.80, 0.50, 0.65],
            'preferredchannel': ['Email', 'SMS', 'Social', 'Email', 'SMS'],
            'respondstoloyaltyprogram': [1, 0, 1, 0, 1],
            'averageordervalue': [120, 80, 150, 200, 110],
            'lifetimevalue': [5000, 7000, 3000, 8000, 6000],
            'dayssincelastpurchase': [15, 30, 10, 45, 20],
            'visitedduringsale': [1, 0, 1, 0, 1],
            'holidayshopper': [0, 1, 0, 1, 0],
            'newsletterengagement': [0.8, 0.5, 0.9, 0.4, 0.7],
            'clickedrecentcampaign': [1, 0, 0, 1, 1],
            'socialadconversion': [0, 1, 0, 0, 1],
            'smscampaignrevenue': [200, 150, 100, 250, 180],
            'upselllikelihoodscore': [70, 55, 80, 40, 65],
            'churnriskscore': [20, 30, 15, 35, 25],
            'brandaffinity': [85, 75, 90, 60, 80],
            'primaryspendingcategory': ['Electronics', 'Fashion', 'Groceries', 'Home', 'Travel']
        }
        df = pd.DataFrame(sample_data)
        for i in range(50):
            new_row = {
                'customerid': np.random.randint(1000, 9999),
                'age': np.random.randint(18, 85),
                'gender': np.random.choice(['Male', 'Female']),
                'location': np.random.choice(['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix']),
                'incomelevel': np.random.randint(20000, 100000),
                'purchasefrequency6mo': np.random.randint(0, 20),
                'dayssincelastemailopen': np.random.randint(0, 10),
                'emailopenrate': np.random.uniform(0.3, 0.9),
                'preferredchannel': np.random.choice(['Email', 'SMS', 'Social']),
                'respondstoloyaltyprogram': np.random.randint(0, 2),
                'averageordervalue': np.random.randint(20, 300),
                'lifetimevalue': np.random.randint(0, 10000),
                'dayssincelastpurchase': np.random.randint(1, 100),
                'visitedduringsale': np.random.randint(0, 2),
                'holidayshopper': np.random.randint(0, 2),
                'newsletterengagement': np.random.uniform(0.3, 1.0),
                'clickedrecentcampaign': np.random.randint(0, 2),
                'socialadconversion': np.random.randint(0, 2),
                'smscampaignrevenue': np.random.randint(0, 500),
                'upselllikelihoodscore': np.random.randint(0, 100),
                'churnriskscore': np.random.randint(0, 100),
                'brandaffinity': np.random.randint(0, 100),
                'primaryspendingcategory': np.random.choice(['Electronics', 'Fashion', 'Groceries', 'Home', 'Travel'])
            }
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

    if df is not None:
        st.markdown("""
    <style>
    .stSelectbox { margin-bottom: 0 !important; }
    .stTextInput { margin-bottom: 0 !important; }
    .stButton { margin-bottom: 0 !important; }
    .stCheckbox { margin-bottom: 0 !important; }
    [data-testid="stFormSubmitButton"] { margin-top: 0 !important; }
    .header-container { background-color: #e5e7eb; padding: 10px; border-radius: 5px; display: flex; align-items: center; }
    .connect-button button { background: linear-gradient(90deg, #1e68e6, #2563eb) !important; color: white !important; font-weight: bold !important; }
    .segment-label { display: inline-block; vertical-align: middle; margin-left: 10px; font-weight: 500; }
    </style>
    """, unsafe_allow_html=True)
        
        segments = sorted(df['segment_name'].unique())
        
        action_options = ["Select Action", "Create Segments"]
        
        with st.container():
            # Adjust the column ratios as needed; here we use [0.7, 2, 1, 1.2, 2]
            cols = st.columns([0.7, 2, 1, 1.2, 2])
            with cols[0]:
                st.markdown('<div class="centered-col"><span class="segment-label">Select Segment</span></div>', unsafe_allow_html=True)
            with cols[1]:
                selected_segment = st.selectbox(
                    "", 
                    segments, 
                    key="segment_selector", 
                    label_visibility="collapsed"
                )
            with cols[2]:
                compare_enabled = st.checkbox("Compare", value=False, key="compare_checkbox")
            with cols[3]:
                st.markdown(
                    '<div class="centered-col"><span class="segment-label">Create marketing segment in Salesforce</span></div>', 
                    unsafe_allow_html=True
                )
            with cols[4]:
                selected_action = st.selectbox(
                    "", 
                    action_options, 
                    key="action_selector", 
                    label_visibility="collapsed"
                )

            # --- NEW LOGIC FOR CREATE SEGMENTS ---
            if selected_action == "Create Segments":
                try:
                    # 1. Filter to the selected segment
                    filtered_df = df[df['segment_name'] == selected_segment]
                    
                    # 2. Save this segment as a CSV
                    marketing_segment_file = "/data/marketing_segment.csv"
                    filtered_df.to_csv(marketing_segment_file, index=False)
                    
                    # 3. Pass this path to the API at localhost:8507/create_segment
                    api_url = "http://localhost:8507/create_segment"
                    payload = {"file_path": marketing_segment_file}
                    response = requests.post(api_url, json=payload)
                    
                    if response.status_code == 200:
                        st.success(f"Segment '{selected_segment}' successfully created in Salesforce!")
                    else:
                        st.error(
                            f"An error occurred while creating the segment in Salesforce. "
                            f"Status code: {response.status_code}, Response: {response.text}"
                        )
                except Exception as ex:
                    st.error(f"An error occurred while creating the segment: {ex}")
            # --- END CREATE SEGMENTS LOGIC ---

            if compare_enabled:
                available_segments = [seg for seg in segments if seg != selected_segment]
                compare_segment = st.selectbox("Compare with", available_segments)
                if compare_segment:
                    metrics = get_segment_metrics(df, selected_segment)
                    compare_metrics = get_segment_metrics(df, compare_segment)
                    st.markdown(f"### Comparing Segments: {selected_segment} vs {compare_segment}")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>{metrics.get('count', 0)}</div>"
                            f"<div class='metric-label'>Customers in {selected_segment}</div></div>", 
                            unsafe_allow_html=True
                        )
                    with col2:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>{compare_metrics.get('count', 0)}</div>"
                            f"<div class='metric-label'>Customers in {compare_segment}</div></div>", 
                            unsafe_allow_html=True
                        )
                    with col3:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>{len(df)}</div>"
                            f"<div class='metric-label'>Total Customers</div></div>", 
                            unsafe_allow_html=True
                        )
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"### {selected_segment}")
                        if 'avg_spent' in metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>${metrics['avg_spent']:.2f}</div>"
                                f"<div class='metric-label'>Average Spent</div></div>", 
                                unsafe_allow_html=True
                            )
                        if 'avg_income' in metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>${metrics['avg_income']:.2f}</div>"
                                f"<div class='metric-label'>Average Income</div></div>", 
                                unsafe_allow_html=True
                            )
                        if 'avg_age' in metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>{metrics['avg_age']:.1f}</div>"
                                f"<div class='metric-label'>Average Age</div></div>", 
                                unsafe_allow_html=True
                            )
                    with col2:
                        st.markdown(f"### {compare_segment}")
                        if 'avg_spent' in compare_metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>${compare_metrics['avg_spent']:.2f}</div>"
                                f"<div class='metric-label'>Average Spent</div></div>", 
                                unsafe_allow_html=True
                            )
                        if 'avg_income' in compare_metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>${compare_metrics['avg_income']:.2f}</div>"
                                f"<div class='metric-label'>Average Income</div></div>", 
                                unsafe_allow_html=True
                            )
                        if 'avg_age' in compare_metrics:
                            st.markdown(
                                f"<div class='metric-card'><div class='metric-value'>{compare_metrics['avg_age']:.1f}</div>"
                                f"<div class='metric-label'>Average Age</div></div>", 
                                unsafe_allow_html=True
                            )
            else:
                compare_segment = None
                st.markdown(f"### Customer Segment: {selected_segment}")
                metrics = get_segment_metrics(df, selected_segment)
                metrics_row = st.columns(3)
                with metrics_row[0]:
                    st.markdown(
                        f"<div class='metric-card'><div class='metric-value'>{metrics.get('count', 0)}</div>"
                        f"<div class='metric-label'>Customers</div></div>", 
                        unsafe_allow_html=True
                    )
                with metrics_row[1]:
                    if 'avg_spent' in metrics:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>${metrics['avg_spent']:.2f}</div>"
                            f"<div class='metric-label'>Average Spent</div></div>", 
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>$0.00</div>"
                            f"<div class='metric-label'>Average Spent</div></div>", 
                            unsafe_allow_html=True
                        )
                with metrics_row[2]:
                    if 'avg_income' in metrics:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>${metrics['avg_income']:.2f}</div>"
                            f"<div class='metric-label'>Average Income</div></div>", 
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(
                            f"<div class='metric-card'><div class='metric-value'>$0.00</div>"
                            f"<div class='metric-label'>Average Income</div></div>", 
                            unsafe_allow_html=True
                        )

        charts = create_charts(df, selected_segment, compare_segment)

        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown("## Key Visualizations")
        
        if compare_enabled and compare_segment:
            compare_metrics = get_segment_metrics(df, compare_segment)
            campaign_acceptance_selected = metrics.get('campaign_acceptance', 0)
            campaign_acceptance_compare = compare_metrics.get('campaign_acceptance', 0)
            response_rate_selected = metrics.get('response_rate', 0)
            response_rate_compare = compare_metrics.get('response_rate', 0)
            fig_combined = make_subplots(
                rows=2, cols=2,
                specs=[[{"type": "indicator"}, {"type": "indicator"}],
                       [{"type": "indicator"}, {"type": "indicator"}]],
                subplot_titles=(
                    f"Campaign Acceptance - {selected_segment}",
                    f"Campaign Acceptance - {compare_segment}",
                    f"Response Rate - {selected_segment}",
                    f"Response Rate - {compare_segment}"
                )
            )
            fig_combined.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=campaign_acceptance_selected,
                    title={'text': "Campaign Acceptance"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=1, col=1
            )
            fig_combined.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=campaign_acceptance_compare,
                    title={'text': "Campaign Acceptance"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#059669"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=1, col=2
            )
            fig_combined.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=response_rate_selected,
                    title={'text': "Response Rate"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=2, col=1
            )
            fig_combined.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=response_rate_compare,
                    title={'text': "Response Rate"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#059669"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ),
                row=2, col=2
            )
            fig_combined.update_layout(
                title_text="Campaign Acceptance & Response Rates Comparison",
                template="plotly_dark",
                plot_bgcolor='rgba(42,42,42,1)',
                paper_bgcolor='rgba(42,42,42,1)',
                font=dict(color='#f3f4f6'),
                height=600
            )
            st.plotly_chart(fig_combined, use_container_width=True, key='combined_chart')
        else:
            campaign_acceptance = metrics.get('campaign_acceptance', 0)
            response_rate = metrics.get('response_rate', 0)
            col1, col2 = st.columns(2)
            with col1:
                fig_ca = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=campaign_acceptance,
                    title={'text': "Campaign Acceptance"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ))
                fig_ca.update_layout(
                    template="plotly_dark",
                    plot_bgcolor='rgba(42,42,42,1)',
                    paper_bgcolor='rgba(42,42,42,1)',
                    font=dict(color='#f3f4f6')
                )
                st.plotly_chart(fig_ca, use_container_width=True, key='ca_gauge')
            with col2:
                fig_rr = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=response_rate,
                    title={'text': "Response Rate"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#2563eb"},
                        'steps': [
                            {'range': [0, 33], 'color': "#ef4444"},
                            {'range': [33, 66], 'color': "#f59e0b"},
                            {'range': [66, 100], 'color': "#10b981"}
                        ]
                    }
                ))
                fig_rr.update_layout(
                    template="plotly_dark",
                    plot_bgcolor='rgba(42,42,42,1)',
                    paper_bgcolor='rgba(42,42,42,1)',
                    font=dict(color='#f3f4f6')
                )
                st.plotly_chart(fig_rr, use_container_width=True, key='rr_gauge')

        if not compare_enabled:
            if 'purchase_behavior' in charts and 'segment_distribution' in charts:
                col1, col2 = st.columns(2)
                with col1:
                    st.plotly_chart(charts['purchase_behavior'], use_container_width=True, key='purchase_chart')
                with col2:
                    st.plotly_chart(charts['segment_distribution'], use_container_width=True, key='segment_dist_chart')
            else:
                if 'purchase_behavior' in charts:
                    st.plotly_chart(charts['purchase_behavior'], use_container_width=True, key='purchase_chart')
                if 'segment_distribution' in charts:
                    st.plotly_chart(charts['segment_distribution'], use_container_width=True, key='segment_dist_chart')

        demographic_charts = [
            chart for chart_name, chart in charts.items() 
            if '_distribution' in chart_name and chart_name != 'segment_distribution'
        ]
        if demographic_charts:
            col1, col2 = st.columns(2)
            for i, chart in enumerate(demographic_charts):
                if i % 2 == 0:
                    with col1:
                        st.plotly_chart(chart, use_container_width=True, key=f'demo_chart_{i}')
                else:
                    with col2:
                        st.plotly_chart(chart, use_container_width=True, key=f'demo_chart_{i}')
        
        if not compare_enabled:
            st.markdown("<hr>", unsafe_allow_html=True)
            st.markdown("## Segment Data")
            if compare_segment:
                tab1, tab2 = st.tabs([selected_segment, compare_segment])
                with tab1:
                    segment_data = df[df['segment_name'] == selected_segment].copy()
                    st.dataframe(segment_data, use_container_width=True)
                with tab2:
                    compare_data = df[df['segment_name'] == compare_segment].copy()
                    st.dataframe(compare_data, use_container_width=True)
            else:
                segment_data = df[df['segment_name'] == selected_segment].copy()
                st.dataframe(segment_data, use_container_width=True)

if __name__ == "__main__":
    import argparse
    import os
    
    parser = argparse.ArgumentParser(description="Marketing AI Customer Segments Analysis")
    parser.add_argument("--csv_file", type=str, help="Path to CSV file", default="/data/segmented_data.csv")
    parser.add_argument("--segment_map", type=str, help="JSON string or path to JSON file", default=None)
    args = parser.parse_args()

    if args.csv_file:
        df = load_data(args.csv_file)
        if df is None:
            st.error("Error loading CSV file")
        else:
            if args.segment_map:
                segment_map_list = None
                
                # Check if the segment_map argument is a file path
                if os.path.exists(args.segment_map):
                    try:
                        with open(args.segment_map, 'r') as f:
                            segment_map_content = f.read()
                            segment_map_list = json.loads(segment_map_content)
                    except Exception as e:
                        st.error(f"Error loading segment mapping from file: {e}")
                
                # If not a file or file loading failed, try parsing as direct JSON
                if segment_map_list is None:
                    try:
                        segment_map_list = json.loads(args.segment_map)
                    except Exception as e:
                        st.error(f"Error parsing segment mapping: {e}")
                
                # Apply the mapping if we have it
                if segment_map_list:
                    try:
                        segment_mapping = {}
                        for d in segment_map_list:
                            segment_mapping.update(d)
                        if 'segment_name' in df.columns:
                            df['segment_name'] = df['segment_name'].apply(
                                lambda x: segment_mapping.get(str(x).strip(), x)
                            )
                    except Exception as e:
                        st.error(f"Error applying segment mapping: {e}")
        
        DATA_DF = df
    main()
