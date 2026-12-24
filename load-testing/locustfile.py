"""Locust load test for Mini Shop.

Normal load : locust -f locustfile.py --host http://<MINIKUBE_IP>:30080 -u 10 -r 2
Heavy load  : locust -f locustfile.py --host http://<MINIKUBE_IP>:30080 -u 200 -r 10
Step load   : STEP_LOAD=1 locust -f locustfile.py --host http://<MINIKUBE_IP>:30080
"""
import os

from locust import HttpUser, LoadTestShape, between, task


class ShopUser(HttpUser):
    wait_time = between(0.5, 2)

    @task(3)
    def home(self):
        self.client.get("/")

    @task(1)
    def orders(self):
        self.client.get("/orders")

    @task(4)
    def compute(self):
        self.client.get("/compute?n=20000", name="/compute")


if os.getenv("STEP_LOAD"):
    class StepLoadShape(LoadTestShape):
        """Increase users gradually: 10 -> 50 -> 100 -> 200, 2 minutes per step."""
        steps = [(120, 10), (240, 50), (360, 100), (480, 200)]

        def tick(self):
            run_time = self.get_run_time()
            for limit, users in self.steps:
                if run_time < limit:
                    return users, 10
            return None
