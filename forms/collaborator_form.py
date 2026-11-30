import os

import snowflake.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        user=os.getenv("SNOWFLAKE_USER"),
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        authenticator="externalbrowser",
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema="COTTON",
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        enable_server_session_keep_alive_auto_detection = False,
        client_store_temporary_credential=True,
        # role=os.getenv("SNOWFLAKE_ROLE"),
    )


@st.cache_data(ttl=600)
def load_lookup(_con, table):
    # table name comes from our own code below, never from user input
    with _con.cursor() as cur:
        cur.execute(f"SELECT NAME, ID FROM {table} ORDER BY NAME")
        return {description: int(row_id) for description, row_id in cur.fetchall()}


con = get_connection()

try:
    STATES = load_lookup(con, "STATE")
    INSTITUTIONS = load_lookup(con, "INSTITUTION")
except snowflake.connector.errors.Error as e:
    st.error(f"Could not load dropdown options: {e}")
    st.stop()

st.title("Add a collaborator")

with st.form("entry_form", clear_on_submit=True):
    first_name = st.text_input("First Name")
    last_name = st.text_input("Last Name")
    email = st.text_input("Email")
    state_name = st.selectbox(
        "State",
        options=list(STATES.keys()),
        index=None,
        placeholder="Select a state",
    )
    institution_name = st.selectbox(
        "Institution",
        options=list(INSTITUTIONS.keys()),
        index=None,
        placeholder="Select an institution",
    )
    submitted = st.form_submit_button("Submit")

if submitted:
    if not first_name.strip() or not last_name.strip():
        st.error("First and last name are required.")
    elif state_name is None:
        st.error("State is required.")
    elif institution_name is None:
        st.error("Institution is required.")
    else:
        try:
            with con.cursor() as cur:
                cur.execute(
                    "INSERT INTO COLLABORATOR (first_name, last_name, email, state_id, institution_id) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (
                        first_name.strip(),
                        last_name.strip(),
                        email.strip(),
                        STATES[state_name],
                        INSTITUTIONS[institution_name],
                    ),
                )
            st.success("Record saved!")
        except snowflake.connector.errors.Error as e:
            st.error(f"Insert failed: {e}")