import boto3
import pandas as pd
from io import StringIO
from dotenv import load_dotenv
import os
import snowflake.connector

# ── Load credentials ────────────────────────────────────────────
load_dotenv()

# ── Step 1: Read clean CSV from S3 ──────────────────────────────
print("Reading clean data from S3...")
s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION')
)

bucket_name = os.getenv('S3_BUCKET_NAME')
response = s3_client.get_object(Bucket=bucket_name, Key='clean/uber_data_clean.csv')
csv_content = response['Body'].read().decode('utf-8')
df = pd.read_csv(StringIO(csv_content))
print(f"Loaded {len(df)} rows from S3")

# ── Step 2: Connect to Snowflake ────────────────────────────────
print("\nConnecting to Snowflake...")
conn = snowflake.connector.connect(
    user=os.getenv('SNOWFLAKE_USER'),
    password=os.getenv('SNOWFLAKE_PASSWORD'),
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
    database=os.getenv('SNOWFLAKE_DATABASE'),
    schema=os.getenv('SNOWFLAKE_SCHEMA')
)
cursor = conn.cursor()
print("Connected to Snowflake successfully!")

# ── Step 3: Create table in Snowflake ───────────────────────────
print("\nCreating table in Snowflake...")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS UBER_TRIPS (
        Date DATE,
        Time TIME,
        Booking_ID VARCHAR(50),
        Booking_Status VARCHAR(50),
        Customer_ID VARCHAR(50),
        Vehicle_Type VARCHAR(50),
        Pickup_Location VARCHAR(100),
        Drop_Location VARCHAR(100),
        Avg_VTAT FLOAT,
        Avg_CTAT FLOAT,
        Cancelled_Rides_by_Customer FLOAT,
        Reason_for_cancelling_by_Customer VARCHAR(255),
        Cancelled_Rides_by_Driver FLOAT,
        Driver_Cancellation_Reason VARCHAR(255),
        Incomplete_Rides FLOAT,
        Incomplete_Rides_Reason VARCHAR(255),
        Booking_Value FLOAT,
        Ride_Distance FLOAT,
        Driver_Ratings FLOAT,
        Customer_Rating FLOAT,
        Payment_Method VARCHAR(50),
        Hour_of_Day INTEGER,
        Day_of_Week VARCHAR(20),
        Month VARCHAR(20),
        Is_Duplicate_Booking BOOLEAN
    )
""")
print("Table UBER_TRIPS created successfully!")

# ── Step 4: Load data row by row into Snowflake ─────────────────
print("\nLoading data into Snowflake...")
df = df.where(pd.notnull(df), None)

success_count = 0
error_count = 0

for _, row in df.iterrows():
    try:
        cursor.execute("""
            INSERT INTO UBER_TRIPS VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, tuple(row))
        success_count += 1
        if success_count % 10000 == 0:
            print(f"  Loaded {success_count} rows so far...")
    except Exception as e:
        error_count += 1

print(f"\nDone! {success_count} rows loaded successfully, {error_count} errors")

# ── Step 5: Verify the data in Snowflake ────────────────────────
print("\nVerifying data in Snowflake...")
cursor.execute("SELECT COUNT(*) FROM UBER_TRIPS")
count = cursor.fetchone()[0]
print(f"Total rows in Snowflake UBER_TRIPS table: {count}")

cursor.execute("""
    SELECT Booking_Status, COUNT(*) as Count
    FROM UBER_TRIPS
    GROUP BY Booking_Status
    ORDER BY Count DESC
""")
print("\nBooking Status Breakdown:")
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]}")

# ── Step 6: Close connection ─────────────────────────────────────
cursor.close()
conn.close()
print("\nSnowflake connection closed.")