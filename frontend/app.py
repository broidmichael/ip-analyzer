# app.py
import streamlit as st
import requests

BACKEND_URL = "http://localhost:8085/api/analyze-ip"
st.title("IP Processor")

ip = st.text_input("Enter IP address")

if st.button("Process"):
    if not ip:
        st.error("Please enter an IP address")
    else:
        with st.spinner("Processing..."):
            try:
                resp = requests.post(BACKEND_URL, json={"ip": ip}, timeout=80)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException as e:
                st.error(f"Request failed: {e}")
            else:
                st.success("Done!")
                st.write(data)  # nicely show the backend response
