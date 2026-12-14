import http.client
import json
import os
import sys
from urllib.parse import urlparse

def load_env():
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    env_vars = {}
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if line.strip() and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env_vars[key.strip()] = val.strip()
    return env_vars

def search_serper(query, api_key):
    print(f"🔍 Buscando no Google via Serper.dev: \"{query}\"")
    conn = http.client.HTTPSConnection("google.serper.dev")
    payload = json.dumps({
        "q": query,
        "gl": "br",
        "hl": "pt-br",
        "num": 8
    })
    headers = {
        'X-API-KEY': api_key,
        'Content-Type': 'application/json'
    }
    
    try:
        conn.request("POST", "/search", payload, headers)
        res = conn.getresponse()
        if res.status == 200:
            data = json.loads(res.read().decode("utf-8"))
            return data.get("organic", [])
        else:
            print(f"⚠️ Alerta Serper API retornou status {res.status}")
            return []
    except Exception as e:
        print(f"❌ Erro de conexão com Serper: {e}")
        return []

def deduplicate_results(results):
    seen_domains = set()
    deduped = []
    
    for item in results:
        url = item.get("link", "")
        domain = urlparse(url).netloc
        if domain and domain not in seen_domains:
            # Ignorar sites gigantes de varejo/blogs conhecidos
            ignored_domains = ["mercadolivre.com.br", "shopee.com.br", "magazineluiza.com.br", "amazon.com.br", "youtube.com", "instagram.com", "facebook.com", "jusbrasil.com.br", "wikipedia.org"]
            if any(ignored in domain for ignored in ignored_domains):
                continue
            seen_domains.add(domain)
            deduped.append({
                "title": item.get("title"),
                "link": url,
                "snippet": item.get("snippet")
            })
    return deduped

def extract_suppliers_with_ai(organic_results, product_name, api_key):
    print("🧠 Analisando resultados com OpenAI GPT-4o-mini...")
    conn = http.client.HTTPSConnection("api.openai.com")
    
    system_prompt = (
        "Você é um especialista em compras industriais e mapeamento de fornecedores (B2B) da CARBO CLEAR.\n"
        "Sua missão é ler os resultados do Google e identificar FORNECEDORES OU DISTRIBUIDORES REAIS do produto solicitado.\n"
        "Regras cruciais:\n"
        "1. Descarte e-commerce de varejo padrão (ex: Mercado Livre, Shopee).\n"
        "2. Identifique e extraia o CNPJ do fornecedor se ele aparecer no título ou snippet.\n"
        "3. Tente identificar a cidade e estado da empresa a partir do snippet ou título.\n"
        "4. Dê uma nota de confiança (confianca_score) de 1 a 10 se a empresa parece ser um distribuidor direto e confiável do produto."
    )
    
    user_content = f"Produto procurado: {product_name}\n\nResultados do Google:\n"
    for idx, item in enumerate(organic_results):
        user_content += f"\n[{idx+1}] Título: {item['title']}\nLink: {item['link']}\nResumo: {item['snippet']}\n"
    
    # JSON Schema para a resposta estruturada
    response_schema = {
        "name": "supplier_extraction",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "fornecedores": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "nome": { "type": "string", "description": "Nome fantasia ou razão social da empresa" },
                            "cnpj": { "type": ["string", "null"], "description": "CNPJ com ou sem formatação, apenas se encontrado nos dados brutos. Se não encontrado, retorne null." },
                            "site": { "type": "string", "description": "URL do site principal da empresa" },
                            "cidade": { "type": ["string", "null"], "description": "Cidade identificada da empresa" },
                            "estado": { "type": ["string", "null"], "description": "Estado (UF) da empresa (ex: SP, MG)" },
                            "confianca_score": { "type": "integer", "description": "Avaliação de relevância de 1 a 10" },
                            "justificativa": { "type": "string", "description": "Explicação curta do motivo de a empresa ser uma boa opção" }
                        },
                        "required": ["nome", "cnpj", "site", "cidade", "estado", "confianca_score", "justificativa"],
                        "additionalProperties": False
                    }
                }
            },
            "required": ["fornecedores"],
            "additionalProperties": False
        }
    }
    
    payload = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": response_schema
        },
        "temperature": 0.1
    })
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    try:
        conn.request("POST", "/v1/chat/completions", payload, headers)
        res = conn.getresponse()
        data = res.read().decode("utf-8")
        
        if res.status == 200:
            res_json = json.loads(data)
            content = res_json["choices"][0]["message"]["content"]
            return json.loads(content)
        else:
            print(f"❌ Erro OpenAI: Status {res.status} - {data}")
            return None
    except Exception as e:
        print(f"❌ Erro de conexão com OpenAI: {e}")
        return None

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 search_suppliers.py '<nome_do_produto>'")
        sys.exit(1)
        
    product_name = sys.argv[1]
    env = load_env()
    
    serper_key = env.get("SERPER_API_KEY")
    openai_key = env.get("OPENAI_API_KEY")
    
    if not serper_key or serper_key == "INSIRA_SUA_CHAVE_AQUI":
        print("❌ Erro: Chave SERPER_API_KEY não configurada no arquivo .env!")
        sys.exit(1)
        
    if not openai_key or openai_key.startswith("INSIRA"):
        print("❌ Erro: Chave OPENAI_API_KEY não configurada no arquivo .env!")
        sys.exit(1)

    print(f"🚀 Iniciando motor de busca de fornecedores para: \"{product_name}\"\n")
    
    # 1. Rodar duas buscas diferentes no Google para ampliar amostragem
    q1 = f"fornecedores {product_name}"
    q2 = f"distribuidor {product_name} atacado"
    
    results1 = search_serper(q1, serper_key)
    results2 = search_serper(q2, serper_key)
    
    # 2. Unificar e remover duplicidades baseadas no domínio
    all_results = deduplicate_results(results1 + results2)
    print(f"✅ {len(all_results)} resultados orgânicos únicos e filtrados obtidos.")
    
    if not all_results:
        print("⚠️ Nenhum resultado relevante encontrado no Google. Abortando.")
        sys.exit(0)
        
    # 3. Mandar para OpenAI formatar e estruturar
    extracted_data = extract_suppliers_with_ai(all_results, product_name, openai_key)
    
    if extracted_data:
        # Criar pasta .tmp se não existir
        tmp_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")
        os.makedirs(tmp_dir, exist_ok=True)
        
        output_file = os.path.join(tmp_dir, "search_results.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)
            
        print(f"\n🎉 Busca Concluída! {len(extracted_data['fornecedores'])} fornecedores estruturados e salvos em:")
        print(f"👉 {output_file}")
        
        # Exibir na tela resumido
        for idx, f in enumerate(extracted_data["fornecedores"]):
            print(f"\n🏢 Fornecedor {idx+1}: {f['nome']}")
            print(f"   🔗 Site: {f['site']}")
            print(f"   📍 Localização: {f['cidade']} - {f['estado']}")
            print(f"   🆔 CNPJ: {f['cnpj']}")
            print(f"   ⭐️ Relevância (Score): {f['confianca_score']}/10")
            print(f"   📄 Justificativa: {f['justificativa']}")
    else:
        print("❌ Erro ao processar extração inteligente dos fornecedores.")

if __name__ == "__main__":
    main()
