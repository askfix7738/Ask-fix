import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

services_data = [
    {
        "name": "AC Repair",
        "category": "AC",
        "service_type": "repair",
        "description": "Expert AC repair service for all brands. Quick diagnosis and fix for cooling issues, gas leaks, and more.",
        "base_price": 299.0,
        "image": None
    },
    {
        "name": "AC Installation",
        "category": "AC",
        "service_type": "installation",
        "description": "Professional AC installation service with proper mounting and gas charging.",
        "base_price": 499.0,
        "image": None
    },
    {
        "name": "Refrigerator Repair",
        "category": "Refrigerator",
        "service_type": "repair",
        "description": "Complete refrigerator repair including cooling issues, compressor problems, and more.",
        "base_price": 349.0,
        "image": None
    },
    {
        "name": "Washing Machine Repair",
        "category": "Washing Machine",
        "service_type": "repair",
        "description": "Expert washing machine repair for both top-load and front-load machines.",
        "base_price": 299.0,
        "image": None
    },
    {
        "name": "TV Repair",
        "category": "TV",
        "service_type": "repair",
        "description": "LED, LCD, Smart TV repair service. Display, sound, and connectivity issues fixed.",
        "base_price": 399.0,
        "image": None
    },
    {
        "name": "Microwave Repair",
        "category": "Microwave",
        "service_type": "repair",
        "description": "Microwave oven repair service for all brands. Heating, turntable, and control panel issues.",
        "base_price": 249.0,
        "image": None
    },
    {
        "name": "RO Water Purifier Service",
        "category": "Other",
        "service_type": "maintenance",
        "description": "Complete RO water purifier service including filter change and membrane cleaning.",
        "base_price": 399.0,
        "image": None
    },
    {
        "name": "Geyser Repair",
        "category": "Other",
        "service_type": "repair",
        "description": "Water heater and geyser repair service. Heating element, thermostat replacement.",
        "base_price": 299.0,
        "image": None
    }
]

async def seed_services():
    from datetime import datetime
    
    # Check if services already exist
    count = await db.services.count_documents({})
    if count > 0:
        print(f"Database already has {count} services. Skipping seed.")
        return
    
    # Add created_at to each service
    for service in services_data:
        service['created_at'] = datetime.utcnow()
    
    # Insert services
    result = await db.services.insert_many(services_data)
    print(f"Successfully inserted {len(result.inserted_ids)} services!")
    
    # Create admin user if doesn't exist
    admin_exists = await db.users.find_one({"email": "admin@askfix.in"})
    if not admin_exists:
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        
        admin_user = {
            "name": "Admin User",
            "email": "admin@askfix.in",
            "phone": "9999999999",
            "password": pwd_context.hash("admin123"),
            "role": "admin",
            "created_at": datetime.utcnow()
        }
        await db.users.insert_one(admin_user)
        print("Admin user created (admin@askfix.in / admin123)")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_services())
