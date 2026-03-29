# IoT Gateway — ERP to ThingsBoard Bridge

A lightweight Flask-based gateway that continuously reads production work orders from an ERP (Canias) PostgreSQL database and pushes them as device attributes to a [ThingsBoard](https://thingsboard.io/) IoT platform. It also handles work order confirmations back to the ERP via a SOAP web service and serves mold/product images from an SMB file server.

---

## Architecture Overview

```
┌─────────────────┐        ┌──────────────────┐        ┌─────────────────┐
│   ERP Database  │◄──────►│   Gateway (Flask) │───────►│  ThingsBoard    │
│   (PostgreSQL)  │        │                  │        │  (IoT Platform) │
└─────────────────┘        │  - Background    │        └─────────────────┘
                           │    polling thread│
┌─────────────────┐        │  - REST API      │
│  SMB File Server│◄──────►│  - Image fetch   │
│  (Mold/Product  │        │  - Telemetry     │
│   Images)       │        │    pipeline      │
└─────────────────┘        └──────────────────┘
         ▲                          │
         │                          ▼
┌─────────────────┐        ┌──────────────────┐
│  Canias ERP     │◄───────│  SOAP Client     │
│  Web Service    │        │  (Work order     │
│                 │        │   confirmation)  │
└─────────────────┘        └──────────────────┘
```

## Features

- **Real-time work order sync** — polls the ERP database on a configurable interval and pushes open work orders to ThingsBoard device attributes per station
- **Stop code broadcast** — reads stop/downtime codes from the ERP and distributes them to all registered ThingsBoard devices
- **Image delivery** — fetches mold and product images from an SMB share, resizes them, and encodes them as Base64 for display on dashboards
- **Work order confirmation** — REST endpoint receives confirmation payloads from ThingsBoard and forwards them to the Canias ERP SOAP web service
- **Resilient session management** — automatically re-authenticates with ThingsBoard if the JWT session expires
- **Message pipeline** — queues telemetry uploads and retries on failure without blocking the main thread

---

## Project Structure

```
gateway/
├── main.py              # Flask app & route definitions
├── models.py            # DB polling loop, work order data model, ThingsBoard push
├── queries.py           # All SQL queries (table names configurable via constants)
├── telemetri.py         # ThingsBoard telemetry/attribute upload pipeline
├── sessionManager.py    # ThingsBoard session & JWT management
├── canias_api.py        # Canias ERP SOAP client (work order confirmation)
├── network_functions.py # SMB file server access & image processing
├── setupTB.py           # One-time ThingsBoard provisioning script
├── docker-compose.yml   # Full stack: ThingsBoard, PostgreSQL, pgAdmin, Grafana
├── config.json          # Grafana image renderer configuration
├── .env.example         # Required environment variables (copy to .env)
└── .gitignore
```

---

## Prerequisites

- Python 3.8+
- Access to a running PostgreSQL ERP database
- A running ThingsBoard instance (self-hosted or cloud)
- SMB file server with product/mold images
- Canias ERP web service endpoint (optional — only needed for work order confirmation)

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-username/gateway.git
cd gateway
```

### 2. Install dependencies

```bash
pip install flask psycopg2-binary zeep requests smbprotocol smbclient Pillow
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values:

```env
# PostgreSQL ERP Database
DB_HOST=192.168.x.x
DB_NAME=your_database_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password

# ThingsBoard
TB_URL=192.168.x.x:8080
TB_USERNAME=admin@your-company.com
TB_PASSWORD=your_password

# SMB File Server
SMB_SERVER=192.168.x.x
SMB_USERNAME=administrator
SMB_PASSWORD=your_smb_password

# Canias ERP Web Service
CANIAS_WSDL_URL=http://your-canias-server:8080/CaniasWS-v2/services/CaniasWebService?WSDL
CANIAS_DB_NAME=YOUR_DB
CANIAS_DB_SERVER=your-db-server:PORT
CANIAS_USERNAME=YOUR_USER
CANIAS_PASSWORD=YOUR_PASSWORD

# Flask
GATEWAY_HOST=0.0.0.0
GATEWAY_PORT=5001
```

### 4. Configure database table names

Open `queries.py` and update the table name constants at the top to match your ERP schema:

```python
TBL_OPERATIONS  = "your_operations_table"
TBL_ORDERS      = "your_orders_table"
TBL_MAT_BASIC   = "your_material_table"
TBL_MAT_TEXT    = "your_material_text_table"
TBL_MAT_PICTURE = "your_material_picture_table"
TBL_BAS_CONFIG  = "your_bas_config_table"
```

### 5. Register your ThingsBoard devices

Open `models.py` and populate `station_codes` with your actual ThingsBoard device UUIDs and access tokens:

```python
station_codes = {
    "station01": ["<device-uuid>", "<access-token>"],
    "station02": ["<device-uuid>", "<access-token>"],
    # ...
}
```

### 6. Run the gateway

```bash
python main.py
```

---

## Infrastructure Setup (Docker Compose)

The included `docker-compose.yml` spins up the full supporting stack:

```bash
docker compose up -d
```

| Service      | Default URL              | Description                  |
|--------------|--------------------------|------------------------------|
| ThingsBoard  | http://localhost:8080    | IoT platform & dashboards    |
| PostgreSQL   | localhost:5432           | Database for ThingsBoard     |
| pgAdmin      | http://localhost:5050    | Database management UI       |
| Grafana      | http://localhost:3000    | Metrics dashboards           |
| Renderer     | http://localhost:8081    | Grafana image renderer       |

### First-time ThingsBoard provisioning

After the containers are up, run the setup script once to create your tenant and admin user:

```bash
python setupTB.py
```

---

## API Endpoints

| Method | Endpoint              | Description                                      |
|--------|-----------------------|--------------------------------------------------|
| GET    | `/`                   | Health check                                     |
| GET    | `/getTimestamp`       | Returns current Unix timestamp                   |
| POST   | `/enter_stop`         | Receives a stop/downtime event                   |
| POST   | `/sicaklik_verisi`    | Receives temperature sensor data                 |
| POST   | `/is_emri_kapat`      | Receives work order confirmation from ThingsBoard|
| GET    | `/is_emri_temizle`    | Clears the local work order queue                |
| GET    | `/is_emirlerini_onayla` | Triggers work order approval                   |

### Work order confirmation payload (`/is_emri_kapat`)

The endpoint expects a ThingsBoard telemetry webhook body:

```json
{
  "timeseries": [
    {
      "values": {
        "workorders_approve": [
          "<xml-confirmation-string>"
        ]
      }
    }
  ]
}
```

---

## How It Works

1. On startup, `models.run()` launches a background daemon thread running `work_order_tracker`.
2. The tracker connects to the ERP PostgreSQL database and runs a series of queries to fetch:
   - Open work orders per station (joined with material master data)
   - Mold and product image paths
   - Active stop/downtime codes
3. For each station registered in `station_codes`, it builds a `workorder` object and pushes it as a ThingsBoard shared attribute (`workorders`).
4. Images are fetched from the SMB share, resized to 256×256 px, and embedded as Base64 strings inside the attribute payload.
5. Stop codes are broadcast to all registered devices.
6. The tracker sleeps for 10 seconds, then repeats.
7. When a confirmation comes in via `/is_emri_kapat`, the gateway authenticates with the Canias SOAP service and calls `prdConfirm` for each work order in the payload.

---

## License

MIT
