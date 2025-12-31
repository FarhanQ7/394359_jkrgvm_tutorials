import requests
import json
import time

BASE_URL = "http://localhost:8000/v1"

def test_applybot_contract():
    print("🚀 Triggering ApplyBot Run...")
    
# Sample ApplyBox data provided for testing
SAMPLE_APPLYBOX_DATA = """37	28018344	"Senior Software Engineer - Java"	"Indiana - Indianapolis"	true	"2025-09-15T05:07:01Z"	"Veeva Systems is a mission-driven organization and pioneer in industry cloud, helping life sciences companies bring therapies to patients faster. As one of the fastest-growing SaaS companies in history, we surpassed $2B in revenue in our last fiscal year with extensive growth potential ahead.<br/>At the heart of Veeva are our values: Do the Right Thing, Customer Success, Employee Success, and Speed. We're not just any public company – we made history in 2021 by becoming a <a href=""https://medium.com/@peter.gassner/public-benefit-corporation-pbc-486e1e9508a6"">public benefit corporation</a> (PBC), legally bound to balancing the interests of customers, employees, society, and investors.<br/>As a <a href=""https://medium.com/@peter.gassner/work-anywhere-is-about-trusting-and-empowering-employees-ef1beba56590"">Work Anywhere</a> company, we support your flexibility to work from home or in the office, so you can thrive in your ideal environment.<br/>Join us in <a href=""https://www.youtube.com/watch?v=TaPSP8cCSKY&amp;ab_channel=Forbes"">transforming the life sciences industry</a>, committed to making a positive impact on its customers, employees, and communities.<br/><b>The Role</b><br/><span>We are looking for multiple Senior Software Engineers that are eager to build in a fast-paced, startup environment inside a stable, profitable company. Our teams are solving complex problems that impact the speed and effectiveness of the life sciences industry. In this role, you’ll jump right in, develop in rapid sprints, and find quickly that we don’t believe in throwaway technology. You build it - we ship it.</span><span> </span><span>You have extensive experience in Java applications and the latest open source technologies. Ideal candidates have worked in enterprise software development or for a high-growth technology company.</span><span> </span><span>Veeva is the leader in cloud-based software for the global Life Sciences industry. Our platform and applications allow customers to operate more efficiently and safely in order to bring life-saving diagnostics, treatments, and medicines to market faster than any time in history. This industry along with our vertical-specific software is in a period of unprecedented growth over the next five years, and we’re looking for mission-driven software development problem-solvers, thinkers, and doers to keep up with growth.</span>
<h3>What You'll Do</h3>
<ul>
<li>Rapidly build new applications</li><li>Collaborate with Product Management and Development team members on technical design and problem solving to come up with compelling solutions to problems</li><li>Own all aspects of implementation for features from design to development, deployment to production, and support and maintenance</li><li>Quickly break down complex problems into potential solutions, accounting for knowns and unknowns, in order to get to solid resolutions faster</li><li>Passion to mentor and guide engineers at all levels</li><li>Define, evangelize, and mentor on best practices and coding standards</li><li>Extensive experience in code reviews for engineers of all levels</li></ul>
<h3>Requirements</h3>
<ul>
<li>5+ years of software development  experience</li><li>Extensive experience developing enterprise SaaS cloud applications</li><li>Proven track record of building high-volume products at scale</li><li>Hands-on development experience with current open source tools and technologies (Java, Spring, MyqSQL, Hibernate, Maven, Git, Jenkins, AspectJ, Messaging, Solr, and Lucene), AWS Components (S3, RDS, EC2, EKS, MSK, and more) and Containers (Docker, K8s)</li><li>Drive and flexibility to roll up your sleeves and work hard (and have fun) in a fast-moving startup environment</li><li>We are looking for strong mentors with a proven record of making your team better</li><li>Applicants must have the unrestricted right to work in the United States. Veeva will not provide sponsorship at this time</li></ul>
<h3>Learn More</h3>
<ul>
<li><a href=""https://bit.ly/2xk79Gc"" rel=""noopener noreferrer"">Engineer Perspective: 3 Reasons to Consider Veeva</a></li><li><a href=""https://www.veeva.com/boston/"" rel=""noopener noreferrer"">Meet the Veeva Boston Team</a></li></ul>
<h3>Perks &amp; Benefits</h3>
<ul>
<li>Medical, dental, vision, and basic life insurance</li><li>Flexible PTO and company paid holidays</li><li>Retirement programs</li><li>1% charitable giving program</li></ul>
<h3>Compensation</h3>
<ul>
<li>Base pay: $110,000 - $270,000</li><li>The salary range listed here has been provided to comply with local regulations and represents a potential base salary range for this role. Please note that actual salaries may vary within the range above or below, depending on experience and location. We look at compensation for each individual and base our offer on your unique qualifications, experience, and expected contributions. This position may also be eligible for other types of compensation in addition to base salary, such as variable bonus and/or stock bonus. </li></ul><span>#LI-Remote</span><br/>Veeva’s headquarters is located in the San Francisco Bay Area with offices in more than 15 countries around the world.<br/>Veeva is an equal opportunity employer. All qualified applicants will receive consideration for employment without regard to race, color, sex, sexual orientation, gender identity or expression, religion, national origin or ancestry, age, disability, marital status, pregnancy, protected veteran status, protected genetic information, political affiliation, or any other characteristics protected by local laws, regulations, or ordinances. If you need assistance or accommodation due to a disability or special need when applying for a role or in our recruitment process, please contact us at <a href=""mailto:talent_accommodations@veeva.com"">talent_accommodations@veeva.com</a>."	"https://jobs.lever.co/veeva/b3dda1a0-45dc-4725-a504-80bd4a9fdba6"			"110000"	"270000"	"USD"	532	"Veeva Systems"	"https://applybotresumes.nyc3.digitaloceanspaces.com/all_resumes/New_PDFs/1_28018344/20251229_080655_d3bd3f1e/converted.pdf"	"self"	"in_progress"	"queued"		"https://applybotresumes.nyc3.digitaloceanspaces.com/all_resumes/New_PDFs/1_28018344/20251229_080655_d3bd3f1e/converted.pdf"	"queued"				"2025-12-06 02:50:45.812199+00"	1"""

def parse_applybox_row(row_string):
    """
    Parses a single row of ApplyBox data (tab-separated) and returns
    a dictionary with relevant extracted fields.
    """
    import csv
    import io
    
    reader = csv.reader(io.StringIO(row_string), delimiter="\t", quotechar='"')
    parsed = next(reader)
    
    # Based on inspection:
    # Index 7 matches the Job URL
    # Index 14 matches the Resume URL
    
    return {
        "job_url": parsed[7],
        "resume_url": parsed[15]
    }

def test_applybot_contract():
    from credential_logger import CredentialLogger
    print("🚀 Triggering ApplyBot Run with Example Data...")
    
    # Parse the example data
    parsed_data = parse_applybox_row(SAMPLE_APPLYBOX_DATA)
    job_url = parsed_data["job_url"]
    resume_url = parsed_data["resume_url"]
    
    # Generate and log credentials
    email = "farhan@example.com"
    password = CredentialLogger.generate_password()
    CredentialLogger.log_credentials(email, password, job_url)

    print(f"📄 Extracted Job URL: {job_url}")
    print(f"📄 Extracted Resume URL: {resume_url}")
    
    payload = {
        "applybot_application_id": "app_test_veeva_1",
        "user_id": "user_123",
        "job_url": job_url,
        "candidate_profile": {
            "first_name": "Farhan",
            "last_name": "Qureshi",
            "email": email,
            "phone": "+15550199",
            "address": "123 Tech Lane",
            "city": "San Francisco",
            "resume_url": resume_url,
            "education": [{"school": "University of AI"}],
            "custom_attributes": {
                "account_password": password
            }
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
            
            # Poll for completion
            print("⏳ Waiting for task completion (polling every 10s)...")
            max_retries = 180  # 30 minutes
            headers = {"x-api-key": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjQ5MTE3ODQyMzMsInN1YiI6Im9fNDc3MzQ3MTA0ODc2MDIyNDE0In0.CQzQWhPWHkuO1Z2hpF8tGtyEXd_W3EwoCUQE6Np8XaY"}
            
            for _ in range(max_retries):
                time.sleep(10)
                try:
                    task_resp = requests.get(f"{BASE_URL}/runs/{task_id}", headers=headers)
                    if task_resp.status_code == 200:
                        task_data = task_resp.json()
                        status = task_data.get("status")
                        print(f"   Status: {status}")
                        if status in ["completed", "failed", "terminated"]:
                            print(f"🏁 Task finished with status: {status}")
                            if status == "failed":
                                print(f"❌ Failure reason: {task_data.get('failure_reason')}")
                            # attempt to save recording or artifacts if possible (optional)
                            return task_id
                except Exception as poll_e:
                    print(f"⚠️ Polling error: {poll_e}")
            
            print("❌ Timeout waiting for task completion.")
            return task_id
        else:
            print(f"❌ Failed: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return None

if __name__ == "__main__":
    test_applybot_contract()
