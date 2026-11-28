import streamlit as st


def apply_design():
    st.markdown('''
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1600px;}
    .stApp {background-color: #080F1C;}
    [data-testid="stSidebar"] {background-color: #111E30; border-right: 1px solid #25364D;}
    [data-testid="stMetric"] {background: linear-gradient(145deg, #111E30, #15243A); border: 1px solid #26364D; border-radius: 14px; padding: 20px; min-height: 110px;}
    [data-testid="stMetricLabel"] {color: #94A3B8;}
    [data-testid="stMetricValue"] {color: #22D3EE; font-weight: 700;}
    .stButton > button, .stFormSubmitButton > button {background-color: #0891B2; color: white; border: none; border-radius: 8px; font-weight: 600; width: 100%;}
    .stButton > button:hover, .stFormSubmitButton > button:hover {background-color: #0E7490; color: white;}
    [data-baseweb="tab-list"] {gap: 12px;}
    [data-baseweb="tab"] {font-weight: 600; padding: 12px;}
    h1, h2, h3 {color: #E2E8F0;}
    @media (max-width: 640px) {
      .block-container {padding: 1rem;}
      [data-testid="stMetric"] {padding: 12px; min-height: 80px;}
      [data-baseweb="tab-list"] {overflow-x: auto; gap: 4px;}
      [data-baseweb="tab"] {white-space: nowrap; padding: 8px;}
    }
    </style>
    ''', unsafe_allow_html=True)
