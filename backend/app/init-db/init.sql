-- /Bonsai/backend/init-db/init.sql

-- Drop the table if it exists to ensure a clean slate on restart
DROP TABLE IF EXISTS customer_data;

-- Create the table using the schema you provided
CREATE TABLE customer_data (
    customerid INT PRIMARY KEY,
    age INT,
    gender VARCHAR(10),
    location VARCHAR(50),
    incomelevel VARCHAR(20),
    purchasefrequency6mo INT,
    dayssincelastemailopen INT,
    emailopenrate FLOAT,
    preferredchannel VARCHAR(50),
    respondstoloyaltyprogram BOOLEAN,
    averageordervalue FLOAT,
    lifetimevalue FLOAT,
    dayssincelastpurchase INT,
    visitedduringsale BOOLEAN,
    holidayshopper BOOLEAN,
    newsletterengagement VARCHAR(20),
    clickedrecentcampaign BOOLEAN,
    socialadconversion BOOLEAN,
    smscampaignrevenue FLOAT,
    upselllikelihoodscore FLOAT,
    churnriskscore FLOAT,
    brandaffinity VARCHAR(50),
    primaryspendingcategory VARCHAR(100),
    income FLOAT
);

-- Copy the data from the CSV file into the newly created table.
-- The file path '/data/customer_data.csv' corresponds to the volume mount in docker-compose.
COPY customer_data FROM '/data/customer_data.csv' DELIMITER ',' CSV HEADER;
