from pymongo import MongoClient
import os

# Replace with your connection string (or use from .env)
MONGO_URI = "mongodb+srv://ayushpandeyad23:zh5NT8H8bnHqG9fs@cluster0.ykae4dt.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

# Connect to MongoDB
client = MongoClient(MONGO_URI)

try:
    # Ping the server
    client.admin.command("ping")
    print("✅ MongoDB connection successful!")

    # List databases
    print("Databases:", client.list_database_names())

except Exception as e:
    print("❌ Connection failed:", e)
