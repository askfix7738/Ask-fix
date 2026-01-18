from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from bson import ObjectId
import base64

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 43200  # 30 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Collections
users_collection = db.users
services_collection = db.services
bookings_collection = db.bookings
reviews_collection = db.reviews

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# ============ MODELS ============

class UserRole(str):
    CUSTOMER = "customer"
    TECHNICIAN = "technician"
    ADMIN = "admin"

class ServiceType(str):
    REPAIR = "repair"
    INSTALLATION = "installation"
    MAINTENANCE = "maintenance"

class BookingStatus(str):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class PaymentMethod(str):
    ONLINE = "online"
    COD = "cod"

class PaymentStatus(str):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

# User Models
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: str = "customer"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: str
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Service Models
class ServiceCreate(BaseModel):
    name: str
    category: str  # AC, Refrigerator, Washing Machine, TV, Microwave, etc.
    service_type: str  # repair, installation, maintenance
    description: str
    base_price: float
    image: Optional[str] = None

class ServiceResponse(BaseModel):
    id: str
    name: str
    category: str
    service_type: str
    description: str
    base_price: float
    image: Optional[str] = None
    created_at: datetime

# Booking Models
class BookingCreate(BaseModel):
    service_id: str
    appliance_brand: str
    appliance_model: Optional[str] = None
    issue_description: str
    issue_photos: Optional[List[str]] = []  # base64 images
    preferred_date: str
    preferred_time: str
    address: str
    city: str
    pincode: str
    payment_method: str

class BookingUpdate(BaseModel):
    status: Optional[str] = None
    technician_id: Optional[str] = None
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = None
    completion_notes: Optional[str] = None
    final_amount: Optional[float] = None

class BookingResponse(BaseModel):
    id: str
    customer_id: str
    customer_name: str
    customer_phone: str
    service_id: str
    service_name: str
    service_category: str
    appliance_brand: str
    appliance_model: Optional[str]
    issue_description: str
    issue_photos: List[str]
    preferred_date: str
    preferred_time: str
    address: str
    city: str
    pincode: str
    status: str
    payment_method: str
    payment_status: str
    base_price: float
    final_amount: Optional[float]
    technician_id: Optional[str]
    technician_name: Optional[str]
    scheduled_date: Optional[str]
    scheduled_time: Optional[str]
    completion_notes: Optional[str]
    created_at: datetime
    updated_at: datetime

# Review Models
class ReviewCreate(BaseModel):
    booking_id: str
    rating: int  # 1-5
    comment: Optional[str] = None

class ReviewResponse(BaseModel):
    id: str
    booking_id: str
    customer_id: str
    customer_name: str
    technician_id: str
    technician_name: str
    service_name: str
    rating: int
    comment: Optional[str]
    created_at: datetime

# ============ AUTH UTILITIES ============

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============ AUTH ENDPOINTS ============

@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = {
        "name": user_data.name,
        "email": user_data.email,
        "phone": user_data.phone,
        "password": hash_password(user_data.password),
        "role": user_data.role,
        "created_at": datetime.utcnow()
    }
    
    result = await users_collection.insert_one(user_dict)
    user_dict["_id"] = result.inserted_id
    
    # Create token
    access_token = create_access_token(data={"sub": str(result.inserted_id)})
    
    user_response = UserResponse(
        id=str(user_dict["_id"]),
        name=user_dict["name"],
        email=user_dict["email"],
        phone=user_dict["phone"],
        role=user_dict["role"],
        created_at=user_dict["created_at"]
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    # Find user
    user = await users_collection.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Create token
    access_token = create_access_token(data={"sub": str(user["_id"])})
    
    user_response = UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        phone=user["phone"],
        role=user["role"],
        created_at=user["created_at"]
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user["_id"]),
        name=current_user["name"],
        email=current_user["email"],
        phone=current_user["phone"],
        role=current_user["role"],
        created_at=current_user["created_at"]
    )

# ============ SERVICE ENDPOINTS ============

@api_router.post("/services", response_model=ServiceResponse)
async def create_service(service_data: ServiceCreate, current_user = Depends(get_current_user)):
    # Only admin can create services
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admin can create services")
    
    service_dict = service_data.dict()
    service_dict["created_at"] = datetime.utcnow()
    
    result = await services_collection.insert_one(service_dict)
    service_dict["_id"] = result.inserted_id
    
    return ServiceResponse(
        id=str(service_dict["_id"]),
        **{k: v for k, v in service_dict.items() if k != "_id"}
    )

@api_router.get("/services", response_model=List[ServiceResponse])
async def get_services():
    services = await services_collection.find().to_list(1000)
    return [
        ServiceResponse(
            id=str(service["_id"]),
            **{k: v for k, v in service.items() if k != "_id"}
        )
        for service in services
    ]

@api_router.get("/services/{service_id}", response_model=ServiceResponse)
async def get_service(service_id: str):
    service = await services_collection.find_one({"_id": ObjectId(service_id)})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return ServiceResponse(
        id=str(service["_id"]),
        **{k: v for k, v in service.items() if k != "_id"}
    )

# ============ BOOKING ENDPOINTS ============

@api_router.post("/bookings", response_model=BookingResponse)
async def create_booking(booking_data: BookingCreate, current_user = Depends(get_current_user)):
    # Get service details
    service = await services_collection.find_one({"_id": ObjectId(booking_data.service_id)})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    booking_dict = {
        "customer_id": str(current_user["_id"]),
        "customer_name": current_user["name"],
        "customer_phone": current_user["phone"],
        "service_id": booking_data.service_id,
        "service_name": service["name"],
        "service_category": service["category"],
        "appliance_brand": booking_data.appliance_brand,
        "appliance_model": booking_data.appliance_model,
        "issue_description": booking_data.issue_description,
        "issue_photos": booking_data.issue_photos or [],
        "preferred_date": booking_data.preferred_date,
        "preferred_time": booking_data.preferred_time,
        "address": booking_data.address,
        "city": booking_data.city,
        "pincode": booking_data.pincode,
        "status": "pending",
        "payment_method": booking_data.payment_method,
        "payment_status": "pending",
        "base_price": service["base_price"],
        "final_amount": None,
        "technician_id": None,
        "technician_name": None,
        "scheduled_date": None,
        "scheduled_time": None,
        "completion_notes": None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await bookings_collection.insert_one(booking_dict)
    booking_dict["_id"] = result.inserted_id
    
    return BookingResponse(
        id=str(booking_dict["_id"]),
        **{k: v for k, v in booking_dict.items() if k != "_id"}
    )

@api_router.get("/bookings", response_model=List[BookingResponse])
async def get_bookings(current_user = Depends(get_current_user)):
    query = {}
    
    # Filter based on role
    if current_user["role"] == "customer":
        query["customer_id"] = str(current_user["_id"])
    elif current_user["role"] == "technician":
        query["technician_id"] = str(current_user["_id"])
    # Admin sees all bookings
    
    bookings = await bookings_collection.find(query).sort("created_at", -1).to_list(1000)
    
    return [
        BookingResponse(
            id=str(booking["_id"]),
            **{k: v for k, v in booking.items() if k != "_id"}
        )
        for booking in bookings
    ]

@api_router.get("/bookings/{booking_id}", response_model=BookingResponse)
async def get_booking(booking_id: str, current_user = Depends(get_current_user)):
    booking = await bookings_collection.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check access
    if current_user["role"] == "customer" and booking["customer_id"] != str(current_user["_id"]):
        raise HTTPException(status_code=403, detail="Access denied")
    elif current_user["role"] == "technician" and booking["technician_id"] != str(current_user["_id"]):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return BookingResponse(
        id=str(booking["_id"]),
        **{k: v for k, v in booking.items() if k != "_id"}
    )

@api_router.patch("/bookings/{booking_id}", response_model=BookingResponse)
async def update_booking(booking_id: str, update_data: BookingUpdate, current_user = Depends(get_current_user)):
    booking = await bookings_collection.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Build update dict
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    
    # Handle technician assignment
    if "technician_id" in update_dict and update_dict["technician_id"]:
        technician = await users_collection.find_one({"_id": ObjectId(update_dict["technician_id"])})
        if technician:
            update_dict["technician_name"] = technician["name"]
            if booking["status"] == "pending":
                update_dict["status"] = "assigned"
    
    update_dict["updated_at"] = datetime.utcnow()
    
    await bookings_collection.update_one(
        {"_id": ObjectId(booking_id)},
        {"$set": update_dict}
    )
    
    updated_booking = await bookings_collection.find_one({"_id": ObjectId(booking_id)})
    
    return BookingResponse(
        id=str(updated_booking["_id"]),
        **{k: v for k, v in updated_booking.items() if k != "_id"}
    )

# ============ TECHNICIAN ENDPOINTS ============

@api_router.get("/technicians", response_model=List[UserResponse])
async def get_technicians(current_user = Depends(get_current_user)):
    # Only admin can see technicians
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    technicians = await users_collection.find({"role": "technician"}).to_list(1000)
    
    return [
        UserResponse(
            id=str(tech["_id"]),
            name=tech["name"],
            email=tech["email"],
            phone=tech["phone"],
            role=tech["role"],
            created_at=tech["created_at"]
        )
        for tech in technicians
    ]

# ============ REVIEW ENDPOINTS ============

@api_router.post("/reviews", response_model=ReviewResponse)
async def create_review(review_data: ReviewCreate, current_user = Depends(get_current_user)):
    # Get booking
    booking = await bookings_collection.find_one({"_id": ObjectId(review_data.booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check if customer owns booking
    if booking["customer_id"] != str(current_user["_id"]):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if booking is completed
    if booking["status"] != "completed":
        raise HTTPException(status_code=400, detail="Booking not completed yet")
    
    # Check if review already exists
    existing_review = await reviews_collection.find_one({"booking_id": review_data.booking_id})
    if existing_review:
        raise HTTPException(status_code=400, detail="Review already exists for this booking")
    
    review_dict = {
        "booking_id": review_data.booking_id,
        "customer_id": str(current_user["_id"]),
        "customer_name": current_user["name"],
        "technician_id": booking["technician_id"],
        "technician_name": booking["technician_name"],
        "service_name": booking["service_name"],
        "rating": review_data.rating,
        "comment": review_data.comment,
        "created_at": datetime.utcnow()
    }
    
    result = await reviews_collection.insert_one(review_dict)
    review_dict["_id"] = result.inserted_id
    
    return ReviewResponse(
        id=str(review_dict["_id"]),
        **{k: v for k, v in review_dict.items() if k != "_id"}
    )

@api_router.get("/reviews", response_model=List[ReviewResponse])
async def get_reviews():
    reviews = await reviews_collection.find().sort("created_at", -1).to_list(1000)
    
    return [
        ReviewResponse(
            id=str(review["_id"]),
            **{k: v for k, v in review.items() if k != "_id"}
        )
        for review in reviews
    ]

@api_router.get("/reviews/technician/{technician_id}", response_model=List[ReviewResponse])
async def get_technician_reviews(technician_id: str):
    reviews = await reviews_collection.find({"technician_id": technician_id}).sort("created_at", -1).to_list(1000)
    
    return [
        ReviewResponse(
            id=str(review["_id"]),
            **{k: v for k, v in review.items() if k != "_id"}
        )
        for review in reviews
    ]

# ============ STATS ENDPOINTS ============

@api_router.get("/stats/dashboard")
async def get_dashboard_stats(current_user = Depends(get_current_user)):
    if current_user["role"] == "admin":
        total_bookings = await bookings_collection.count_documents({})
        pending_bookings = await bookings_collection.count_documents({"status": "pending"})
        completed_bookings = await bookings_collection.count_documents({"status": "completed"})
        total_customers = await users_collection.count_documents({"role": "customer"})
        total_technicians = await users_collection.count_documents({"role": "technician"})
        
        return {
            "total_bookings": total_bookings,
            "pending_bookings": pending_bookings,
            "completed_bookings": completed_bookings,
            "total_customers": total_customers,
            "total_technicians": total_technicians
        }
    elif current_user["role"] == "technician":
        my_bookings = await bookings_collection.count_documents({"technician_id": str(current_user["_id"])})
        pending = await bookings_collection.count_documents({"technician_id": str(current_user["_id"]), "status": "assigned"})
        in_progress = await bookings_collection.count_documents({"technician_id": str(current_user["_id"]), "status": "in_progress"})
        completed = await bookings_collection.count_documents({"technician_id": str(current_user["_id"]), "status": "completed"})
        
        return {
            "total_jobs": my_bookings,
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed
        }
    else:  # customer
        my_bookings = await bookings_collection.count_documents({"customer_id": str(current_user["_id"])})
        pending = await bookings_collection.count_documents({"customer_id": str(current_user["_id"]), "status": {"$in": ["pending", "assigned"]}})
        in_progress = await bookings_collection.count_documents({"customer_id": str(current_user["_id"]), "status": "in_progress"})
        completed = await bookings_collection.count_documents({"customer_id": str(current_user["_id"]), "status": "completed"})
        
        return {
            "total_bookings": my_bookings,
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed
        }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
