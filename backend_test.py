#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for AskFix.In Home Appliances Service App
Tests all authentication, service, booking, technician, review, and stats APIs
"""

import requests
import json
import base64
from datetime import datetime
import sys

# Backend URL from environment
BACKEND_URL = "https://home-fix-app-5.preview.emergentagent.com/api"

class APITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.session = requests.Session()
        self.admin_token = None
        self.customer_token = None
        self.technician_token = None
        self.test_results = []
        self.service_id = None
        self.booking_id = None
        self.technician_id = None
        
    def log_result(self, test_name, success, message, response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "response_data": response_data
        })
        
    def make_request(self, method, endpoint, data=None, headers=None, token=None):
        """Make HTTP request with proper error handling"""
        url = f"{self.base_url}{endpoint}"
        
        # Set up headers
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)
        if token:
            req_headers["Authorization"] = f"Bearer {token}"
            
        try:
            if method.upper() == "GET":
                response = self.session.get(url, headers=req_headers, timeout=30)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, headers=req_headers, timeout=30)
            elif method.upper() == "PATCH":
                response = self.session.patch(url, json=data, headers=req_headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            return None
            
    def test_auth_register_customer(self):
        """Test customer registration"""
        data = {
            "name": "John Customer",
            "email": "john.customer@askfix.in",
            "phone": "+1234567890",
            "password": "customer123",
            "role": "customer"
        }
        
        response = self.make_request("POST", "/auth/register", data)
        
        if response and response.status_code == 200:
            result = response.json()
            if "access_token" in result and "user" in result:
                self.customer_token = result["access_token"]
                self.log_result("Customer Registration", True, f"Customer registered successfully: {result['user']['name']}")
                return True
            else:
                self.log_result("Customer Registration", False, "Missing token or user in response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Customer Registration", False, f"Registration failed: {error_msg}")
        return False
        
    def test_auth_register_technician(self):
        """Test technician registration"""
        data = {
            "name": "Mike Technician",
            "email": "mike.tech@askfix.in", 
            "phone": "+1234567891",
            "password": "tech123",
            "role": "technician"
        }
        
        response = self.make_request("POST", "/auth/register", data)
        
        if response and response.status_code == 200:
            result = response.json()
            if "access_token" in result and "user" in result:
                self.technician_token = result["access_token"]
                self.technician_id = result["user"]["id"]
                self.log_result("Technician Registration", True, f"Technician registered successfully: {result['user']['name']}")
                return True
            else:
                self.log_result("Technician Registration", False, "Missing token or user in response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Technician Registration", False, f"Registration failed: {error_msg}")
        return False
        
    def test_auth_login_admin(self):
        """Test admin login with seeded credentials"""
        data = {
            "email": "admin@askfix.in",
            "password": "admin123"
        }
        
        response = self.make_request("POST", "/auth/login", data)
        
        if response and response.status_code == 200:
            result = response.json()
            if "access_token" in result and result["user"]["role"] == "admin":
                self.admin_token = result["access_token"]
                self.log_result("Admin Login", True, f"Admin logged in successfully: {result['user']['name']}")
                return True
            else:
                self.log_result("Admin Login", False, "Invalid response structure or role")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Admin Login", False, f"Login failed: {error_msg}")
        return False
        
    def test_auth_invalid_login(self):
        """Test login with invalid credentials"""
        data = {
            "email": "invalid@test.com",
            "password": "wrongpassword"
        }
        
        response = self.make_request("POST", "/auth/login", data)
        
        if response and response.status_code == 401:
            self.log_result("Invalid Login Test", True, "Correctly rejected invalid credentials")
            return True
        else:
            self.log_result("Invalid Login Test", False, f"Expected 401, got {response.status_code if response else 'No response'}")
        return False
        
    def test_auth_me_endpoint(self):
        """Test /auth/me endpoint with valid token"""
        if not self.customer_token:
            self.log_result("Auth Me Endpoint", False, "No customer token available")
            return False
            
        response = self.make_request("GET", "/auth/me", token=self.customer_token)
        
        if response and response.status_code == 200:
            result = response.json()
            if "id" in result and "email" in result and "role" in result:
                self.log_result("Auth Me Endpoint", True, f"User info retrieved: {result['name']} ({result['role']})")
                return True
            else:
                self.log_result("Auth Me Endpoint", False, "Missing required fields in response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Auth Me Endpoint", False, f"Request failed: {error_msg}")
        return False
        
    def test_services_list(self):
        """Test GET /services - should return 8 seeded services"""
        response = self.make_request("GET", "/services")
        
        if response and response.status_code == 200:
            services = response.json()
            if isinstance(services, list) and len(services) >= 1:
                # Store first service ID for booking tests
                self.service_id = services[0]["id"]
                self.log_result("Services List", True, f"Retrieved {len(services)} services")
                return True
            else:
                self.log_result("Services List", False, f"Expected list with services, got {type(services)} with {len(services) if isinstance(services, list) else 0} items")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Services List", False, f"Request failed: {error_msg}")
        return False
        
    def test_service_detail(self):
        """Test GET /services/{id}"""
        if not self.service_id:
            self.log_result("Service Detail", False, "No service ID available")
            return False
            
        response = self.make_request("GET", f"/services/{self.service_id}")
        
        if response and response.status_code == 200:
            service = response.json()
            if "id" in service and "name" in service and "category" in service:
                self.log_result("Service Detail", True, f"Service details retrieved: {service['name']}")
                return True
            else:
                self.log_result("Service Detail", False, "Missing required fields in service response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Service Detail", False, f"Request failed: {error_msg}")
        return False
        
    def test_booking_create(self):
        """Test POST /bookings with photo upload"""
        if not self.customer_token or not self.service_id:
            self.log_result("Booking Creation", False, "Missing customer token or service ID")
            return False
            
        # Create sample base64 image data
        sample_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        
        data = {
            "service_id": self.service_id,
            "appliance_brand": "Samsung",
            "appliance_model": "RF28R7351SG",
            "issue_description": "Refrigerator not cooling properly, making strange noises",
            "issue_photos": [sample_image],
            "preferred_date": "2024-01-15",
            "preferred_time": "10:00 AM",
            "address": "123 Main Street, Apartment 4B",
            "city": "New York",
            "pincode": "10001",
            "payment_method": "cod"
        }
        
        response = self.make_request("POST", "/bookings", data, token=self.customer_token)
        
        if response and response.status_code == 200:
            booking = response.json()
            if "id" in booking and "status" in booking:
                self.booking_id = booking["id"]
                self.log_result("Booking Creation", True, f"Booking created successfully: {booking['id']} (Status: {booking['status']})")
                return True
            else:
                self.log_result("Booking Creation", False, "Missing required fields in booking response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Booking Creation", False, f"Request failed: {error_msg}")
        return False
        
    def test_bookings_list_customer(self):
        """Test GET /bookings as customer"""
        if not self.customer_token:
            self.log_result("Customer Bookings List", False, "No customer token available")
            return False
            
        response = self.make_request("GET", "/bookings", token=self.customer_token)
        
        if response and response.status_code == 200:
            bookings = response.json()
            if isinstance(bookings, list):
                self.log_result("Customer Bookings List", True, f"Retrieved {len(bookings)} bookings for customer")
                return True
            else:
                self.log_result("Customer Bookings List", False, f"Expected list, got {type(bookings)}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Customer Bookings List", False, f"Request failed: {error_msg}")
        return False
        
    def test_booking_detail(self):
        """Test GET /bookings/{id}"""
        if not self.customer_token or not self.booking_id:
            self.log_result("Booking Detail", False, "Missing customer token or booking ID")
            return False
            
        response = self.make_request("GET", f"/bookings/{self.booking_id}", token=self.customer_token)
        
        if response and response.status_code == 200:
            booking = response.json()
            if "id" in booking and "status" in booking:
                self.log_result("Booking Detail", True, f"Booking details retrieved: {booking['id']}")
                return True
            else:
                self.log_result("Booking Detail", False, "Missing required fields in booking response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Booking Detail", False, f"Request failed: {error_msg}")
        return False
        
    def test_technicians_list_admin(self):
        """Test GET /technicians as admin"""
        if not self.admin_token:
            self.log_result("Technicians List (Admin)", False, "No admin token available")
            return False
            
        response = self.make_request("GET", "/technicians", token=self.admin_token)
        
        if response and response.status_code == 200:
            technicians = response.json()
            if isinstance(technicians, list):
                self.log_result("Technicians List (Admin)", True, f"Retrieved {len(technicians)} technicians")
                return True
            else:
                self.log_result("Technicians List (Admin)", False, f"Expected list, got {type(technicians)}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Technicians List (Admin)", False, f"Request failed: {error_msg}")
        return False
        
    def test_booking_assign_technician(self):
        """Test PATCH /bookings/{id} - assign technician"""
        if not self.admin_token or not self.booking_id or not self.technician_id:
            self.log_result("Booking Assign Technician", False, "Missing admin token, booking ID, or technician ID")
            return False
            
        data = {
            "technician_id": self.technician_id,
            "scheduled_date": "2024-01-15",
            "scheduled_time": "10:00 AM"
        }
        
        response = self.make_request("PATCH", f"/bookings/{self.booking_id}", data, token=self.admin_token)
        
        if response and response.status_code == 200:
            booking = response.json()
            if booking.get("technician_id") == self.technician_id and booking.get("status") == "assigned":
                self.log_result("Booking Assign Technician", True, f"Technician assigned successfully, status: {booking['status']}")
                return True
            else:
                self.log_result("Booking Assign Technician", False, f"Assignment failed - technician_id: {booking.get('technician_id')}, status: {booking.get('status')}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Booking Assign Technician", False, f"Request failed: {error_msg}")
        return False
        
    def test_booking_update_status_technician(self):
        """Test PATCH /bookings/{id} - update status as technician"""
        if not self.technician_token or not self.booking_id:
            self.log_result("Booking Update Status (Technician)", False, "Missing technician token or booking ID")
            return False
            
        # First update to in_progress
        data = {"status": "in_progress"}
        response = self.make_request("PATCH", f"/bookings/{self.booking_id}", data, token=self.technician_token)
        
        if response and response.status_code == 200:
            booking = response.json()
            if booking.get("status") == "in_progress":
                # Then update to completed
                data = {
                    "status": "completed",
                    "completion_notes": "Refrigerator repaired successfully. Replaced faulty compressor.",
                    "final_amount": 250.0
                }
                response = self.make_request("PATCH", f"/bookings/{self.booking_id}", data, token=self.technician_token)
                
                if response and response.status_code == 200:
                    booking = response.json()
                    if booking.get("status") == "completed":
                        self.log_result("Booking Update Status (Technician)", True, f"Booking completed successfully: {booking['status']}")
                        return True
                    else:
                        self.log_result("Booking Update Status (Technician)", False, f"Failed to complete booking, status: {booking.get('status')}")
                else:
                    error_msg = response.json().get("detail", "Unknown error") if response else "No response"
                    self.log_result("Booking Update Status (Technician)", False, f"Completion update failed: {error_msg}")
            else:
                self.log_result("Booking Update Status (Technician)", False, f"Failed to set in_progress, status: {booking.get('status')}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Booking Update Status (Technician)", False, f"In-progress update failed: {error_msg}")
        return False
        
    def test_review_create(self):
        """Test POST /reviews"""
        if not self.customer_token or not self.booking_id:
            self.log_result("Review Creation", False, "Missing customer token or booking ID")
            return False
            
        data = {
            "booking_id": self.booking_id,
            "rating": 5,
            "comment": "Excellent service! The technician was professional and fixed the issue quickly."
        }
        
        response = self.make_request("POST", "/reviews", data, token=self.customer_token)
        
        if response and response.status_code == 200:
            review = response.json()
            if "id" in review and "rating" in review:
                self.log_result("Review Creation", True, f"Review created successfully: {review['rating']} stars")
                return True
            else:
                self.log_result("Review Creation", False, "Missing required fields in review response")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Review Creation", False, f"Request failed: {error_msg}")
        return False
        
    def test_reviews_list(self):
        """Test GET /reviews"""
        response = self.make_request("GET", "/reviews")
        
        if response and response.status_code == 200:
            reviews = response.json()
            if isinstance(reviews, list):
                self.log_result("Reviews List", True, f"Retrieved {len(reviews)} reviews")
                return True
            else:
                self.log_result("Reviews List", False, f"Expected list, got {type(reviews)}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Reviews List", False, f"Request failed: {error_msg}")
        return False
        
    def test_technician_reviews(self):
        """Test GET /reviews/technician/{id}"""
        if not self.technician_id:
            self.log_result("Technician Reviews", False, "No technician ID available")
            return False
            
        response = self.make_request("GET", f"/reviews/technician/{self.technician_id}")
        
        if response and response.status_code == 200:
            reviews = response.json()
            if isinstance(reviews, list):
                self.log_result("Technician Reviews", True, f"Retrieved {len(reviews)} reviews for technician")
                return True
            else:
                self.log_result("Technician Reviews", False, f"Expected list, got {type(reviews)}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Technician Reviews", False, f"Request failed: {error_msg}")
        return False
        
    def test_dashboard_stats_admin(self):
        """Test GET /stats/dashboard as admin"""
        if not self.admin_token:
            self.log_result("Dashboard Stats (Admin)", False, "No admin token available")
            return False
            
        response = self.make_request("GET", "/stats/dashboard", token=self.admin_token)
        
        if response and response.status_code == 200:
            stats = response.json()
            expected_fields = ["total_bookings", "pending_bookings", "completed_bookings", "total_customers", "total_technicians"]
            if all(field in stats for field in expected_fields):
                self.log_result("Dashboard Stats (Admin)", True, f"Admin stats retrieved: {stats}")
                return True
            else:
                missing = [f for f in expected_fields if f not in stats]
                self.log_result("Dashboard Stats (Admin)", False, f"Missing fields: {missing}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Dashboard Stats (Admin)", False, f"Request failed: {error_msg}")
        return False
        
    def test_dashboard_stats_customer(self):
        """Test GET /stats/dashboard as customer"""
        if not self.customer_token:
            self.log_result("Dashboard Stats (Customer)", False, "No customer token available")
            return False
            
        response = self.make_request("GET", "/stats/dashboard", token=self.customer_token)
        
        if response and response.status_code == 200:
            stats = response.json()
            expected_fields = ["total_bookings", "pending", "in_progress", "completed"]
            if all(field in stats for field in expected_fields):
                self.log_result("Dashboard Stats (Customer)", True, f"Customer stats retrieved: {stats}")
                return True
            else:
                missing = [f for f in expected_fields if f not in stats]
                self.log_result("Dashboard Stats (Customer)", False, f"Missing fields: {missing}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Dashboard Stats (Customer)", False, f"Request failed: {error_msg}")
        return False
        
    def test_dashboard_stats_technician(self):
        """Test GET /stats/dashboard as technician"""
        if not self.technician_token:
            self.log_result("Dashboard Stats (Technician)", False, "No technician token available")
            return False
            
        response = self.make_request("GET", "/stats/dashboard", token=self.technician_token)
        
        if response and response.status_code == 200:
            stats = response.json()
            expected_fields = ["total_jobs", "pending", "in_progress", "completed"]
            if all(field in stats for field in expected_fields):
                self.log_result("Dashboard Stats (Technician)", True, f"Technician stats retrieved: {stats}")
                return True
            else:
                missing = [f for f in expected_fields if f not in stats]
                self.log_result("Dashboard Stats (Technician)", False, f"Missing fields: {missing}")
        else:
            error_msg = response.json().get("detail", "Unknown error") if response else "No response"
            self.log_result("Dashboard Stats (Technician)", False, f"Request failed: {error_msg}")
        return False
        
    def run_all_tests(self):
        """Run all API tests in sequence"""
        print(f"🚀 Starting comprehensive backend API testing for AskFix.In")
        print(f"Backend URL: {self.base_url}")
        print("=" * 80)
        
        # Authentication Tests
        print("\n📝 AUTHENTICATION TESTS")
        print("-" * 40)
        self.test_auth_register_customer()
        self.test_auth_register_technician()
        self.test_auth_login_admin()
        self.test_auth_invalid_login()
        self.test_auth_me_endpoint()
        
        # Service Tests
        print("\n🔧 SERVICE MANAGEMENT TESTS")
        print("-" * 40)
        self.test_services_list()
        self.test_service_detail()
        
        # Booking Tests
        print("\n📅 BOOKING MANAGEMENT TESTS")
        print("-" * 40)
        self.test_booking_create()
        self.test_bookings_list_customer()
        self.test_booking_detail()
        
        # Technician Tests
        print("\n👨‍🔧 TECHNICIAN MANAGEMENT TESTS")
        print("-" * 40)
        self.test_technicians_list_admin()
        self.test_booking_assign_technician()
        self.test_booking_update_status_technician()
        
        # Review Tests
        print("\n⭐ REVIEW SYSTEM TESTS")
        print("-" * 40)
        self.test_review_create()
        self.test_reviews_list()
        self.test_technician_reviews()
        
        # Stats Tests
        print("\n📊 DASHBOARD STATS TESTS")
        print("-" * 40)
        self.test_dashboard_stats_admin()
        self.test_dashboard_stats_customer()
        self.test_dashboard_stats_technician()
        
        # Summary
        print("\n" + "=" * 80)
        print("📋 TEST SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        if total - passed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  • {result['test']}: {result['message']}")
        
        return passed == total

if __name__ == "__main__":
    tester = APITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)