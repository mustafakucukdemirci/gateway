import requests
import json
import sessionManager as ss
import time
from threading import Thread
import datetime


session = ss.session()


class Pipeline:
    __instance = None
    initialized = False

    def __new__(cls, **args):
        if not isinstance(Pipeline.__instance, cls):
            Pipeline.__instance = object.__new__(cls)
        return Pipeline.__instance

    def __init__(self):
        if self.initialized:
            return
        self.messages = []
        self.states = []
        self.initialized = True
        Thread(target=self.__message_handler, args=()).start()

    def addMessage(self, msg):
        topic = list(msg[0].keys())[0]
        values = list(msg[0].values())[0]
        self.messages.append([
            {"ts": str(1000 * int((datetime.datetime.now()).timestamp())), topic: values},
            msg[1]
        ])

    def addState(self, msg):
        topic = list(msg[0].keys())[0]
        values = list(msg[0].values())[0]
        self.states.append([
            {"ts": datetime.datetime.now().timestamp(), topic: values},
            msg[1]
        ])
        print("State added.")

    def __message_handler(self):
        while True and not ss.kill_session_updater_thread:
            time.sleep(1)
            if self.messages:
                try:
                    res = self.upload_telemetry(self.messages[0][0], self.messages[0][1])
                    if res:
                        self.messages.remove(self.messages[0])
                except Exception as e:
                    print("Error:", e)
                    continue
            if self.states:
                res = None
                try:
                    res = self.update_attributes(self.states[0][0], self.states[0][1])
                    if res:
                        self.states.remove(self.states[0])
                except Exception as e:
                    print("Cannot update attributes.", res)
                    continue

    def upload_telemetry(self, data, device_id):
        result = requests.post(
            f"http://{ss.url}/api/plugins/telemetry/DEVICE/{device_id}/timeseries/ANY?scope=ANY",
            json=data,
            headers=ss.session().headers
        )
        if result.status_code != 200:
            session.create_session()
            session.get_ids()
            return False
        return True

    def update_attributes(self, data, device_id):
        result = requests.post(
            f"http://{ss.url}/api/plugins/telemetry/{device_id}/SHARED_SCOPE",
            json=data,
            headers=ss.session().headers
        )
        if result.status_code != 200:
            session.create_session()
            session.get_ids()
            return False
        return True


Pipe = Pipeline()


def upload_telemetry(data, device_id):
    Pipe.addMessage([data, device_id])


def update_attributes(data, device_id):
    Pipe.addState([data, device_id])


def read_attributes(data):
    headers = {'accept': 'application/json'}
    params = {'sharedKeys': data}
    try:
        response = requests.get(
            f'http://{ss.url}/api/v1/{ss.device_access_token}/attributes',
            params=params,
            headers=ss.session().headers
        )
        return response.text
    except Exception as e:
        return None
