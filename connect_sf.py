'''https://docs.snowflake.com/en/developer-guide/python-connector/python-connector'''
'''pip install "snowflake-connector-python[pandas]'''

import os

import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

con = snowflake.connector.connect(
    user=os.getenv("SNOWFLAKE_USER"),
    account=os.getenv("SNOWFLAKE_ACCOUNT"),
    authenticator="externalbrowser",  # opens a browser window for SSO login
    database=os.getenv("SNOWFLAKE_DATABASE"),
    schema=("COTTON"),   # optional
    warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
    # role="SNOWFLAKE_ROLE",       # optional,
    enable_server_session_keep_alive_auto_detection = False
)

cur = con.cursor()
cur.execute("SELECT CURRENT_USER(), CURRENT_DATABASE(), CURRENT_SCHEMA()")
print(cur.fetchone())

cur.execute("SELECT * FROM TRIAL_INVENTORY")
df = cur.fetch_pandas_all()

con.close()
