import os
from smbclient import open_file, register_session, listdir
from smbprotocol import exceptions as smbexceptions
import base64
from PIL import Image
import io

SMB_SERVER   = os.environ.get("SMB_SERVER",   "YOUR_SMB_SERVER")
SMB_USERNAME = os.environ.get("SMB_USERNAME", "administrator")
SMB_PASSWORD = os.environ.get("SMB_PASSWORD", "YOUR_SMB_PASSWORD")

base_server = rf"\\{SMB_SERVER}/"

register_session(SMB_SERVER, username=SMB_USERNAME, password=SMB_PASSWORD)


def find_file(path, name):
    try:
        file_list = listdir(base_server + path)
    except smbexceptions.SMBAuthenticationError:
        register_session(SMB_SERVER, username=SMB_USERNAME, password=SMB_PASSWORD)
        file_list = listdir(base_server + path)

    founds = [i for i in file_list if name in i]
    if len(founds) == 0:
        return None
    return founds[0]


def get_base64_of_file(path, name):
    filename = find_file(path, name)
    print("File name:", name, filename)
    if not filename:
        print("FILE NOT FOUND.")
        return ""
    try:
        with open_file(base_server + path + filename, mode="rb") as fd:
            file_bytes = fd.read()
            image = Image.open(io.BytesIO(file_bytes))
            rgb_im = image.convert('RGB')
            resized_image = rgb_im.resize((128 * 2, 128 * 2))
            output_bytes = io.BytesIO()
            resized_image.save(output_bytes, format="JPEG")
            encoded = base64.b64encode(output_bytes.getvalue())
            return encoded.decode()
    except Exception as e:
        print(f"Error: {e}")
        return ""
