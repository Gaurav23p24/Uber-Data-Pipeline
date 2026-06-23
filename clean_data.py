import boto3
import pandas as pd
from io import StringIO
from dotenv import load_dotenv
import os

# ── Load credentials ────────────────────────────────────────────
load_dotenv()

s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION')
)

bucket_name = os.getenv('S3_BUCKET_NAME')

# ── Step 1: Read raw CSV from S3 ────────────────────────────────
print("Reading raw data from S3...")
response = s3_client.get_object(Bucket=bucket_name, Key='raw/uber_data.csv')
csv_content = response['Body'].read().decode('utf-8')
df = pd.read_csv(StringIO(csv_content))
print(f"Raw data shape: {df.shape}")

# ── Step 2: Strip quotes from ID columns ────────────────────────
print("\nCleaning ID columns...")
df['Booking ID'] = df['Booking ID'].str.replace('"', '').str.strip()
df['Customer ID'] = df['Customer ID'].str.replace('"', '').str.strip()

# ── Step 3: Parse Date and Time into proper types ───────────────
print("Parsing Date and Time...")
df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
df['Time'] = pd.to_datetime(df['Time'], format='%H:%M:%S', errors='coerce').dt.time

# ── Step 4: Add derived columns ─────────────────────────────────
print("Adding derived columns...")
df['Hour_of_Day'] = pd.to_datetime(df['Time'].astype(str), format='%H:%M:%S').dt.hour
df['Day_of_Week'] = df['Date'].dt.day_name()
df['Month']       = df['Date'].dt.month_name()

# ── Step 5: Fill Avg VTAT nulls with median ─────────────────────
print("Filling Avg VTAT nulls with median...")
vtat_median = df['Avg VTAT'].median()
df['Avg VTAT'] = df['Avg VTAT'].fillna(vtat_median)

# ── Step 6: Drop fully duplicate rows ───────────────────────────
print("Dropping duplicate rows...")
before = len(df)
df = df.drop_duplicates()
after = len(df)
print(f"Removed {before - after} duplicate rows")

# ── Step 7: Flag duplicate Booking IDs ──────────────────────────
print("Flagging duplicate Booking IDs...")
df['Is_Duplicate_Booking'] = df.duplicated(subset='Booking ID', keep=False)

# ── Step 8: Quick sanity check ──────────────────────────────────
print("\n--- Clean Data Shape ---")
print(df.shape)

print("\n--- Data Types After Cleaning ---")
print(df.dtypes)

print("\n--- Null Values After Cleaning ---")
print(df.isnull().sum())

print("\n--- Sample of Clean Data ---")
print(df.head(3))

# ── Step 9: Save clean data back to S3 ──────────────────────────
print("\nUploading clean data to S3...")
csv_buffer = StringIO()
df.to_csv(csv_buffer, index=False)

s3_client.put_object(
    Bucket=bucket_name,
    Key='clean/uber_data_clean.csv',
    Body=csv_buffer.getvalue()
)

print("Done! Clean data saved to s3://gaurav-uber-data-pipeline-bucket/clean/uber_data_clean.csv")