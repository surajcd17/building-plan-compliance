"""
Locust Benchmark Script (D6).
Simulates requests to test p95 latency and worker concurrency limits.
Usage: locust -f tests/locustfile.py --headless -u 10 -r 2 --run-time 30s --host http://localhost:8000
"""
import time
from locust import HttpUser, task, between


class ProposalLoadTestUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task
    def submit_and_poll_proposal(self):
        payload = {
            "applicant_name": "Benchmark Tester",
            "jurisdiction": "BBMP",
            "zone": "residential_main",
            "plot_area_sqm": 180.0,
            "plot_frontage_m": 12.0,
            "abutting_road_width_m": 7.5,
            "proposed_height_m": 11.0,
            "proposed_floors": 3,
            "total_builtup_area_sqm": 240.0,
            "ground_coverage_sqm": 100.0,
            "proposed_setback_front_m": 2.5,
            "proposed_setback_rear_m": 1.5,
            "proposed_setback_left_m": 1.2,
            "proposed_setback_right_m": 1.2,
            "free_text_notes": "Standard residential load test submission"
        }

        resp = self.client.post("/api/v1/proposals", json=payload)
        if resp.status_code != 202:
            return

        poll_endpoint = resp.json().get("poll_endpoint")

        for _ in range(30):
            status_resp = self.client.get(poll_endpoint)
            if status_resp.status_code == 200:
                body = status_resp.json()
                if body.get("status") in ["COMPLETED", "FAILED"]:
                    break
            time.sleep(0.5)
