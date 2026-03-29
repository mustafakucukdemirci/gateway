import os
import requests
import json
import time
from threading import Thread

kill_session_updater_thread = False

TB_USERNAME = os.environ.get("TB_USERNAME", "your_email@example.com")
TB_PASSWORD = os.environ.get("TB_PASSWORD", "YOUR_PASSWORD")
url         = os.environ.get("TB_URL",      "YOUR_THINGSBOARD_HOST:8080")

plsusername = TB_USERNAME
plspassword = TB_PASSWORD


class session:
    __instance = None
    initialized = False

    def __new__(cls, **args):
        if not isinstance(session.__instance, cls):
            session.__instance = object.__new__(cls)
        return session.__instance

    def __init__(self):
        if not session.initialized:
            print("Session initialized.")
            self.session_active = False
            session.initialized = True
            Thread(target=self.login, args=()).start()

    def login(self):
        while True and not kill_session_updater_thread:
            if self.create_session():
                self.get_ids()
                self.session_active = True
                break
            else:
                print("Trying to connect...")
                time.sleep(1)
                return

    def create_session(self):
        _session = requests.Session()
        headers = {'accept': 'application/json'}
        json_data = {'username': plsusername, 'password': plspassword}
        try:
            response = _session.post(
                f'http://{url}/api/auth/login',
                headers=headers,
                json=json_data,
                timeout=3
            )
        except requests.exceptions.ConnectionError:
            return False
        except requests.exceptions.ReadTimeout:
            return False

        jwtToken = json.loads(response.text)["token"]
        self.session   = _session
        self.jwtToken  = jwtToken
        return True

    def get_ids(self):
        auth_code = f'Bearer {self.jwtToken}'
        print("Headers created.")
        self.headers = {
            'accept': 'application/json',
            'Content-Type': 'application/json',
            'X-Authorization': auth_code
        }

        __response = requests.get(
            f"http://{url}/api/deviceProfileInfo/default",
            headers=self.headers
        )
        __response = json.loads(__response.text)

        self.default_device_profile_id = __response["id"]["id"]
        self.default_tenant_id         = __response["tenantId"]["id"]
