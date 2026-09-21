import os
import http.client
import urllib.parse
import json

def load_env():
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    supabase_url = None
    supabase_key = None
    
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if line.startswith("SUPABASE_URL="):
                    supabase_url = line.split("=", 1)[1].strip()
                elif line.startswith("SUPABASE_KEY="):
                    supabase_key = line.split("=", 1)[1].strip()
    return supabase_url, supabase_key

def load_ranked_suppliers():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "ranked_suppliers.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("ranking", [])

def seed_data():
    supabase_url, _ = load_env()
    # Usar a chave secreta (service role) guardada em DB_PASSWORD para bypassar as regras RLS durante o seed
    _, supabase_key = load_env()
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if line.startswith("DB_PASSWORD="):
                    supabase_key = line.split("=", 1)[1].strip()

    if not supabase_url or not supabase_key:
        print("❌ Chaves do Supabase não configuradas no .env!")
        return

    parsed_url = urllib.parse.urlparse(supabase_url)
    host = parsed_url.netloc
    
    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    
    print("🚀 Sincronizando dados locais de teste com a nuvem do Supabase...")
    
    # 1. Inserir Produtos de Referência
    produtos = [
        {"nome": "Bota PVC cano longo bico composite eletricista CA 46877", "preco_referencia": 42.90},
        {"nome": "Luva vaqueta cano curto CA 12345", "preco_referencia": 18.50},
        {"nome": "Óculos de proteção anti-risco e anti-embaçante CA 54321", "preco_referencia": 12.00},
        {"nome": "Capacete de segurança aba frontal com suspensão CA 98765", "preco_referencia": 25.00}
    ]
    
    conn = http.client.HTTPSConnection(host)
    
    print("\n📦 Enviando Produtos de Referência...")
    inserted_products = []
    try:
        conn.request("POST", "/rest/v1/produtos_referencia", json.dumps(produtos), headers)
        res = conn.getresponse()
        data = res.read().decode("utf-8")
        if res.status in [200, 201]:
            inserted_products = json.loads(data)
            print(f"   ✅ {len(inserted_products)} Produtos de Referência inseridos com sucesso!")
        else:
            print(f"   ❌ Erro ao inserir produtos: {res.status} - {data}")
            return
    except Exception as e:
        print(f"   ❌ Falha de rede/conexão: {e}")
        return
        
    # 2. Inserir Fornecedores Mapeados
    # Mapear o ID do produto para colocar na chave estrangeira dos fornecedores
    bota_product_id = None
    for p in inserted_products:
        if "Bota PVC" in p["nome"]:
            bota_product_id = p["id"]
            break
            
    ranked_suppliers = load_ranked_suppliers()
    if not ranked_suppliers:
        print("⚠️ Sem fornecedores ranqueados localmente para enviar.")
        conn.close()
        return
        
    # Preparar payload para o banco
    db_suppliers = []
    prices_map = {
        "TexCon": 38.90,
        "GRANVILLE": 39.50,
        "DAIRIKI": 41.20,
        "Calfor": None
    }
    
    for s in ranked_suppliers:
        db_suppliers.append({
            "produto_procurado_id": bota_product_id,
            "nome": s["nome"],
            "razao_social": s.get("razao_social"),
            "cnpj": s.get("cnpj"),
            "site": s.get("site"),
            "email": s.get("email"),
            "telefone": s.get("telefone"),
            "cidade": s.get("cidade"),
            "estado": s.get("estado"),
            "cnae_principal": s.get("cnae_principal"),
            "optante_simples": s.get("optante_simples"),
            "preco_encontrado": prices_map.get(s["nome"]),
            "score_final": s["score_final"],
            "status_ranking": s["status_ranking"],
            "justificativa": s.get("justificativa")
        })
        
    print("\n🏆 Enviando Fornecedores Ranqueados e Enriquecidos...")
    try:
        conn.request("POST", "/rest/v1/fornecedores_mapeados", json.dumps(db_suppliers), headers)
        res = conn.getresponse()
        data = res.read().decode("utf-8")
        if res.status in [200, 201]:
            inserted_sups = json.loads(data)
            print(f"   ✅ {len(inserted_sups)} Fornecedores sincronizados no banco em nuvem!")
        else:
            print(f"   ❌ Erro ao inserir fornecedores: {res.status} - {data}")
    except Exception as e:
        print(f"   ❌ Falha ao enviar fornecedores: {e}")
        
    conn.close()
    print("\n🏁 Sincronização concluída com sucesso!")

if __name__ == "__main__":
    seed_data()
