import streamlit as st

import model

LABELS = {
    "baseline": "Baseline (E0 XGBoost)",
    "enhanced": "Enhanced (E4 stack)",
}

st.set_page_config(page_title="URL DETECTOR Dashboard")
st.title("URL DETECTOR dashboard")
st.caption(f"Model: {LABELS[model.ACTIVE_MODEL]}")


@st.cache_resource
def _load():
    model.load_models()
    return True


_load()

url = st.text_input("URL")

if st.button("Check link") and url.strip():
    p = model.predict(url.strip(), model.ACTIVE_MODEL)
    st.metric("Phishing probability", f"{p:.2%}")