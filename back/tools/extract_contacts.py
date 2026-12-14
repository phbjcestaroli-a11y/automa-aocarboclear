import os
import re
import json
import ssl
import urllib.request
import urllib.parse

# Configurar SSL para ignorar erros de certificados expirados/inválidos comuns em sites corporativos de EPI
ssl_context = ssl._create_unverified_context()

# Expressões Regulares de Alta Precisão
CNPJ_REGEX = re.compile(r'\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b|\b\d{14}\b')
EMAIL_REGEX = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b')
PHONE_REGEX = re.compile(r'\b(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b')

# Domínios de e-mail e termos de telefone a ignorar
IGNORED_EMAIL_DOMAINS = ["sentry.io", "wix.com", "bootstrap.com", "jquery.com", "github.com", "google.com"]

def load_suppliers():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "search_results.json")
    if not os.path.exists(path):
        print(f"❌ Arquivo {path} não encontrado!")
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("fornecedores", [])

def save_scraped_results(suppliers):
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp", "scraped_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fornecedores": suppliers}, f, ensure_ascii=False, indent=2)
    print(f"💾 Resultados do Scraping salvos em: {path}")

def clean_html(html_content):
    # Remover tags <script> e <style> e seus conteúdos
    clean = re.sub(r'<(script|style).*?>.*?</\1>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    # Remover todas as outras tags HTML
    clean = re.sub(r'<.*?>', ' ', clean)
    # Colapsar múltiplos espaços
    clean = re.sub(r'\s+', ' ', clean)
    return clean

def fetch_page(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, context=ssl_context, timeout=5) as response:
            html = response.read().decode('utf-8', errors='ignore')
            return html
    except Exception as e:
        # Silenciar erros de conexão para não travar a execução
        return None

def extract_data_from_text(text):
    cnpjs = CNPJ_REGEX.findall(text)
    emails = EMAIL_REGEX.findall(text)
    phones = PHONE_REGEX.findall(text)
    
    # Filtrar CNPJ nulo/vazio
    cnpj = cnpjs[0] if cnpjs else None
    
    # Filtrar emails institucionais falsos de templates (wix, sentry etc)
    email = None
    for em in emails:
        if not any(ignored in em for ignored in IGNORED_EMAIL_DOMAINS):
            email = em
            break
            
    # Filtrar telefones
    phone = phones[0] if phones else None
    
    return cnpj, email, phone

def find_secondary_links(html, base_url):
    links = re.findall(r'href=["\'](.*?)["\']', html)
    target_links = []
    
    keywords = ["contato", "fale-conosco", "quem-somos", "sobre", "politica", "termos"]
    parsed_base = urllib.parse.urlparse(base_url)
    base_domain = f"{parsed_base.scheme}://{parsed_base.netloc}"
    
    for link in links:
        link_lower = link.lower()
        if any(kw in link_lower for kw in keywords):
            # Converter caminhos relativos em absolutos
            if link.startswith("/"):
                full_link = base_domain + link
            elif not link.startswith("http"):
                full_link = base_domain + "/" + link
            else:
                full_link = link
                
            # Garantir que pertence ao mesmo domínio principal
            if parsed_base.netloc in full_link:
                target_links.append(full_link)
                
    return list(set(target_links))[:2] # Retornar no máximo as 2 páginas secundárias mais promissoras

def scrape_supplier(supplier):
    url = supplier.get("site")
    if not url or not url.startswith("http"):
        return supplier
        
    print(f"\n🌐 Acessando site: {url} ...")
    html = fetch_page(url)
    
    if not html:
        print("   ❌ Erro ao acessar o site principal.")
        return supplier
        
    text = clean_html(html)
    cnpj, email, phone = extract_data_from_text(text)
    
    # Se não achou todos os dados, tentar páginas secundárias
    if not cnpj or not email or not phone:
        print("   🔍 Dados incompletos na Home. Buscando páginas secundárias...")
        sec_links = find_secondary_links(html, url)
        
        for sec_url in sec_links:
            print(f"   📂 Buscando em página secundária: {sec_url} ...")
            sec_html = fetch_page(sec_url)
            if sec_html:
                sec_text = clean_html(sec_html)
                s_cnpj, s_email, s_phone = extract_data_from_text(sec_text)
                
                if s_cnpj and not cnpj:
                    cnpj = s_cnpj
                if s_email and not email:
                    email = s_email
                if s_phone and not phone:
                    phone = s_phone
                    
                # Se achou tudo, pode parar
                if cnpj and email and phone:
                    break

    # Sanitizar CNPJ para remover pontuações extras
    if cnpj:
        cnpj_cleaned = re.sub(r'\D', '', cnpj)
        if len(cnpj_cleaned) == 14:
            supplier["cnpj"] = cnpj_cleaned
            print(f"   ✅ CNPJ Encontrado: {cnpj_cleaned}")
            
    if email:
        supplier["email"] = email
        print(f"   📧 E-mail Encontrado: {email}")
        
    if phone:
        supplier["telefone"] = phone
        print(f"   📞 Telefone Encontrado: {phone}")
        
    return supplier

def main():
    print("🚀 Iniciando Scraper de Enriquecimento Automático (POP_04)...")
    suppliers = load_suppliers()
    
    if not suppliers:
        print("⚠️ Nenhum fornecedor na lista de busca inicial para enriquecer.")
        return
        
    enriched_list = []
    for s in suppliers:
        enriched_s = scrape_supplier(s)
        enriched_list.append(enriched_s)
        
    save_scraped_results(enriched_list)
    print("\n🏁 Fim da execução do Scraper de Sites!")

if __name__ == "__main__":
    main()
