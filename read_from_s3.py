import boto3
import pandas as pd
from io import StringIO
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Connect to S3
s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION')
)

# Read the CSV from S3
bucket_name = os.getenv('S3_BUCKET_NAME')
file_key = 'raw/uber_data.csv'        # adjust this to your exact filename

print(f"Reading file from S3: s3://{bucket_name}/{file_key}")

response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
csv_content = response['Body'].read().decode('utf-8')

# Load into pandas dataframe
df = pd.read_csv(StringIO(csv_content))

# Quick look at the data
print("\n--- Shape (rows, columns) ---")
print(df.shape)

print("\n--- Column Names ---")
print(df.columns.tolist())

print("\n--- First 5 Rows ---")
print(df.head())

print("\n--- Data Types ---")
print(df.dtypes)

print("\n--- Null Values per Column ---")
print(df.isnull().sum())