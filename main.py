# -*- coding: utf-8 -*-

import os

abspath = os.path.abspath(__file__)
dname = os.path.dirname(abspath)
os.chdir(dname)

from flask import Flask, request
import models
import json
import base64
import canias_api
import datetime

app = Flask(__name__)
kapatilacak_is_emirleri = []

GATEWAY_HOST = os.environ.get("GATEWAY_HOST", "0.0.0.0")
GATEWAY_PORT = int(os.environ.get("GATEWAY_PORT", 5001))


class MessageStates:
    DELIVERED = "delivered"
    QUEUED = "queued"
    FAILED = "failed"


def message_deliver_to_canias():
    """
    Calls Canias API to record stops and work order confirmations.
    TODO: implement full delivery logic
    """
    return MessageStates.DELIVERED


@app.route("/")
def mainpage():
    return "hello world"


@app.route("/getTimestamp")
def timepage():
    return str((datetime.datetime.now()).timestamp())


@app.route("/enter_stop", methods=['POST'])
def process_stops():
    try:
        request.form["stop"]
        print("Valid stop received, processing...")
        if message_deliver_to_canias() == MessageStates.DELIVERED:
            return "Successfully delivered"
        else:
            return "Delivery problem, message may be queued"
    except:
        return "Invalid stop message"


@app.route("/sicaklik_verisi", methods=['POST', 'GET'])
def process_temps():
    print(request.get_data())
    if request.method == "GET":
        return "ok"
    try:
        print(request.form["bogaz_sicakligi"])
        print(request.form["kazan"])
        print(request.form["bogaz"])
    except:
        return "Invalid message"


@app.route("/is_emri_temizle", methods=['GET'])
def is_emri_temizle():
    global kapatilacak_is_emirleri
    kapatilacak_is_emirleri = []
    return "work orders cleared"


@app.route("/is_emirlerini_onayla", methods=['GET'])
def is_emirleri_onayla():
    return "approving work orders..."


@app.route("/is_emri_kapat", methods=['POST', 'GET'])
def process_work_orders():
    data = json.loads(str(request.get_data())[2:-1])["timeseries"][0]["values"]["workorders_approve"]
    canias_api.is_emri_kapat(data)
    return ""


if __name__ == '__main__':
    print("Starting gateway...")
    models.run()
    print(f"Running on {GATEWAY_HOST}:{GATEWAY_PORT}")
    app.run(host=GATEWAY_HOST, port=GATEWAY_PORT)
    models.kill_threads = True
    print("Gateway stopped.")
