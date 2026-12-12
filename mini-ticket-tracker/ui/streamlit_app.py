"""Streamlit UI for the Mini Ticket Tracker."""

import os

from dotenv import load_dotenv
import httpx  # HTTP client library used to call FastAPI endpoints
import streamlit as st

# Load `.env` variables (like API_URL) before calling `os.getenv(...)`.
load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
ALLOWED_TRANSITIONS: dict[str, list[str]] = {
    "open": ["in_progress", "done"],
    "in_progress": ["done"],
    "done": [],
}

st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

# 1. Form to create a new ticket via POST /tickets
with st.form("create_ticket"):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Fix login redirect issue")
    description = st.text_area("Description", placeholder="Optional details about the task or issue")
    priority = st.selectbox("Priority", options=["low", "medium", "high"], index=1)
    submitted = st.form_submit_button("Create Ticket")

    if submitted:
        try:
            resp = httpx.post(
                f"{API_URL}/tickets",
                json={"title": title, "description": description, "priority": priority},
                timeout=5.0,  # 5 seconds timeout
            )
            if resp.status_code == 201:
                st.success("Ticket created.")
            else:
                st.error(f"Error ({resp.status_code}): {resp.text}")
        except httpx.HTTPError as exc:
            st.error(f"API request failed: {exc}")

# 2. Fetch and display all tickets via GET /tickets
st.subheader("All Tickets")
try:
    list_resp = httpx.get(f"{API_URL}/tickets", timeout=5.0)  # 5 seconds timeout
    list_resp.raise_for_status()
    tickets = list_resp.json()
except httpx.HTTPError as exc:
    st.warning(f"Could not load tickets from {API_URL}: {exc}")
    tickets = []

if not tickets:
    st.info("No tickets yet.")
else:
    for ticket in tickets:
        st.markdown(
            f"**#{ticket['id']} {ticket['title']}** | priority: `{ticket['priority']}` | status: `{ticket['status']}`"
        )
        if ticket["description"]:
            st.caption(ticket["description"])

        next_statuses = ALLOWED_TRANSITIONS.get(ticket["status"], [])
        if not next_statuses:
            st.caption("Completed — status cannot be changed.")
        else:
            col_status, col_button = st.columns([3, 1])
            new_status = col_status.selectbox(
                "Status",
                options=next_statuses,
                key=f"status_{ticket['id']}_{ticket['status']}",
                label_visibility="collapsed",
            )
            if col_button.button("Update", key=f"update_{ticket['id']}"):
                try:
                    patch_resp = httpx.patch(
                        f"{API_URL}/tickets/{ticket['id']}",
                        json={"status": new_status},
                        timeout=5.0,
                    )
                    if patch_resp.status_code == 200:
                        st.rerun()
                    else:
                        st.error(f"Error ({patch_resp.status_code}): {patch_resp.text}")
                except httpx.HTTPError as exc:
                    st.error(f"API request failed: {exc}")
        st.divider()
