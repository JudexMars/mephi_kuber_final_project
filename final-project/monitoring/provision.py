"""Configure the local Grafana reached through a port-forward on port 33000."""
import base64
import json
from pathlib import Path
import subprocess
from urllib import error, request

DIRECTORY = Path(__file__).resolve().parent
GRAFANA = 'http://127.0.0.1:33000'

def secret(key):
    encoded = subprocess.check_output(['kubectl','--context','final-project','-n','monitoring','get','secret','grafana','-o',f'jsonpath={{.data.{key}}}'])
    return base64.b64decode(encoded)

auth = base64.b64encode(secret('admin-user') + b':' + secret('admin-password')).decode()
def api(method, path, body=None):
    req = request.Request(GRAFANA + path, method=method, data=json.dumps(body).encode() if body is not None else None, headers={'Authorization':'Basic '+auth,'Content-Type':'application/json','X-Disable-Provenance':'true'})
    try:
        with request.urlopen(req,timeout=30) as resp:
            return json.load(resp) if resp.status not in (204,) else None
    except error.HTTPError as ex:
        raise RuntimeError(f'{method} {path}: {ex.code}: {ex.read().decode()}') from ex

folder_uid = 'lab-observability'
folders = api('GET','/api/folders')
folder = next((f for f in folders if f['uid'] == folder_uid), None)
if folder is None:
    folder = api('POST','/api/folders',{'uid':folder_uid,'title':'Лабораторная · мониторинг'})
dashboard = json.loads((DIRECTORY/'dashboard.json').read_text())
print(api('POST','/api/dashboards/db',{'dashboard':dashboard,'folderUid':folder_uid,'overwrite':True})['url'])
