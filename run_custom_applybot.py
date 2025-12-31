import argparse
import requests
import time
import sys

BASE_URL = "http://localhost:8000/v1"

def run_custom_application(job_url, resume_url, email=None):
    """
    Submits a task to /applybot/run for a specific ApplyBox config.
    """
    print(f"🚀 Triggering Custom ApplyBot Run...")
    print(f"📄 Job URL: {job_url}")
    print(f"📄 Resume URL: {resume_url}")
    
    payload = {
        "applybot_application_id": f"manual_run_{int(time.time())}",
        "user_id": "manual_user",
        "job_url": job_url,
        "candidate_profile": {
            "first_name": "Test",
            "last_name": "Candidate",
            "email": email or "test@example.com",
            "phone": "+15550199",
            "address": "123 Tech Lane",
            "city": "San Francisco",
            "resume_url": resume_url,
            "education": [{"school": "University of AI"}],
            "custom_attributes": {}
        },
        "assets": {
            "resume_url": resume_url
        },
        "webhook_callback_url": "https://webhook.site/test"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/applybot/run", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            task_id = data.get("task_id")
            print(f"✅ Success! Task Created: {task_id}")
            print(f"🔗 Monitor here: http://localhost:8080/tasks/{task_id}")
            
            # Poll
            print("⏳ Polling for status (Ctrl+C to stop polling)...")
            headers = {"x-api-key": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjQ5MTE3ODQyMzMsInN1YiI6Im9fNDc3MzQ3MTA0ODc2MDIyNDE0In0.CQzQWhPWHkuO1Z2hpF8tGtyEXd_W3EwoCUQE6Np8XaY"}
            
            while True:
                time.sleep(5)
                try:
                    r = requests.get(f"{BASE_URL}/runs/{task_id}", headers=headers)
                    if r.status_code == 200:
                        status = r.json().get("status")
                        print(f"   Status: {status}")
                        if status in ["completed", "failed", "terminated"]:
                             print(f"🏁 Finished: {status}")
                             if status == 'failed':
                                 print(f"Reason: {r.json().get('failure_reason')}")
                             break
                except Exception as e:
                    print(f"Polling error: {e}")
                    
        else:
            print(f"❌ Failed to create task: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run ApplyBot E2E on a specific URL")
    parser.add_argument("job_url", help="URL of the job posting")
    parser.add_argument("resume_url", help="URL of the resume PDF")
    parser.add_argument("--email", help="Candidate Email", default="test@example.com")
    
    args = parser.parse_args()
    
    run_custom_application(args.job_url, args.resume_url, args.email)
