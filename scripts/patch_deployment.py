import json
import subprocess
import os

# Get deployment JSON
process = subprocess.run(['kubectl', 'get', 'deployment', 'ai-sandbox-backend', '-n', 'ai-sandbox', '-o', 'json'], capture_output=True, text=True)
if process.returncode != 0:
    print(f"Error getting deployment: {process.stderr}")
    exit(1)

d = json.loads(process.stdout)
spec = d['spec']['template']['spec']

# Add Volume
volumes = spec.setdefault('volumes', [])
# Remove if exists to avoid duplication
volumes = [v for v in volumes if v['name'] != 'app-code']
volumes.append({'name': 'app-code', 'configMap': {'name': 'ai-sandbox-app-code'}})
spec['volumes'] = volumes

# Add VolumeMount
container = next(c for c in spec['containers'] if c['name'] == 'backend')
volume_mounts = container.setdefault('volumeMounts', [])
# Remove if exists
volume_mounts = [vm for vm in volume_mounts if vm['name'] != 'app-code']
volume_mounts.append({'name': 'app-code', 'mountPath': '/app/app.py', 'subPath': 'app.py'})
volume_mounts.append({'name': 'app-code', 'mountPath': '/app/ai_client.py', 'subPath': 'ai_client.py'})
container['volumeMounts'] = volume_mounts

# Apply changes
# We can't easily pipe to kubectl apply -f - in windows python without shell=True or careful handling
# So write to a temp file that Python surely controls the encoding of
with open('deployment-final.json', 'w', encoding='utf-8') as f:
    json.dump(d, f)

print("Created deployment-final.json")
