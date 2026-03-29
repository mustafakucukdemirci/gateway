import os
from collections.abc import Mapping
from zeep import Client
from zeep.transports import Transport
from zeep.cache import SqliteCache
import zeep
import json
import base64
import requests
import time

session_id = 0
security_key = 0

CANIAS_WSDL_URL    = os.environ.get("CANIAS_WSDL_URL",    "http://YOUR_CANIAS_SERVER:8080/CaniasWS-v2/services/CaniasWebService?WSDL")
CANIAS_CLIENT_ID   = os.environ.get("CANIAS_CLIENT_ID",   "00")
CANIAS_CLIENT_TYPE = os.environ.get("CANIAS_CLIENT_TYPE", "T")
CANIAS_APP_NAME    = os.environ.get("CANIAS_APP_NAME",    "CANIAS")
CANIAS_DB_NAME     = os.environ.get("CANIAS_DB_NAME",     "YOUR_DB")
CANIAS_DB_SERVER   = os.environ.get("CANIAS_DB_SERVER",   "YOUR_DB_SERVER:PORT")
CANIAS_USERNAME    = os.environ.get("CANIAS_USERNAME",    "YOUR_USER")
CANIAS_PASSWORD    = os.environ.get("CANIAS_PASSWORD",    "YOUR_PASSWORD")

session = requests.Session()
session.verify = False  # Disable SSL verification — use a proper certificate in production
transport = Transport(cache=SqliteCache())

client = Client(wsdl=CANIAS_WSDL_URL, transport=transport)


def web_servis_baglantisi():
    input_dict = zeep.helpers.serialize_object(
        client.service.login(
            CANIAS_CLIENT_ID, CANIAS_CLIENT_TYPE, CANIAS_APP_NAME,
            CANIAS_DB_NAME, CANIAS_DB_SERVER,
            CANIAS_USERNAME, CANIAS_PASSWORD,
            '', '', '', ''
        )
    )

    output_dict = json.loads(json.dumps(input_dict))
    print(output_dict)
    session_id    = output_dict['SessionId']
    security_key  = output_dict['SecurityKey']
    print("Session ID:", session_id)
    print("Security key:", security_key)
    print("Web service connection established successfully.")
    return session_id, security_key


def web_servis_baglanti_sonlandir(session_id):
    return client.service.logout(session_id)


def is_emri_kapat(is_emirleri):
    session_id, security_key = web_servis_baglantisi()
    print("SESSION ID:", session_id)
    for wo in is_emirleri:
        wo = """<?xml version="1.0" encoding="UTF-8"?>""" + wo
        encoded = str(base64.b64encode(bytes(wo, "utf-8")))[2:-1]
        text = f'<PARAMETERS><PARAM>01</PARAM><PARAM>{encoded}</PARAM><PARAM>UTF-8</PARAM></PARAMETERS>'
        print(text)
        result = client.service.callService(session_id, security_key, 'prdConfirm', text, 0, 0, '', 1)
        print("Result:", result)
        time.sleep(5)

    print(web_servis_baglanti_sonlandir(session_id), "Web service connection closed successfully.")


if __name__ == "__main__":
    # Example work order confirmation payload — replace with real values
    test_data = ["""<root>
	<potype>P2</potype>
	<prdorder>YOUR_ORDER_NUMBER</prdorder>
	<confirmation>YOUR_CONFIRMATION_NUMBER</confirmation>
	<material>YOUR_MATERIAL_CODE</material>
	<workcenter>YOUR_WORKCENTER</workcenter>
	<outputqlt>1</outputqlt>
	<setup>0</setup>
	<machine>7</machine>
	<labour>0</labour>
	<confirmdate>DD.MM.YYYY</confirmdate>
	<workstart>DD.MM.YYYY  HH:MM</workstart>
	<workend>DD.MM.YYYY  HH:MM</workend>
	<shiftnumber>1</shiftnumber>
	<personelnum>YOUR_PERSONNEL_CODE</personelnum>
	<failure>
		<row>
			<failurecode>YOUR_FAILURE_CODE</failurecode>
			<breakdownstart>DD.MM.YYYY HH:MM:SS</breakdownstart>
			<breakdownend>DD.MM.YYYY HH:MM:SS</breakdownend>
			<failuretime>5</failuretime>
		</row>
	</failure>
	<scraps>
		<row>
			<scrapkey>YOUR_SCRAP_KEY</scrapkey>
			<scrap>0</scrap>
		</row>
	</scraps>
    </root>"""]
    print("----------------------")
    web_servis_baglantisi()
    print(test_data)
    web_servis_baglanti_sonlandir(session_id)
