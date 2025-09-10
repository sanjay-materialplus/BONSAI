import psycopg2
import pandas as pd

# Database connection details
DB_HOST = "localhost"  # e.g., "localhost"
DB_NAME = "n8n"
DB_USER = "root"
DB_PASSWORD = "password"
DB_PORT = "5433"  # Default PostgreSQL port

# Path to the CSV file
csv_file_path = "Segmented_Customer_Data.csv"
customer_data_final = pd.read_csv(csv_file_path)
# Dataframe (assuming customer_data_final is already loaded in your environment)
df = customer_data_final.copy()

# Connect to PostgreSQL and insert data
# Connect to PostgreSQL and insert data
try:
    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    cursor = conn.cursor()

    # Drop existing customer_data table if exists
    cursor.execute("DROP TABLE IF EXISTS customer_data;")

    # Create table query matching your DataFrame schema
    create_table_query = """
    CREATE TABLE customer_data (
        customerid INT PRIMARY KEY,
        age INT,
        gender TEXT,
        location TEXT,
        incomelevel TEXT,
        purchasefrequency6mo INT,
        dayssincelastemailopen INT,
        emailopenrate FLOAT,
        preferredchannel TEXT,
        respondstoloyaltyprogram BOOLEAN,
        averageordervalue FLOAT,
        lifetimevalue FLOAT,
        dayssincelastpurchase INT,
        visitedduringsale BOOLEAN,
        holidayshopper BOOLEAN,
        newsletterengagement TEXT,
        clickedrecentcampaign BOOLEAN,
        socialadconversion BOOLEAN,
        smscampaignrevenue FLOAT,
        upselllikelihoodscore FLOAT,
        churnriskscore FLOAT,
        brandaffinity TEXT,
        primaryspendingcategory TEXT,
        income FLOAT
    );
    """

    cursor.execute(create_table_query)
    conn.commit()

    # Prepare Insert Query
    insert_query = """
    INSERT INTO customer_data (
        customerid, age, gender, location, incomelevel,
        purchasefrequency6mo, dayssincelastemailopen, emailopenrate,
        preferredchannel, respondstoloyaltyprogram, averageordervalue,
        lifetimevalue, dayssincelastpurchase, visitedduringsale,
        holidayshopper, newsletterengagement, clickedrecentcampaign,
        socialadconversion, smscampaignrevenue, upselllikelihoodscore,
        churnriskscore, brandaffinity, primaryspendingcategory, income
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
    ) ON CONFLICT (customerid) DO NOTHING;
    """

    # Bulk insert
    data_tuples = [tuple(row) for row in df.itertuples(index=False, name=None)]
    cursor.executemany(insert_query, data_tuples)
    conn.commit()

    print("Data inserted successfully!")

except Exception as e:
    print("Error:", e)

finally:
    cursor.close()
    conn.close()
    print("Database connection closed.")









import sqlite3
import psycopg2
import pandas as pd

# Database connection details
DB_HOST = "localhost"  # e.g., "localhost"
DB_NAME = "n8n"
DB_USER = "root"
DB_PASSWORD = "password"
DB_PORT = "5433"  # Default PostgreSQL port

# Step 1: Connect to SQLite
sqlite_conn = sqlite3.connect('/Users/chandan.verma/Desktop/D/Projects/PoC/AI-Agents/travel.sqlite')
sqlite_cursor = sqlite_conn.cursor()

# Step 2: Connect to PostgreSQL
pg_conn = psycopg2.connect(
    host=DB_HOST,
    database=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD,
    port=DB_PORT
)
pg_cursor = pg_conn.cursor()

target_tables = ["car_rentals", "hotels", "trip_recommendations"]

sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = sqlite_cursor.fetchall()

type_mapping = {
    "INTEGER": "INTEGER",
    "TEXT": "TEXT",
    "REAL": "DOUBLE PRECISION",
    "BLOB": "BYTEA",
    "NUMERIC": "NUMERIC",
    "DATE": "DATE",
    "DATETIME": "TIMESTAMP"
}

for table_name in tables:
    table_name = table_name[0]
    if table_name not in target_tables:
        continue

    print(f"Processing table: {table_name}")

    # Get column definitions
    sqlite_cursor.execute(f"PRAGMA table_info({table_name});")
    columns_info = sqlite_cursor.fetchall()
    column_defs = []
    column_names = []

    for col in columns_info:
        name, col_type = col[1], col[2].upper()
        pg_type = type_mapping.get(col_type, "TEXT")  # default to TEXT
        column_defs.append(f'"{name}" {pg_type}')
        column_names.append(name)

    # Create table in PostgreSQL
    columns_sql = ", ".join(column_defs)
    create_sql = f'CREATE TABLE IF NOT EXISTS "{table_name}" ({columns_sql});'
    pg_cursor.execute(create_sql)
    pg_conn.commit()

    # Fetch and insert data
    sqlite_cursor.execute(f"SELECT * FROM {table_name}")
    rows = sqlite_cursor.fetchall()

    columns = ", ".join([f'"{col}"' for col in column_names])
    placeholders = ", ".join(["%s"] * len(column_names))

    for row in rows:
        pg_cursor.execute(
            f'INSERT INTO "{table_name}" ({columns}) VALUES ({placeholders})',
            row
        )

    pg_conn.commit()
    print(f"Inserted {len(rows)} rows into {table_name}.")

# Close connections
sqlite_conn.close()
pg_cursor.close()
pg_conn.close()


data = [0,4,7,12,13,14,29,36,39,44,46,50,52,54,56,58,59,64,66,68,76,87,90,91,94,97,102,107,110,111,113,116,118,119,120,122,125,126,134,142,146,151,161,163,164,165,167,168,169,170,174,175,176,177,181,186,190,191,193,195,200,205,208,213,217,219,220,224,225,229,232,233,237,245,254,260,261,262,263,266,267,268,269,276,278,281,282,283,285,288,290,300,303,304,313,314,315,316,317,320,325,329,332,336,339,342,346,347,350,353,356,358,364,365,367,369,377,378,379,384,389,396,400,401,402,405,411,413,417,424,426,428,432,434,437,438,445,448,449,453,454,455,457,461,463,466,467,472,475,479,480,483,488,492,496,497,503,505,506,507,508,509,511,515,520,523,524,525,531,532,534,536,542,545,547,549,552,556,558,559,560,565,573,575,579,585,590,592,599,601,603,604,608,609,610,612,615,622,625,633,635,642,646,651,652,653,655,656,658,659,666,668,676,679,682,684,687,688,693,697,710,713,714,720,724,735,743,747,748,757,758,772,774,780,783,792,800,806,808,810,815,823,824]
len(data)