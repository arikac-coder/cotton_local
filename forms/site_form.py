import os

import snowflake.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# SITE.EXP_TYPE has no FK, so by default we store the selected NAME as text.
# Set to True if that column actually holds the EXP_TYPE ID.
EXP_TYPE_STORES_ID = False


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
def load_lookup(_con, table, label_expr, id_col="ID"):
    # table / label_expr / id_col come from our own code below, never from user input
    with _con.cursor() as cur:
        cur.execute(
            f"SELECT {label_expr} AS LABEL, {id_col} FROM {table} ORDER BY LABEL"
        )
        return {label: int(row_id) for label, row_id in cur.fetchall()}


con = get_connection()

try:
    STATE = load_lookup(con, "STATE", "NAME")
    INSTITUTION = load_lookup(con, "INSTITUTION", "NAME")
    EXPERIMENT_TYPE = load_lookup(con, "EXPERIMENT_TYPE", "DESCRIPTION")
except snowflake.connector.errors.Error as e:
    st.error(f"Could not load dropdown options: {e}")
    st.stop()

st.title("Add a site")

with st.form("site_form", clear_on_submit=True):
    site_name = st.text_input("Site Name")
    farm_name = st.text_input("Farm Name")
    institution_name = st.selectbox(
        "Institution",
        options=list(INSTITUTION.keys()),
        index=None,
        placeholder="Select an institution",
    )
    state_name = st.selectbox(
        "State",
        options=list(STATE.keys()),
        index=None,
        placeholder="Select a state",
    )
    exp_type_name = st.selectbox(
        "Experiment Type",
        options=list(EXPERIMENT_TYPE.keys()),
        index=None,
        placeholder="Select an experiment type",
    )
    col1, col2 = st.columns(2)
    lat = col1.number_input(
        "Latitude",
        value=None,
        min_value=-90.0,
        max_value=90.0,
        format="%.6f",
        placeholder="e.g. 33.123456",
    )
    lon = col2.number_input(
        "Longitude",
        value=None,
        min_value=-180.0,
        max_value=180.0,
        format="%.6f",
        placeholder="e.g. -84.123456",
    )
    submitted = st.form_submit_button("Submit")

if submitted:
    if not site_name.strip():
        st.error("Site name is required.")
    elif not farm_name.strip():
        st.error("Farm name is required.")
    elif institution_name is None:
        st.error("Institution is required.")
    elif state_name is None:
        st.error("State is required.")
    elif exp_type_name is None:
        st.error("Experiment type is required.")
    elif lat is None or lon is None:
        st.error("Latitude and longitude are required.")
    else:
        exp_type_value = (
            EXPERIMENT_TYPE[exp_type_name] if EXP_TYPE_STORES_ID else exp_type_name
        )
        try:
            with con.cursor() as cur:
                cur.execute(
                    "INSERT INTO SITE "
                    "(farm_name, institution_id, lat, lon, exp_type, site_name, state_id) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (
                        farm_name.strip(),
                        INSTITUTION[institution_name],
                        lat,
                        lon,
                        exp_type_value,
                        site_name.strip(),
                        STATE[state_name],
                    ),
                )
            # new site should show up in the Trial form's dropdown right away
            st.cache_data.clear()
            st.success("Site saved!")
        except snowflake.connector.errors.Error as e:
            st.error(f"Insert failed: {e}")