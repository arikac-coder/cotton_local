import datetime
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
        # role="SNOWFLAKE_ROLE",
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
    STUDY = load_lookup(con, "STUDY", "NAME")
    SITE = load_lookup(con, "SITE", "SITE_NAME")
    COLLABORATOR = load_lookup(
        con, "COLLABORATOR", "FIRST_NAME || ' ' || LAST_NAME"
    )
    EXPERIMENT_TYPE = load_lookup(con, "EXPERIMENT_TYPE", "DESCRIPTION")
except snowflake.connector.errors.Error as e:
    st.error(f"Could not load dropdown options: {e}")
    st.stop()

st.title("Add a trial")

with st.form("trial_form", clear_on_submit=True):
    study_name = st.selectbox(
        "Study",
        options=list(STUDY.keys()),
        index=None,
        placeholder="Select a study",
    )
    year = st.number_input(
        "Year",
        min_value=2020,
        max_value=2100,
        value=datetime.date.today().year,
        step=1,
    )
    site_name = st.selectbox(
        "Site",
        options=list(SITE.keys()),
        index=None,
        placeholder="Select a site",
    )
    collab_name = st.selectbox(
        "Collaborator",
        options=list(COLLABORATOR.keys()),
        index=None,
        placeholder="Select a collaborator",
    )
    exp_type_name = st.selectbox(
        "Experiment Type",
        options=list(EXPERIMENT_TYPE.keys()),
        index=None,
        placeholder="Select an experiment type",
    )
    submitted = st.form_submit_button("Submit")

if submitted:
    if study_name is None:
        st.error("Study is required.")
    elif site_name is None:
        st.error("Site is required.")
    elif collab_name is None:
        st.error("Collaborator is required.")
    elif exp_type_name is None:
        st.error("Experiment type is required.")
    else:
        try:
            with con.cursor() as cur:
                cur.execute(
                    "INSERT INTO TRIAL (study_id, year, site_id, collab_id, exp_type_id) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (
                        STUDY[study_name],
                        int(year),
                        SITE[site_name],
                        COLLABORATOR[collab_name],
                        EXPERIMENT_TYPE[exp_type_name],
                    ),
                )
            st.success("Trial saved!")
        except snowflake.connector.errors.Error as e:
            st.error(f"Insert failed: {e}")