"""
ThingsBoard initial setup script.
Run this once to configure a fresh ThingsBoard instance:
  - Removes default tenants
  - Creates a new tenant
  - Creates a tenant admin user
"""
import os
import requests
import json

TB_URL           = os.environ.get("TB_URL",           "YOUR_THINGSBOARD_HOST:8080")
SYSADMIN_USER    = os.environ.get("TB_SYSADMIN_USER", "sysadmin@thingsboard.org")
SYSADMIN_PASS    = os.environ.get("TB_SYSADMIN_PASS", "sysadmin")
TENANT_ADMIN_USER = os.environ.get("TB_USERNAME",     "admin@your-company.com")
TENANT_ADMIN_PASS = os.environ.get("TB_PASSWORD",     "YOUR_PASSWORD")


def getSessionandJwt():
    _session = requests.Session()
    headers   = {'accept': 'application/json'}
    json_data = {'username': SYSADMIN_USER, 'password': SYSADMIN_PASS}
    try:
        response = _session.post(f'http://{TB_URL}/api/auth/login', headers=headers, json=json_data)
    except requests.exceptions.ConnectionError:
        print("No network connection.")
        return None, None

    jwtToken = json.loads(response.text)["token"]
    return _session, jwtToken


session, jwt = getSessionandJwt()

headers = {
    'accept': 'application/json',
    'X-Authorization': f'Bearer {jwt}',
}

# Get existing tenants
params   = {'pageSize': '20', 'page': '0'}
response = requests.get(f'http://{TB_URL}/api/tenants', params=params, headers=headers)
content  = json.loads(str(response.content).replace("\\", "")[2:-1])
print(f"Existing tenants: {content}")

# Remove all default tenants
for i in content["data"]:
    _tenantID = i["id"]["id"]
    requests.delete(f'http://{TB_URL}/api/tenant/{_tenantID}', headers=headers)
    print(f"{_tenantID} removed")

# Create new tenant — update these details to match your organization
tenant_payload = {
    "title":   "Your Company IoT Devices",
    "region":  "Your Region",
    "country": "Your Country",
    "state":   "Your State",
    "city":    "Your City",
    "address": "Your Address",
    "address2": "",
    "zip":     "00000",
    "phone":   "+1(000)000-0000",
    "email":   "contact@your-company.com",
    "additionalInfo": {}
}

response = requests.post(f'http://{TB_URL}/api/tenant', headers=headers, json=tenant_payload)
tenantId = json.loads(response.text)["id"]["id"]
print(f"Tenant created: {tenantId}")

# Create tenant admin
admin_payload = {
    "tenantId":       {"id": tenantId, "entityType": "TENANT"},
    "email":          TENANT_ADMIN_USER,
    "authority":      "TENANT_ADMIN",
    "firstName":      "Admin",
    "lastName":       "User",
    "additionalInfo": {}
}
params   = {'sendActivationMail': 'false'}
response = requests.post(f'http://{TB_URL}/api/user', params=params, headers=headers, json=admin_payload)
print(f"Tenant admin created: {json.loads(response.text)}")
tenantAdminId = json.loads(response.text)["id"]["id"]
print("Tenant admin ID:", tenantAdminId)

# Activate tenant admin account
headers['accept'] = 'text/plain'
response          = requests.get(f'http://{TB_URL}/api/user/{tenantAdminId}/activationLink', headers=headers)
activationCode    = response.text.split("=")[1]

headers['accept'] = 'application/json'
response = requests.post(
    f'http://{TB_URL}/api/noauth/activate',
    headers=headers,
    json={'activateToken': activationCode, 'password': TENANT_ADMIN_PASS}
)
print("Activated:", response.text)
