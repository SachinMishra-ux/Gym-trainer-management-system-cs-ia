import re
from datetime import date as dt_date, time as dt_time
import streamlit as st
import pandas as pd
from api_client import check_health, get_clients, get_client, get_client_sessions, create_client, create_session, complete_session

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,15}$")
GYM_LOCATIONS = ["Metro Power Gym", "Downtown Fitness Hub", "Gold Standard Fitness", "Olympus Athletic Club"]
BODY_PARTS = ["Chest & Triceps", "Back & Biceps", "Legs & Calves", "Shoulders & Abs", "Full Body HIIT", "Cardio & Core"]

# Streamlit Page Config
st.set_page_config(
    page_title="Gym Trainer System - Clients",
    page_icon="🏋️‍♂️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏋️‍♂️ Gym Trainer Management System")
st.caption("Client Directory, Registration & Detail Profile (Integrated with FastAPI Backend)")

# Check Backend Health Status
health_info = check_health()
if health_info["healthy"]:
    st.sidebar.success("🟢 Backend API: Online")
else:
    st.sidebar.error(f"🔴 Backend API: Offline ({health_info.get('error', 'Unreachable')})")
    st.warning("⚠️ Cannot connect to FastAPI backend server at `http://127.0.0.1:8000`. Please make sure the backend is running.")

st.sidebar.markdown("---")
st.sidebar.header("🔍 Filter Options")
active_only = st.sidebar.checkbox("Show Active Clients Only", value=False)

# Fetch Clients Data
clients = []
try:
    if health_info["healthy"]:
        clients = get_clients(active_only=active_only)
except Exception as err:
    st.error(f"Error fetching clients from API: {err}")

# Metric Cards
total_clients = len(clients)
active_clients_count = sum(1 for c in clients if c.get("active", True))

col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="Total Clients", value=total_clients)
with col2:
    st.metric(label="Active Clients", value=active_clients_count)
with col3:
    st.metric(label="Inactive Clients", value=total_clients - active_clients_count)

st.markdown("---")

# Main Content Tabs: Client Directory, Add New Client, Client Profile & History, and Schedule Session
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Client Directory (GET /clients)",
    "➕ Add New Client (POST /clients)",
    "🔍 Client Profile & History (GET /clients/{id} & /sessions)",
    "📅 Schedule Session (POST /sessions)"
])

with tab1:
    st.subheader("Client Roster")
    
    if not health_info["healthy"]:
        st.info("Backend server is currently offline. Start the server using: `uvicorn backend.main:app --reload`")
    elif not clients:
        st.info("No clients found in database.")
    else:
        # Search Filter
        search_query = st.text_input("Search Client by Name", placeholder="Type client name...").strip().lower()
        
        filtered_clients = [
            c for c in clients if not search_query or search_query in c.get("name", "").lower()
        ]
        
        if filtered_clients:
            # Format DataFrame for Streamlit Table
            df = pd.DataFrame(filtered_clients)
            df = df.rename(columns={
                "id": "ID",
                "name": "Full Name",
                "phone": "Phone Number",
                "email": "Email Address",
                "active": "Is Active",
                "created_at": "Created At"
            })
            
            # Format display values
            df["Is Active"] = df["Is Active"].apply(lambda val: "✅ Active" if val else "❌ Inactive")
            df["Phone Number"] = df["Phone Number"].fillna("N/A")
            df["Email Address"] = df["Email Address"].fillna("N/A")
            
            st.dataframe(
                df[["ID", "Full Name", "Phone Number", "Email Address", "Is Active", "Created At"]],
                width="stretch",
                hide_index=True
            )
            st.caption(f"Showing {len(filtered_clients)} client(s)")
        else:
            st.warning("No clients match your search query.")

with tab2:
    st.subheader("Register a New Client")
    st.write("Fill out the form below to create a new client record via the backend REST API.")
    
    with st.form(key="add_client_form", clear_on_submit=False):
        name_input = st.text_input("Client Full Name *", placeholder="e.g. John Doe")
        phone_input = st.text_input("Phone Number (10 digits)", placeholder="e.g. 9828376353")
        email_input = st.text_input("Email Address", placeholder="e.g. john.doe@example.com")
        active_input = st.checkbox("Active Client Status", value=True)
        
        submit_btn = st.form_submit_button("Add Client", type="primary")

    # Display feedback message directly below the Add Client form
    if submit_btn:
        name_val = name_input.strip()
        phone_val = phone_input.strip()
        email_val = email_input.strip()
        
        digits_only = re.sub(r"\D", "", phone_val) if phone_val else ""
        if phone_val and phone_val.startswith("+91") and len(digits_only) > 10:
            digits_only = digits_only[2:]
        elif phone_val and phone_val.startswith("+1") and len(digits_only) > 10:
            digits_only = digits_only[1:]
        elif phone_val and phone_val.startswith("+44") and len(digits_only) > 10:
            digits_only = digits_only[2:]
        
        # Validation Checks
        if not name_val:
            st.error("❌ Invalid Field: Client Name is required!")
        elif phone_val and not PHONE_REGEX.match(phone_val):
            st.error("❌ Invalid Field: Phone number must contain valid digits only (e.g. 9828376353). Alphabets and letters are not allowed!")
        elif phone_val and len(digits_only) != 10:
            st.error(f"❌ Invalid Field: Phone number must be a valid 10-digit number! (Found {len(digits_only)} digits)")
        elif email_val and not EMAIL_REGEX.match(email_val):
            st.error("❌ Invalid Field: Please enter a valid email address (e.g. user@example.com).")
        elif not health_info["healthy"]:
            st.error("❌ API Error: Backend server is offline.")
        else:
            try:
                new_client = create_client(
                    name=name_val,
                    phone=phone_val if phone_val else None,
                    email=email_val if email_val else None,
                    active=active_input
                )
                st.success(f"🎉 Success! Client '{new_client['name']}' (ID: #{new_client['id']}) was successfully added!")
            except Exception as e:
                st.error(f"❌ Creation Failed: {e}")

with tab3:
    st.subheader("Client Profile & Session History")
    st.write("Fetch individual client details (`GET /clients/{client_id}`) and full chronological session history (`GET /clients/{client_id}/sessions`).")
    
    if not health_info["healthy"]:
        st.info("Backend server is currently offline.")
    else:
        # Option to select existing client or enter ID manually
        client_options = {f"#{c['id']} - {c['name']}": c['id'] for c in clients}
        
        lookup_col1, lookup_col2 = st.columns([2, 1])
        with lookup_col1:
            selected_option = st.selectbox("Select Client from Roster", options=["-- Select Client --"] + list(client_options.keys()))
        with lookup_col2:
            manual_id = st.number_input("Or Enter Client ID", min_value=1, step=1, value=1)
        
        # Determine target ID
        target_id = client_options[selected_option] if selected_option != "-- Select Client --" else int(manual_id)
        
        if st.button("Fetch Client Profile & History", type="primary"):
            st.session_state["profile_client_id"] = target_id
            st.session_state.pop("complete_session_msg", None)
        
        active_profile_id = st.session_state.get("profile_client_id")
        if active_profile_id is not None:
            try:
                client_detail = get_client(active_profile_id)
                client_sessions = get_client_sessions(active_profile_id)
                st.success(f"Successfully retrieved Client #{client_detail['id']} and {len(client_sessions)} session(s)!")
                
                # Render Profile Summary Card
                st.markdown("#### 👤 Client Profile")
                p_col1, p_col2 = st.columns(2)
                with p_col1:
                    st.markdown(f"**Client ID:** #{client_detail['id']}")
                    st.markdown(f"**Full Name:** {client_detail['name']}")
                    st.markdown(f"**Active Status:** {'✅ Active' if client_detail['active'] else '❌ Inactive'}")
                with p_col2:
                    st.markdown(f"**Phone Number:** {client_detail.get('phone') or 'N/A'}")
                    st.markdown(f"**Email Address:** {client_detail.get('email') or 'N/A'}")
                    st.markdown(f"**Registered On:** {client_detail.get('created_at') or 'N/A'}")
                
                st.markdown("---")
                st.markdown("#### 📅 Chronological Session History")
                
                if not client_sessions:
                    st.info("No workout sessions recorded for this client yet.")
                else:
                    # Session status summary metrics
                    completed_cnt = sum(1 for s in client_sessions if s.get("status") == "completed")
                    scheduled_cnt = sum(1 for s in client_sessions if s.get("status") == "scheduled")
                    cancelled_cnt = sum(1 for s in client_sessions if s.get("status") == "cancelled")
                    comp_cnt = sum(1 for s in client_sessions if s.get("status") == "compensation")
                    
                    s_col1, s_col2, s_col3, s_col4 = st.columns(4)
                    with s_col1:
                        st.metric("Completed", completed_cnt)
                    with s_col2:
                        st.metric("Scheduled", scheduled_cnt)
                    with s_col3:
                        st.metric("Cancelled", cancelled_cnt)
                    with s_col4:
                        st.metric("Compensation", comp_cnt)
                    
                    status_badges = {
                        "completed": "✅ Completed",
                        "scheduled": "📅 Scheduled",
                        "cancelled": "❌ Cancelled",
                        "compensation": "🔄 Compensation"
                    }
                    
                    sess_df = pd.DataFrame(client_sessions)
                    sess_df["status"] = sess_df["status"].apply(lambda v: status_badges.get(v, v))
                    sess_df["original_session_id"] = sess_df["original_session_id"].apply(
                        lambda v: f"#{int(v)}" if pd.notna(v) else "—"
                    )
                    sess_df["notes"] = sess_df["notes"].fillna("")
                    
                    sess_df = sess_df.rename(columns={
                        "id": "Session ID",
                        "date": "Date",
                        "start_time": "Time",
                        "gym_location": "Gym Location",
                        "body_part": "Body Part",
                        "status": "Status",
                        "original_session_id": "Original Session",
                        "notes": "Notes"
                    })
                    
                    st.dataframe(
                        sess_df[["Session ID", "Date", "Time", "Gym Location", "Body Part", "Status", "Original Session", "Notes"]],
                        width="stretch",
                        hide_index=True
                    )
                    
                    # Action: Mark a Scheduled / Compensation Session as Completed (PATCH /sessions/{id}/complete)
                    st.markdown("---")
                    st.markdown("#### ✅ Mark Session Completed (`PATCH /sessions/{session_id}/complete`)")
                    
                    completable_sessions = [
                        s for s in client_sessions if s.get("status") in ("scheduled", "compensation")
                    ]
                    if not completable_sessions:
                        st.info("No pending scheduled or compensation sessions to complete for this client.")
                    else:
                        session_choices = {
                            f"#{s['id']} | {s['date']} {s['start_time']} | {s['gym_location']} ({s['body_part']}) [{s['status']}]": s["id"]
                            for s in completable_sessions
                        }
                        with st.form(key="complete_session_form", clear_on_submit=True):
                            chosen_session_label = st.selectbox(
                                "Select Pending Session to Complete",
                                options=list(session_choices.keys())
                            )
                            completion_notes = st.text_input(
                                "Completion Notes (optional)",
                                placeholder="e.g. Great form, increased bench weight by 5kg"
                            )
                            complete_btn = st.form_submit_button("Mark as Completed", type="primary")
                        
                        if complete_btn:
                            try:
                                updated_sess = complete_session(
                                    session_id=session_choices[chosen_session_label],
                                    notes=completion_notes.strip() if completion_notes.strip() else None,
                                )
                                st.session_state["complete_session_msg"] = (
                                    f"🎉 Session #{updated_sess['id']} on {updated_sess['date']} "
                                    f"at {updated_sess['start_time']} marked as completed!"
                                )
                                st.rerun()
                            except Exception as comp_err:
                                st.error(f"❌ Could not complete session: {comp_err}")
                    
                    if "complete_session_msg" in st.session_state:
                        st.success(st.session_state.pop("complete_session_msg"))
            except Exception as err:
                st.error(f"❌ Lookup Error: {err}")

with tab4:
    st.subheader("Schedule a Workout Session")
    st.write("Create a new workout session record via `POST /sessions` (includes client existence check and double-booking conflict detection).")
    
    if not health_info["healthy"]:
        st.info("Backend server is currently offline.")
    elif not clients:
        st.info("No clients available. Please register a client first before scheduling a session.")
    else:
        session_client_options = {f"#{c['id']} - {c['name']}": c['id'] for c in clients}
        
        with st.form(key="schedule_session_form", clear_on_submit=False):
            selected_client_label = st.selectbox("Select Client *", options=list(session_client_options.keys()))
            
            dt_col1, dt_col2 = st.columns(2)
            with dt_col1:
                session_date = st.date_input("Session Date *", value=dt_date.today())
            with dt_col2:
                session_time = st.time_input("Start Time *", value=dt_time(10, 0), step=1800)
            
            loc_col1, loc_col2 = st.columns(2)
            with loc_col1:
                gym_location = st.selectbox("Gym Location *", options=GYM_LOCATIONS)
            with loc_col2:
                body_part = st.selectbox("Body Part *", options=BODY_PARTS)
            
            session_status = st.selectbox("Initial Status", options=["scheduled", "completed"], index=0)
            session_notes = st.text_area("Notes (optional)", placeholder="e.g. Focus on progressive overload...")
            
            schedule_submit = st.form_submit_button("Schedule Session", type="primary")
        
        if schedule_submit:
            try:
                created_session = create_session(
                    client_id=session_client_options[selected_client_label],
                    date=session_date.strftime("%Y-%m-%d"),
                    start_time=session_time.strftime("%H:%M"),
                    gym_location=gym_location,
                    body_part=body_part,
                    status=session_status,
                    notes=session_notes.strip() if session_notes.strip() else None,
                )
                st.success(
                    f"🎉 Success! Session #{created_session['id']} scheduled for {selected_client_label} "
                    f"on {created_session['date']} at {created_session['start_time']} ({created_session['gym_location']})."
                )
            except Exception as err:
                st.error(f"❌ Could not schedule session: {err}")
