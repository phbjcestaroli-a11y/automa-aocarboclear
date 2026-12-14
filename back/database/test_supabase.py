import os
import http.client
import urllib.parse
import json

def test_supabase_connection():
    # Carregar variáveis do .env manualmente para evitar dependências de pip dotenv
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
                    
    print("⚡ --- TESTE DE CONEXÃO SUPABASE (REST API) --- ⚡")
    print(f"🔗 URL Configurada: {supabase_url}")
    print(f"🔑 Chave Configurada: {'OK (Configurada)' if supabase_key and 'your' not in supabase_key else 'Pendente (Ainda padrão/vazia)'}")
    
    if not supabase_url or "your-project-id" in supabase_url:
        print("\n⚠️  Atenção: Você precisa criar o seu projeto no Supabase (https://supabase.com),")
        print("   pegar a sua URL e a sua Chave Pública (anon public key), e salvar no seu arquivo '.env'!")
        return False
        
    # Extrair o host da URL do Supabase
    # Exemplo: https://abcde.supabase.co -> abcde.supabase.co
    parsed_url = urllib.parse.urlparse(supabase_url)
    host = parsed_url.netloc
    
    # Criar conexão HTTP direta com o Supabase REST
    conn = http.client.HTTPSConnection(host)
    
    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}"
    }
    
    print("\n📡 Testando conexão com o endpoint de produtos...")
    try:
        # Tenta buscar os produtos de referência do banco
        conn.request("GET", "/rest/v1/produtos_referencia?select=*", headers=headers)
        res = conn.getresponse()
        data = res.read().decode("utf-8")
        
        if res.status == 200:
            products = json.loads(data)
            print("✅ Sucesso! Conectado com o Supabase!")
            print(f"📦 Produtos de referência encontrados: {len(products)}")
            for p in products:
                print(f"   • {p['nome']} (Preço base: R$ {p['preco_referencia']})")
            return True
        else:
            print(f"❌ Falha ao buscar dados (Código {res.status})")
            print(f"📝 Retorno do Banco: {data}")
            return False
            
    except Exception as e:
        print(f"❌ Erro de Conexão: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    test_supabase_connection()
