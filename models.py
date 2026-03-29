import os
import psycopg2
import time
import telemetri
from threading import Thread
import json
import queries
import base64
import datetime
import network_functions
import sys
import traceback


kill_threads = False

DB_HOST     = os.environ.get("DB_HOST",     "YOUR_DB_HOST")
DB_NAME     = os.environ.get("DB_NAME",     "YOUR_DB_NAME")
DB_USER     = os.environ.get("DB_USER",     "YOUR_DB_USER")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "YOUR_DB_PASSWORD")

# Map station codes to their ThingsBoard device ID and access token.
# Format: "station_name": ["device_uuid", "access_token"]
# Replace with your actual ThingsBoard device IDs and tokens.
station_codes = {
    "station01": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_01"],
    "station02": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_02"],
    "station03": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_03"],
    "station04": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_04"],
    "station05": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_05"],
    "station06": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_06"],
    "station07": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_07"],
    "station08": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_08"],
    "station09": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_09"],
    "station10": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_10"],
    "station11": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_11"],
    "station12": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_12"],
    "station13": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_13"],
    "station14": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_14"],
    "station15": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_15"],
    "station16": ["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "YOUR_ACCESS_TOKEN_16"],
}

TBL_OPERATIONS  = queries.TBL_OPERATIONS
TBL_ORDERS      = queries.TBL_ORDERS
TBL_MAT_BASIC   = queries.TBL_MAT_BASIC
TBL_STOP_CODES  = "stop_codes"
COMPANY_CODE    = queries.COMPANY_CODE


class workorder:
    def __init__(self):
        self.isim             = ""
        self.IE               = ""
        self.aisi             = ""
        self.stokkod          = ""
        self.urunaciklama     = ""
        self.parcasalkimsayisi = ""
        self.kalipadno        = ""
        self.presbaskisayisi  = ""
        self.ismerkezi        = ""
        self.operasyon        = ""
        self.operasyontanim   = ""
        self.onayno           = ""
        self.hazirliksure     = ""
        self.birimuretimsuresi = ""
        self.toplamuretimsuresi = ""
        self.malzemenum       = ""
        self.araclar          = ""
        self.kalipsira        = ""
        self.kalipsayi        = ""
        self.mumagirlik       = ""
        self.fire             = ""
        self.kazan            = ""
        self.bogaz            = ""
        self.mumileri         = ""
        self.mumgeri          = ""
        self.kalipsoguma      = ""
        self.potcikma         = ""
        self.potbekleme       = ""
        self.potinme          = ""
        self.kalipyolu        = ""
        self.urunyolu         = ""
        self.hedef            = ""
        self.miktar           = ""
        self.termin           = ""
        self.urun_resmi       = ""
        self.kalip_resmi      = ""

    def turnIntoDictionary(self):
        return {
            "name":                self.isim,
            "work_order":          self.IE,
            "material_grade":      self.aisi,
            "stock_code":          self.stokkod,
            "product_description": self.urunaciklama,
            "cluster_qty":         self.parcasalkimsayisi,
            "mold_no":             self.kalipadno,
            "press_shot_count":    self.presbaskisayisi,
            "work_center":         self.ismerkezi,
            "confirmation_no":     self.onayno,
            "operation":           self.operasyon,
            "operation_desc":      self.operasyontanim,
            "setup_time":          self.hazirliksure,
            "unit_production_time": self.birimuretimsuresi,
            "total_production_time": self.toplamuretimsuresi,
            "material_no":         self.malzemenum,
            "tools":               self.araclar,
            "mold_row":            self.kalipsira,
            "mold_qty":            self.kalipsayi,
            "scrap":               self.fire,
            "throat_temp_set":     self.bogaz,
            "boiler_set":          self.kazan,
            "wax_forward_set":     self.mumileri,
            "wax_backward_set":    self.mumgeri,
            "mold_cooling_set":    self.kalipsoguma,
            "pot_exit_set":        self.potcikma,
            "pot_wait_set":        self.potbekleme,
            "pot_descent_set":     self.potinme,
            "deadline":            self.termin,
            "target":              self.hedef,
            "confirmed_qty":       self.miktar,
            "product_image":       self.urun_resmi,
            "mold_image":          self.kalip_resmi,
        }


class work_order_tracker:
    def __init__(self):
        self.__tester_var = 0
        Thread(target=self.__handler__, args=()).start()

    def __handler__(self):
        self.__stopsflag = False
        while not kill_threads:
            try:
                self.connect_database()
            except Exception as e:
                print("Database connection failed. Retrying in 15 seconds.", e)
                time.sleep(15)
                continue
            try:
                self.__queries()
            except Exception as e:
                print("Error while running queries:", e, e.args)
                print(traceback.format_exc())
            finally:
                self.__close_connection()
                counter = 0
                while counter < 10 and not kill_threads:
                    time.sleep(1)
                    counter += 1
        print("Gateway stopped.")

    def connect_database(self):
        self.connection = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        self.cursor = self.connection.cursor()

    def __queries(self):
        if not self.__stopsflag:
            self.update_stop_list()
        stations = {}
        self.workorderlist: list(workorder) = []
        try:
            self.cursor.execute(f"""
                WITH material_info AS (
                    SELECT o.material, i.workcenter
                    FROM {TBL_OPERATIONS} i
                    JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                    WHERE i.company = '{COMPANY_CODE}'
                    AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                    AND o.status2 = '1'
                    AND o.status9 = '0'
                    AND o.company = '{COMPANY_CODE}'
                    AND o.isdelete = '0'
                    ORDER BY i.createdat DESC
                )
                SELECT
                    mb.workcenter,
                    imb.company,
                    imb.wax_temperature,
                    imb.wax_time,
                    imb.cast_number
                FROM {TBL_MAT_BASIC} imb
                JOIN (SELECT material, workcenter FROM material_info) mb ON imb.material = mb.material
                WHERE imb.company = '{COMPANY_CODE}';
            """)
        except psycopg2.OperationalError as e:
            print("Database query error:", e)

        rows = self.cursor.fetchall()
        for row in rows:
            if row[0] not in stations.keys() and "station" in row[0].lower():
                stations[row[0]] = {"bogaz": row[2], "mumileri": row[3], "__cast_number": row[4]}

        if len(rows) < 1:
            self.send_data_to_gateway()
            return

        baslangic = time.time()
        for station in stations.keys():
            if station.lower() not in station_codes.keys():
                continue
            res = queries.getAraclar(station, self)
            if res is None:
                print(station, "Could not retrieve tool info. Skipping to next station.")
                continue
            stations[station]["araclar"] = res

            rows = queries.isemirlerinicek(station, self)
            print("Station:", station, "Work order count:", len(rows))
            sys.stdout.flush()
            kalipresmi = None

            for row in rows:
                subworkorder = workorder()
                subworkorder.IE             = str(row[0])
                subworkorder.stokkod        = str(row[1])
                _stkd = row[1]
                if subworkorder.stokkod[0:2] == "MAT_PREFIX_B":
                    subworkorder.stokkod = "MAT_PREFIX_A" + subworkorder.stokkod[2:]
                subworkorder.IE             += "-" + str(row[2])
                subworkorder.operasyontanim = str(row[3])
                subworkorder.hedef          = str(round(row[4]))
                subworkorder.onayno         = str(row[6])
                subworkorder.miktar         = str(round(row[7]))
                subworkorder.operasyon      = str(row[8])
                subworkorder.ismerkezi      = str(row[9])
                subworkorder.hazirliksure   = str(round(row[10])) + str(row[13])
                subworkorder.birimuretimsuresi  = str(round(row[11])) + str(row[14])
                subworkorder.toplamuretimsuresi = str(round(row[12])) + str(row[15])
                subworkorder.termin         = str(row[17])
                subworkorder.malzemenum     = str(row[19])
                subworkorder.aisi           = str(row[20])
                subworkorder.kalipadno      = str(row[21])
                subworkorder.kalipsira      = str(row[22])
                subworkorder.kalipsayi      = str(row[23])
                subworkorder.bogaz          = str(stations[station]["bogaz"])
                subworkorder.mumileri       = str(stations[station]["mumileri"])
                subworkorder.kazan          = 85
                subworkorder.mumgeri        = 0.8
                subworkorder.kalipsoguma    = 20
                subworkorder.potbekleme     = 2
                subworkorder.potcikma       = 1
                subworkorder.potinme        = 1
                subworkorder.presbaskisayisi    = str(round(row[30]))
                subworkorder.araclar            = stations[station]["araclar"]
                subworkorder.parcasalkimsayisi  = str(round(row[30]) * int(subworkorder.kalipsayi))

                self.workorderlist.append(subworkorder)

                name_rows = queries.getisim(station, self, _stkd)
                for name_row in name_rows:
                    subworkorder.urunaciklama = subworkorder.operasyontanim
                    subworkorder.isim         = name_row[0]

                if kalipresmi is None:
                    b64_format = queries.getkalipresmi(station, self)
                    kalipresmi = b64_format

                subworkorder.kalip_resmi = b64_format

            rows = queries.sunucudanurunresminicek(station, self)
            paths = rows.copy()

            for row in paths:
                malzeme_num = row[1]
                for wos in self.workorderlist:
                    if kill_threads:
                        break
                    if wos.malzemenum == malzeme_num:
                        name = str(row[2])[-2:] + str(row[1]) + str(row[3])
                        b64_format = network_functions.get_base64_of_file(row[0], name)
                        wos.urun_resmi = b64_format

            print(wos.stokkod, end="  ")
            sys.stdout.flush()

            self.send_data_to_gateway(self.workorderlist, station)
            print()

        print("--------------- TOTAL DURATION -----------------")
        print(time.time() - baslangic)
        self.cursor.close()

    def send_data_to_gateway(self, workorderlist, station_name):
        print("Station name:", station_name)
        if not workorderlist:
            telemetri.update_attributes(
                {"workorders": "No open work orders"},
                station_codes[station_name.lower()][0]
            )
            return

        telemetri.update_attributes(
            {"workorders": [i.turnIntoDictionary() for i in workorderlist]},
            station_codes[station_name.lower()][0]
        )
        while self.workorderlist:
            self.workorderlist.pop()

    def update_stop_list(self):
        try:
            self.cursor.execute(f"SELECT * FROM {TBL_STOP_CODES}")
        except psycopg2.OperationalError as e:
            print("Database query error:", e)

        codes = [(i[3], i[6]) for i in self.cursor.fetchall()]
        self.__send_stops_into_telemetry(codes)

    def __send_stops_into_telemetry(self, codes):
        for key, value in station_codes.items():
            try:
                telemetri.update_attributes({"stops": codes}, value[0])
            except Exception as e:
                print("Error updating stops:", e)
        self.__stopsflag = True

    def __close_connection(self):
        self.connection.close()


def run():
    def __subrun():
        work_order_tracker()
    Thread(target=__subrun, args=(), daemon=True).start()


if __name__ == "__main__":
    run()
