import urllib.request
import urllib.error
import json
import os

# Carrega as variáveis do .env
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
supabase_url = "https://yindbujhbyydnbflfhun.supabase.co"
service_key = ""

if os.path.exists(env_path):
    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("SUPABASE_URL="):
                supabase_url = line.split("=", 1)[1].strip()
            elif line.startswith("DB_PASSWORD=") or line.startswith("SUPABASE_SERVICE_KEY="):
                service_key = line.split("=", 1)[1].strip()

if not service_key:
    raise RuntimeError('Configure SUPABASE_SERVICE_KEY em backend/.env')

EMAIL = os.environ.get('ADMIN_EMAIL')
SENHA = os.environ.get('ADMIN_PASSWORD')
if not EMAIL or not SENHA:
    raise RuntimeError('Defina ADMIN_EMAIL e ADMIN_PASSWORD no terminal antes de executar este script.')

print(f"📡 Criando usuário de acesso no Supabase Auth...")
print(f"   URL: {supabase_url}")
print(f"   Usuário: {EMAIL}")
print(f"   Senha: {SENHA}")
print()

payload = json.dumps({
    "email": EMAIL,
    "password": SENHA,
    "email_confirm": True
}).encode("utf-8")

req = urllib.request.Request(
    f"{supabase_url}/auth/v1/admin/users",
    data=payload,
    headers={
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(req) as response:
        body = response.read().decode("utf-8")
        result = json.loads(body)
        print(f"✅ Usuário criado com sucesso!")
        print(f"   ID: {result.get('id', 'N/A')}")
        print(f"   Email: {result.get('email', 'N/A')}")
        print()
        print("🔑 CREDENCIAIS PARA USAR NO SISTEMA:")
        print(f"   E-mail: {EMAIL}")
        print(f"   Senha:  {SENHA}")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8")
    result = json.loads(body)
    if "already registered" in body or "already been registered" in body or e.code == 422:
        print(f"ℹ️  O usuário '{EMAIL}' já existe no Supabase Auth!")
        print()
        print("🔑 CREDENCIAIS PARA USAR NO SISTEMA:")
        print(f"   E-mail: {EMAIL}")
        print(f"   Senha:  {SENHA}")
        print()
        print("   (Se a senha estiver diferente, use o modo Demonstração no sistema.)")
    else:
        print(f"❌ Erro HTTP {e.code}: {body}")
except Exception as ex:
    print(f"❌ Erro inesperado: {ex}")
