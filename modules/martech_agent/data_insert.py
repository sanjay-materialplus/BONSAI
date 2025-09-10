import psycopg2
import pandas as pd

# Database connection details
DB_HOST = "172.18.0.4"  # e.g., "localhost"
DB_NAME = "n8n"
DB_USER = "root"
DB_PASSWORD = "password"
DB_PORT = "5432"  # Default PostgreSQL port

# Path to the CSV file
csv_file_path = "/home/ubuntu/Project/AI-Agents/Customer_Segmentation_Data.csv"
customer_data_final = pd.read_csv(csv_file_path)
# Dataframe (assuming customer_data_final is already loaded in your environment)
df = customer_data_final.copy()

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

    # Create table query
    create_table_query = """
    CREATE TABLE IF NOT EXISTS customer_data (
        CustomerID INT PRIMARY KEY,
        Email TEXT,
        Age INT,
        Gender TEXT,
        Location TEXT,
        IncomeLevel TEXT,
        PurchaseFrequency6Mo INT,
        DaysSinceLastEmailOpen INT,
        EmailOpenRate FLOAT,
        PreferredChannel TEXT,
        RespondsToLoyaltyProgram BOOLEAN,
        AverageOrderValue FLOAT,
        LifetimeValue FLOAT,
        DaysSinceLastPurchase INT,
        VisitedDuringSale BOOLEAN,
        NewsletterEngagement TEXT,
        ClickedRecentCampaign BOOLEAN,
        SocialAdConversion BOOLEAN,
        SMSCampaignRevenue FLOAT,
        UpsellLikelihoodScore FLOAT,
        ChurnRiskScore FLOAT,
        BrandAffinity TEXT,
        PrimarySpendingCategory TEXT
    );
    """

    cursor.execute(create_table_query)
    conn.commit()

    # Prepare Insert Query
    insert_query = """
    INSERT INTO customer_data (
        CustomerID, Email, Age, Gender, Location, IncomeLevel,
        PurchaseFrequency6Mo, DaysSinceLastEmailOpen, EmailOpenRate,
        PreferredChannel, RespondsToLoyaltyProgram, AverageOrderValue,
        LifetimeValue, DaysSinceLastPurchase, VisitedDuringSale,
        NewsletterEngagement, ClickedRecentCampaign, SocialAdConversion,
        SMSCampaignRevenue, UpsellLikelihoodScore, ChurnRiskScore,
        BrandAffinity, PrimarySpendingCategory
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s, %s, %s
    ) ON CONFLICT (CustomerID) DO NOTHING;
    """

    # Insert data
    for _, row in customer_data_final.iterrows():
        cursor.execute(create_table_query)
        cursor.execute(insert_query, (
            row.CustomerID, row.Email, row.Age, row.Gender, row.Location, row.IncomeLevel,
            row.PurchaseFrequency6Mo, row.DaysSinceLastEmailOpen, row.EmailOpenRate,
            row.PreferredChannel, row.RespondsToLoyaltyProgram, row.AverageOrderValue,
            row.LifetimeValue, row.DaysSinceLastPurchase, row.VisitedDuringSale,
            row.NewsletterEngagement, row.ClickedRecentCampaign, row.SocialAdConversion,
            row.SMSCampaignRevenue, row.UpsellLikelihoodScore, row.ChurnRiskScore,
            row.PrimarySpendingCategory
        )

    # Bulk insert
    data_tuples = [tuple(x) for x in df.itertuples(index=False, name=None)]
    cursor.executemany(insert_table_query, data_tuples)
    conn.commit()

    print("Data inserted successfully!")

except Exception as e:
    print("Error:", e)

finally:
    cursor.close()
    conn.close()
    print("Database connection closed.")

import psycopg2

# Database connection details
DB_HOST = "172.18.0.4"  # e.g., "localhost"
DB_NAME = "n8n"
DB_USER = "root"
DB_PASSWORD = "password"
DB_PORT = "5432"  # Default PostgreSQL port

# Connect to PostgreSQL and execute the deletion query
# Connect to PostgreSQL and execute the deletion query
try:
    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    cursor = conn.cursor()
    print("Connected to PostgreSQL successfully!")

    # SQL query to drop all tables except customer_data
    delete_tables_query = """
    DO $$ 
    DECLARE 
        r RECORD;
    BEGIN
        FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename != 'customer_data') 
        LOOP
            EXECUTE 'DROP TABLE IF EXISTS "' || r.tablename || '" CASCADE';
        END LOOP;
    END $$;
    """

    # Execute query
    cursor.execute(delete_tables_query)
    conn.commit()
    print("All other tables deleted successfully!")

except Exception as e:
    print("Error:", e)

finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()
    print("Database connection closed.")


try:
    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    cursor = conn.cursor()
    print("Connected to PostgreSQL successfully!")

    # Execute query to list tables
    cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public';")
    tables = cursor.fetchall()

    print("Tables in the database:")
    for table in tables:
        print(table[0])

except Exception as e:
    print("Error:", e)

finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()
    print("Database connection closed.")