import psycopg2
import network_functions

# Table name constants — set these to match your ERP database schema
TBL_OPERATIONS  = "prod_operations"   # production operations table
TBL_ORDERS      = "prod_orders"       # production orders table
TBL_MAT_BASIC   = "mat_basic"         # material master data table
TBL_MAT_TEXT    = "mat_text"          # material descriptions table
TBL_MAT_PICTURE = "mat_pictures"      # material images table
TBL_BAS_CONFIG  = "bas_config"        # base configuration / image path table

COMPANY_CODE = "01"


def getAraclar(station_code, self):
    try:
        self.cursor.execute(f"""
            WITH TempCTE AS (
                SELECT o.material
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 10
            ),
            TMPKALIP AS (
                SELECT cast_number
                FROM {TBL_MAT_BASIC}
                WHERE material IN (SELECT material FROM TempCTE)
                LIMIT 1
            ),
            SONDORT AS (
                SELECT RIGHT(cast_number, 4) AS last_four_chars
                FROM TMPKALIP
                LIMIT 1
            ),
            MOLD_INFO AS (
                SELECT *
                FROM {TBL_MAT_BASIC}
                WHERE company = '{COMPANY_CODE}'
                  AND material LIKE 'MOLD.%'
                  AND material LIKE '%' || (SELECT last_four_chars FROM SONDORT)
            )
            SELECT material FROM MOLD_INFO WHERE company = '{COMPANY_CODE}';
        """)
    except psycopg2.OperationalError as e:
        print("Database query error:", e)

    rows = self.cursor.fetchall()
    row = rows.copy()
    try:
        row[0][0]
    except IndexError:
        return None
    return row[0][0]


def isemirlerinicek(station_code, self):
    try:
        self.cursor.execute(f"""
            WITH material_info AS (
                SELECT o.material
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.status9 = '0'
                AND o.company = '{COMPANY_CODE}'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            work_order_operations AS (
                SELECT i.*
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.status9 = '0'
                AND o.company = '{COMPANY_CODE}'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            joined_work_orders AS (
                SELECT potype,
                       REPLACE(material, 'MAT_PREFIX_A.', 'MAT_PREFIX_B.') AS new_material,
                       prdorder, stext, basequan, qunit, confirmation, output,
                       operation, workcenter,
                       act1val, act2val, act3val,
                       a1unit, a2unit, a3unit,
                       targetstart, targetend
                FROM work_order_operations
            ),
            joined_material AS (
                SELECT company, material, material_type, cast_number,
                       cast_qty_per_cluster, cast_total_number,
                       wax_temperature, wax_time, wax_time_max,
                       wax_cold_temp, wax_cold_temp_max, wax_air_pressure
                FROM {TBL_MAT_BASIC}
                WHERE material IN (SELECT material FROM material_info)
                  AND company = '{COMPANY_CODE}'
            )
            SELECT joined_work_orders.*, joined_material.*,
                   COALESCE(joined_work_orders.basequan / NULLIF(joined_material.cast_total_number, 0), 0) AS press_shot_count
            FROM joined_work_orders
            JOIN joined_material ON joined_work_orders.new_material = joined_material.material;
        """)
    except psycopg2.OperationalError as e:
        print("Database query error:", e)

    rows = self.cursor.fetchall()
    return rows.copy()


def getisim(station_code, self, material_code):
    try:
        self.cursor.execute(f"""
            WITH material_info AS (
                SELECT o.material
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            work_order_operations AS (
                SELECT i.*
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.status9 = '0'
                AND o.company = '{COMPANY_CODE}'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            joined_work_orders AS (
                SELECT potype,
                       REPLACE(material, 'MAT_PREFIX_A.', 'MAT_PREFIX_B.') AS new_material,
                       prdorder, stext, basequan, qunit, confirmation, output,
                       operation, workcenter,
                       act1val, act2val, act3val,
                       a1unit, a2unit, a3unit,
                       targetstart, targetend
                FROM work_order_operations
            )
            SELECT stext FROM {TBL_MAT_TEXT}
            WHERE company = '{COMPANY_CODE}' AND material = '{material_code}'
            LIMIT 1;
        """)
    except psycopg2.OperationalError as e:
        print("Database query error:", e)

    rows = self.cursor.fetchall()
    return rows.copy()


def getkalipresmi(station_code, self):
    try:
        self.cursor.execute(f"""
            WITH TempCTE AS (
                SELECT o.material
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            TMPKALIP AS (
                SELECT cast_number
                FROM {TBL_MAT_BASIC}
                WHERE material IN (SELECT material FROM TempCTE)
                  AND company = '{COMPANY_CODE}'
                  AND isdelete = '0'
            ),
            SONDORT AS (
                SELECT RIGHT(cast_number, 4) AS last_four_chars
                FROM TMPKALIP
                LIMIT 1
            ),
            MOLD_INFO AS (
                SELECT *
                FROM {TBL_MAT_BASIC}
                WHERE company = '{COMPANY_CODE}'
                  AND material LIKE 'MOLD.%'
                  AND material LIKE '%' || (SELECT last_four_chars FROM SONDORT)
            ),
            MOLD_PICTURES AS (
                SELECT {TBL_MAT_PICTURE}.*
                FROM MOLD_INFO
                INNER JOIN {TBL_MAT_PICTURE} ON MOLD_INFO.material = {TBL_MAT_PICTURE}.material
            ),
            mat_for_bas AS (
                SELECT material, mat_type FROM MOLD_INFO WHERE company = '{COMPANY_CODE}'
            ),
            bas_path AS (
                SELECT image_path, mat_type
                FROM {TBL_BAS_CONFIG}
                WHERE company = '{COMPANY_CODE}'
                  AND mat_type IN (SELECT mat_type FROM mat_for_bas)
            ),
            mold_path AS (
                SELECT bas_path.image_path, mat_for_bas.material, mat_for_bas.mat_type
                FROM bas_path
                JOIN mat_for_bas ON bas_path.mat_type = mat_for_bas.mat_type
            )
            SELECT mold_path.*, {TBL_MAT_PICTURE}.item_no
            FROM mold_path
            INNER JOIN {TBL_MAT_PICTURE}
                ON {TBL_MAT_PICTURE}.material = mold_path.material
               AND {TBL_MAT_PICTURE}.isdefault = '1';
        """)
    except psycopg2.OperationalError as e:
        print("Database query error:", e)

    rows = self.cursor.fetchall()
    paths = rows.copy()
    row = paths[0]
    name = str(row[1]) + str(row[3])
    b64_format = network_functions.get_base64_of_file(row[0], name)
    return b64_format


def sunucudanurunresminicek(station_code, self):
    try:
        self.cursor.execute(f"""
            WITH material_info AS (
                SELECT o.material
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            work_order_operations AS (
                SELECT i.*
                FROM {TBL_OPERATIONS} i
                JOIN {TBL_ORDERS} o ON i.prdorder = o.prdorder
                WHERE i.workcenter = '{station_code}'
                AND i.company = '{COMPANY_CODE}'
                AND ((i.STATUS4 = '1' AND i.STATUS3 = '0') OR (i.STATUS4 = '0' AND i.STATUS3 = '0'))
                AND o.status2 = '1'
                AND o.status9 = '0'
                AND o.company = '{COMPANY_CODE}'
                AND o.isdelete = '0'
                ORDER BY i.createdat DESC
                LIMIT 24
            ),
            joined_work_orders AS (
                SELECT potype,
                       REPLACE(material, 'MAT_PREFIX_A.', 'MAT_PREFIX_B.') AS new_material,
                       prdorder, stext, basequan, qunit, confirmation, output,
                       operation, workcenter,
                       act1val, act2val, act3val,
                       a1unit, a2unit, a3unit,
                       targetstart, targetend
                FROM work_order_operations
            ),
            joined_material AS (
                SELECT company, mat_type, material, material_type, cast_number,
                       cast_qty_per_cluster, cast_total_number,
                       wax_temperature, wax_time, wax_time_max,
                       wax_cold_temp, wax_cold_temp_max, wax_air_pressure
                FROM {TBL_MAT_BASIC}
                WHERE material IN (SELECT material FROM material_info)
                  AND company = '{COMPANY_CODE}'
            ),
            final_table AS (
                SELECT joined_work_orders.*, joined_material.*
                FROM joined_work_orders
                JOIN joined_material ON joined_work_orders.new_material = joined_material.material
            ),
            mat_for_bas AS (
                SELECT material, mat_type FROM final_table WHERE company = '{COMPANY_CODE}'
            ),
            bas_path_mat AS (
                SELECT image_path, mat_type
                FROM {TBL_BAS_CONFIG}
                WHERE company = '{COMPANY_CODE}'
                  AND mat_type IN (SELECT mat_type FROM mat_for_bas)
            ),
            mat_path AS (
                SELECT bas_path_mat.image_path, mat_for_bas.material, mat_for_bas.mat_type
                FROM bas_path_mat
                JOIN mat_for_bas ON bas_path_mat.mat_type = mat_for_bas.mat_type
            )
            SELECT mat_path.*, {TBL_MAT_PICTURE}.item_no
            FROM mat_path
            INNER JOIN {TBL_MAT_PICTURE}
                ON {TBL_MAT_PICTURE}.material = mat_path.material
               AND {TBL_MAT_PICTURE}.isdefault = '1'
               AND {TBL_MAT_PICTURE}.company = '{COMPANY_CODE}';
        """)
    except psycopg2.OperationalError as e:
        print("Database query error:", e)

    rows = self.cursor.fetchall()
    return rows
