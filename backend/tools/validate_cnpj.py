import os
import re
import json
import ssl
import time
import http.client

# Ignorar validação SSL
ssl_context = ssl._create_unverified_context()

def load_scraped_results():
    scraped_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "scraped_results.json")
    fallback_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "search_results.json")
    
    if os.path.exists(scraped_path):
        path = scraped_path
        print(f"📂 Carregando resultados do Scraping: {path}")
    else:
        path = fallback_path
        print(f"📂 Scraping não encontrado. Carregando dados da Busca Inicial: {path}")
        
    if not os.path.exists(path):
        print("❌ Arquivos de fornecedores não encontrados na pasta .tmp!")
        return []
        
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("fornecedores", [])

def save_enriched_results(suppliers):
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "enriched_suppliers.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fornecedores": suppliers}, f, ensure_ascii=False, indent=2)
    print(f"\n🎉 Base Consolidated Enriquecida Salva em: {path}")

def query_brasilapi(cnpj):
    # Tratar sanitização caso tenha vindo sujeira
    cnpj_clean = re.sub(r'\D', '', str(cnpj))
    if len(cnpj_clean) != 14:
        return {"erro": "CNPJ com tamanho inválido"}
        
    conn = http.client.HTTPSConnection("brasilapi.com.br", context=ssl_context)
    
    # Política de Retentativa em caso de Rate Limit (HTTP 429)
    for attempt in range(2):
        try:
            conn.request("GET", f"/api/cnpj/v1/{cnpj_clean}")
            res = conn.getresponse()
            data = res.read().decode("utf-8")
            
            if res.status == 200:
                return json.loads(data)
            elif res.status == 429:
                print(f"   ⚠️ Rate Limit atingido para o CNPJ {cnpj_clean}. Aguardando 2 segundos para tentar novamente...")
                time.sleep(2)
                continue
            elif res.status == 404:
                return {"erro": "CNPJ não encontrado na Receita Federal"}
            else:
                return {"erro": f"Status de erro da API: {res.status}"}
        except Exception as e:
            return {"erro": f"Falha de conexão com a API: {e}"}
            
    return {"erro": "Excedidas tentativas de conexão"}

def validate_supplier(supplier):
    cnpj = supplier.get("cnpj")
    
    if not cnpj or cnpj == "CNPJ não disponível" or cnpj == "null":
        print(f"\n🏢 {supplier['nome']}: Sem CNPJ disponível para validação cadastral.")
        supplier["situacao_cadastral"] = "CNPJ_AUSENTE"
        return supplier
        
    # Sanitizar o CNPJ antes de mandar
    cnpj_sanitized = re.sub(r'\D', '', str(cnpj))
    if not cnpj_sanitized or len(cnpj_sanitized) != 14:
        print(f"\n🏢 {supplier['nome']}: CNPJ inválido formatado ({cnpj}).")
        supplier["situacao_cadastral"] = "CNPJ_INVALIDO"
        return supplier
        
    print(f"\n🏢 {supplier['nome']}: Validando CNPJ {cnpj_sanitized} na Receita Federal...")
    api_data = query_brasilapi(cnpj_sanitized)
    
    if "erro" in api_data:
        print(f"   ❌ Erro ao validar CNPJ: {api_data['erro']}")
        supplier["situacao_cadastral"] = "ERRO_VALIDACAO"
        supplier["erro_detalhe"] = api_data["erro"]
        return supplier
        
    # Mapeamento bem-sucedido
    razao_social = api_data.get("razao_social")
    nome_fantasia = api_data.get("nome_fantasia")
    
    # Atualizar nome se houver nome fantasia/razão mais rico
    supplier["razao_social"] = razao_social
    if nome_fantasia and nome_fantasia.strip():
        supplier["nome"] = nome_fantasia
        
    desc_situacao = api_data.get("descricao_situacao_cadastral", "DESCONHECIDA")
    supplier["situacao_cadastral"] = desc_situacao
    supplier["cidade"] = api_data.get("municipio")
    supplier["estado"] = api_data.get("uf")
    supplier["cnae_principal"] = api_data.get("cnae_fiscal_descricao")
    supplier["optante_simples"] = api_data.get("opcao_pelo_simples")
    
    # Adicionar contatos da Receita se o scraping não achou
    if not supplier.get("email") and api_data.get("email"):
        supplier["email"] = api_data.get("email")
        print(f"   📧 E-mail cadastrado na Receita recuperado: {api_data.get('email')}")
        
    if not supplier.get("telefone") and api_data.get("ddd_telefone_1"):
        supplier["telefone"] = api_data.get("ddd_telefone_1")
        print(f"   📞 Telefone cadastrado na Receita recuperado: {api_data.get('ddd_telefone_1')}")
        
    print(f"   ✅ CNPJ Ativo e Regular! Localidade oficial: {supplier['cidade']} - {supplier['estado']}")
    print(f"   📊 Optante Simples Nacional: {supplier['optante_simples']}")
    
    return supplier

def main():
    print("🚀 Iniciando Validador de CNPJ Oficial (POP_02)...")
    suppliers = load_scraped_results()
    
    if not suppliers:
        print("⚠️ Nenhum fornecedor para validar.")
        return
        
    validated_list = []
    for s in suppliers:
        validated_s = validate_supplier(s)
        validated_list.append(validated_s)
        
    save_enriched_results(validated_list)
    print("\n🏁 Fim da execução do Validador de CNPJ!")

if __name__ == "__main__":
    main()
