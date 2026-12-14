import os
import json

# Lista de municípios oficiais do ABC Paulista
ABC_PAULISTA_CIDADES = [
    "SANTO ANDRE", "SAO BERNARDO DO CAMPO", "SAO CAETANO DO SUL", 
    "DIADEMA", "MAUA", "RIBEIRAO PIRES", "RIO GRANDE DA SERRA"
]

# Palavras-chave para adequação de ramo de EPI
EPI_CNAE_KEYWORDS = [
    "epi", "proteção", "segurança do trabalho", "seguranca do trabalho",
    "calçados de segurança", "calcados de seguranca",
    "vestuário profissional", "vestuario profissional",
    "roupas profissionais"
]

# Palavras-chave para varejo ou atacadista geral de ferramentas/construção
GENERIC_TOOLS_KEYWORDS = [
    "ferragens", "ferramentas", "materiais de construção", "materiais de construcao",
    "outros produtos não especificados", "outros produtos nao especificados"
]

def load_enriched_suppliers():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "enriched_suppliers.json")
    if not os.path.exists(path):
        print(f"❌ Arquivo {path} não encontrado!")
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("fornecedores", [])

def save_ranked_suppliers(suppliers):
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "ranked_suppliers.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"ranking": suppliers}, f, ensure_ascii=False, indent=2)
    print(f"💾 Ranking final de fornecedores salvo em: {path}")

def calculate_score(supplier):
    # Regra de Banimento Automático
    situacao = supplier.get("situacao_cadastral")
    if not situacao or situacao not in ["ATIVA", "CNPJ_ATIVO"]:
        supplier["status_ranking"] = "DESCLASSIFICADO"
        supplier["motivo_desclassificacao"] = "CNPJ Inativo, Ausente ou Irregular na Receita Federal."
        supplier["score_final"] = 0
        supplier["score_detalhes"] = {
            "geo_score": 0,
            "cnae_score": 0,
            "contato_score": 0,
            "ia_score": 0
        }
        return supplier

    # 1. Localidade Geográfica (Max 25 pts)
    cidade = str(supplier.get("cidade", "")).upper().strip()
    uf = str(supplier.get("estado", "")).upper().strip()
    
    geo_score = 5 # Pontuação base para outros estados
    if cidade in ABC_PAULISTA_CIDADES:
        geo_score = 25
    elif uf == "SP":
        geo_score = 15

    # 2. Ramo de Atuação CNAE (Max 25 pts)
    cnae_desc = str(supplier.get("cnae_principal", "")).lower().strip()
    cnae_score = 5 # Pontuação base para outros ramos
    
    if any(kw in cnae_desc for kw in EPI_CNAE_KEYWORDS):
        cnae_score = 25
    elif any(kw in cnae_desc for kw in GENERIC_TOOLS_KEYWORDS):
        cnae_score = 15

    # 3. Presença Digital/Contatos (Max 25 pts)
    email = supplier.get("email")
    telefone = supplier.get("telefone")
    
    contato_score = 0
    if email and telefone:
        contato_score = 25
    elif email or telefone:
        contato_score = 15

    # 4. Confiança da IA (Max 25 pts)
    ia_relevancia = supplier.get("confianca_score", 0)
    ia_score = int(ia_relevancia * 2.5)

    # Cálculo da nota final
    score_final = geo_score + cnae_score + contato_score + ia_score
    
    supplier["status_ranking"] = "ATIVO_QUALIFICADO"
    supplier["score_final"] = score_final
    supplier["score_detalhes"] = {
        "geo_score": geo_score,
        "cnae_score": cnae_score,
        "contato_score": contato_score,
        "ia_score": ia_score
    }
    return supplier

def main():
    print("🚀 Calculando pontuações e ranqueamento de fornecedores (POP_05)...")
    suppliers = load_enriched_suppliers()
    
    if not suppliers:
        print("⚠️ Sem fornecedores disponíveis para classificar.")
        return
        
    ranked_list = []
    for s in suppliers:
        ranked_s = calculate_score(s)
        ranked_list.append(ranked_s)
        
    # Ordenar por score final decrescente
    ranked_list.sort(key=lambda x: x["score_final"], reverse=True)
    
    save_ranked_suppliers(ranked_list)
    
    print("\n🏆 --- RANKING DE FORNECEDORES DE EPI (CARBO CLEAR) --- 🏆")
    for idx, f in enumerate(ranked_list):
        if f["status_ranking"] == "DESCLASSIFICADO":
            print(f"\n🚫 [{idx+1}] {f['nome']} — DESCLASSIFICADO")
            print(f"   ❌ Motivo: {f['motivo_desclassificacao']}")
        else:
            print(f"\n🥇 [{idx+1}] {f['nome']} — NOTA FINAL: {f['score_final']}/100")
            print(f"   🏢 Razão Social: {f.get('razao_social')}")
            print(f"   📍 Local: {f['cidade']} - {f['estado']}")
            print(f"   🆔 CNPJ: {f['cnpj']}")
            print(f"   📋 Ramo (CNAE): {f.get('cnae_principal')}")
            print(f"   📞 WhatsApp/Tel: {f.get('telefone') or 'Não disponível'}")
            print(f"   📧 E-mail: {f.get('email') or 'Não disponível'}")
            print(f"   📊 Critérios: [Geográfico: {f['score_detalhes']['geo_score']} | CNAE: {f['score_detalhes']['cnae_score']} | Contatos: {f['score_detalhes']['contato_score']} | IA Relevance: {f['score_detalhes']['ia_score']}]")
            print(f"   📄 Justificativa: {f['justificativa']}")

if __name__ == "__main__":
    main()
