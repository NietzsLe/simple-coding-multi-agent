"""
Manual API testing guide for Phase 0d endpoints.

Run these commands after starting the API server:
  python -m src.main:app
  # Server runs on http://localhost:8000

Then test each endpoint group below.
"""

import json
import time

# ============================================================================
# Configuration
# ============================================================================

API_BASE = "http://localhost:8000"
API_PREFIX = f"{API_BASE}/api/v1"
PROJECT_ID = None
SESSION_ID = None
JOB_ID = None

# Example data
TEST_PROJECT_NAME = "test-coding-agent"
TEST_PROJECT_PATH = "C:\\Users\\nietz\\code\\test-project"  # Change to your test path
TEST_MESSAGE = "Please refactor the authentication module"
TEST_CONTEXT = {"focus": "security", "language": "python"}


# ============================================================================
# Helper Functions
# ============================================================================

def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def print_result(status, response_json):
    """Print API response in formatted JSON."""
    print(json.dumps(response_json, indent=2))


def print_error(step, error):
    """Print error message."""
    print(f"❌ {step}: {error}")


def print_success(step, msg=""):
    """Print success message."""
    msg_suffix = f" — {msg}" if msg else ""
    print(f"✅ {step}{msg_suffix}")


# ============================================================================
# Test Suite: Projects
# ============================================================================

def test_projects():
    """Test project management endpoints."""
    print_section("TEST SUITE: PROJECTS")
    
    import requests
    
    global PROJECT_ID
    
    # 1. Register Project
    print("1. Register Project")
    try:
        response = requests.post(
            f"{API_PREFIX}/projects/register",
            headers={"Content-Type": "application/json"},
            json={
                "project_name": TEST_PROJECT_NAME,
                "local_root_path": TEST_PROJECT_PATH,
                "git_remote_optional": "https://github.com/example/test-project.git",
                "default_branch": "main",
                "workspace_profile": "Standard",
                "sync_policy": "LocalFirst",
                "quality_check_profile": "Enforcing",
            }
        )
        result = response.json()
        PROJECT_ID = result.get("project_id")
        print_result(response.status_code, result)
        
        if response.status_code == 201:
            print_success("Register Project", f"ID: {PROJECT_ID}")
        else:
            print_error("Register Project", f"Status {response.status_code}")
    except Exception as e:
        print_error("Register Project", str(e))
        return
    
    # 2. List Projects
    print("\n2. List Projects (skip=0, limit=10)")
    try:
        response = requests.get(
            f"{API_PREFIX}/projects",
            params={"skip": 0, "limit": 10}
        )
        result = response.json()
        print_result(response.status_code, result)
        print_success("List Projects", f"Found {len(result)} projects")
    except Exception as e:
        print_error("List Projects", str(e))
    
    # 3. Get Project
    if PROJECT_ID:
        print(f"\n3. Get Project ({PROJECT_ID})")
        try:
            response = requests.get(f"{API_PREFIX}/projects/{PROJECT_ID}")
            result = response.json()
            print_result(response.status_code, result)
            
            if response.status_code == 200:
                print_success("Get Project", result.get("project_name"))
            else:
                print_error("Get Project", f"Status {response.status_code}")
        except Exception as e:
            print_error("Get Project", str(e))


# ============================================================================
# Test Suite: Sessions & Chat
# ============================================================================

def test_sessions_and_chat():
    """Test session and job creation via chat."""
    print_section("TEST SUITE: SESSIONS & CHAT")
    
    import requests
    
    global PROJECT_ID, SESSION_ID, JOB_ID
    
    if not PROJECT_ID:
        print_error("Sessions & Chat", "PROJECT_ID not set. Run test_projects() first.")
        return
    
    # Note: In this test suite, we'll manually create a session first
    # In production, sessions are created implicitly by the first chat message
    
    print("Pre-setup: Manually create session in DB first (for this test)")
    print(f"Expected: Session with messages will be created by chat message")
    
    # 1. Send Chat Message (creates session if needed)
    print("\n1. Send Chat Message (creates Job)")
    try:
        # First, we need to create a session manually or the endpoint would create it
        # For now, let's assume a session exists with ID SES_<uuid>
        # You'll need to create this manually or via DB insert
        
        # This is a placeholder; in real usage, you'd get SESSION_ID from somewhere
        print("⚠️  Note: This test requires a session to already exist.")
        print("   Create one manually in DB or via a separate session creation endpoint.")
        
    except Exception as e:
        print_error("Send Chat Message", str(e))
    
    # 2. List Sessions (per project)
    print("\n2. List Sessions for Project")
    try:
        response = requests.get(
            f"{API_PREFIX}/projects/{PROJECT_ID}/sessions",
            params={"skip": 0, "limit": 10}
        )
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 200 and len(result) > 0:
            SESSION_ID = result[0].get("session_id")
            print_success("List Sessions", f"Found {len(result)}, using first: {SESSION_ID}")
        else:
            print_success("List Sessions", "No sessions yet (expected if first run)")
    except Exception as e:
        print_error("List Sessions", str(e))


# ============================================================================
# Test Suite: Jobs
# ============================================================================

def test_jobs():
    """Test job endpoints."""
    print_section("TEST SUITE: JOBS")
    
    import requests
    
    global PROJECT_ID, JOB_ID
    
    if not PROJECT_ID:
        print_error("Jobs", "PROJECT_ID not set. Run test_projects() first.")
        return
    
    # 1. List Jobs per Project
    print("1. List Jobs for Project")
    try:
        response = requests.get(
            f"{API_PREFIX}/projects/{PROJECT_ID}/jobs",
            params={"skip": 0, "limit": 10}
        )
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 200 and len(result) > 0:
            JOB_ID = result[0].get("job_id")
            print_success("List Jobs", f"Found {len(result)}, using first: {JOB_ID}")
        else:
            print_success("List Jobs", "No jobs yet (expected if first run)")
    except Exception as e:
        print_error("List Jobs", str(e))


# ============================================================================
# Test Suite: Health Check
# ============================================================================

def test_health():
    """Test health check endpoint."""
    print_section("TEST SUITE: HEALTH CHECK")
    
    import requests
    
    print("Health Check Endpoint")
    try:
        response = requests.get(f"{API_BASE}/healthz")
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 200:
            print_success("Health Check", "All services OK")
        else:
            print_error("Health Check", f"Status {response.status_code}")
    except Exception as e:
        print_error("Health Check", str(e))


# ============================================================================
# Test Suite: Error Cases
# ============================================================================

def test_error_cases():
    """Test error handling."""
    print_section("TEST SUITE: ERROR CASES")
    
    import requests
    
    # 1. Invalid project ID format
    print("1. Get project with invalid ID format")
    try:
        response = requests.get(f"{API_PREFIX}/projects/INVALID")
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 400:
            print_success("Invalid ID Format", "Correctly rejected")
        else:
            print_error("Invalid ID Format", f"Expected 400, got {response.status_code}")
    except Exception as e:
        print_error("Invalid ID Format", str(e))
    
    # 2. Non-existent project
    print("\n2. Get non-existent project")
    try:
        response = requests.get(f"{API_PREFIX}/projects/PRJ_00000000-0000-0000-0000-000000000000")
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 404:
            print_success("Non-existent Project", "Correctly returned 404")
        else:
            print_error("Non-existent Project", f"Expected 404, got {response.status_code}")
    except Exception as e:
        print_error("Non-existent Project", str(e))
    
    # 3. Invalid path
    print("\n3. Register project with non-existent path")
    try:
        response = requests.post(
            f"{API_PREFIX}/projects/register",
            headers={"Content-Type": "application/json"},
            json={
                "project_name": "bad-path-test",
                "local_root_path": "C:\\nonexistent\\path\\that\\does\\not\\exist",
                "git_remote_optional": None,
                "default_branch": "main",
                "workspace_profile": "Standard",
                "sync_policy": "LocalFirst",
                "quality_check_profile": "Enforcing",
            }
        )
        result = response.json()
        print_result(response.status_code, result)
        
        if response.status_code == 400:
            print_success("Invalid Path", "Correctly rejected")
        else:
            print_error("Invalid Path", f"Expected 400, got {response.status_code}")
    except Exception as e:
        print_error("Invalid Path", str(e))


# ============================================================================
# Main Test Runner
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  PHASE 0d — API Test Suite")
    print("="*60)
    print(f"\nAPI Base: {API_BASE}")
    print(f"Test Project: {TEST_PROJECT_NAME}")
    print(f"Test Path: {TEST_PROJECT_PATH}")
    
    # Run test suites
    test_health()
    time.sleep(1)
    
    test_projects()
    time.sleep(1)
    
    test_sessions_and_chat()
    time.sleep(1)
    
    test_jobs()
    time.sleep(1)
    
    test_error_cases()
    
    print_section("TEST SUMMARY")
    print(f"Project ID: {PROJECT_ID}")
    print(f"Session ID: {SESSION_ID}")
    print(f"Job ID: {JOB_ID}")
    print("\n✅ Test suite complete!")
    print(f"\nNext steps:")
    print(f"1. View API docs: http://localhost:8000/docs")
    print(f"2. Check logs for correlation ID tracing")
    print(f"3. Query database to verify data persistence")
