"""
Pipeline Orquestrador — CARBO CLEAR | Módulo de Fornecedores
Recebe um nome de produto e executa todo o pipeline:
  1. Busca no Google via Serper com queries híbridas (ABC + SP)
  2. Raspagem concorrente via Jina Reader e extração com OpenAI GPT-4o-mini
  3. Extração de preços unitários, estoque, contatos e localização
Retorna JSON para o stdout (lido pelo server.js)
"""
import sys
import os
import json
import re
import ssl
import http.client
import urllib.request
from urllib.parse import urlparse
import concurrent.futures

ssl_context = ssl._create_unverified_context()

# ─── Carregar .env ───────────────────────────────────────────
def load_env():
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    env_vars = {}
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env_vars[key.strip()] = val.strip()
    return env_vars

# ─── STEP 1 · Busca Serper (Google) — forçado para região SP ──
def search_serper(query, api_key):
    conn = http.client.HTTPSConnection("google.serper.dev")
    payload = json.dumps({
        "q": query,
        "gl": "br",
        "hl": "pt-br",
        "num": 10,
        "location": "São Paulo, São Paulo, Brazil"
    })
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    try:
        conn.request("POST", "/search", payload, headers)
        res = conn.getresponse()
        if res.status == 200:
            return json.loads(res.read().decode("utf-8")).get("organic", [])
        return []
    except Exception:
        return []

def deduplicate(results):
    seen = set()
    out = []
    # Domínios que nunca têm preço público ou não são úteis para compra direta
    ignored = [
        "youtube", "instagram", "facebook", "wikipedia", "jusbrasil",
        "tiktok", "reclameaqui", "jus.com.br",
        "olx.com.br",          # Marketplace de usados — inacessível via scrape
        "buscape.com.br",      # Comparador de preço, não vende diretamente  
        "zoom.com.br",         # Comparador de preço, não vende diretamente
        "precobaixo.com.br",   # Comparador
        "gov.br",              # Governo
        "blogspot", "wordpress.com",
    ]
    # Mercado Livre sempre na frente (tem preço garantido)
    ml_results = [r for r in results if "mercadolivre" in r.get("link", "")]
    other_results = [r for r in results if "mercadolivre" not in r.get("link", "")]
    
    for item in ml_results + other_results:
        url = item.get("link", "")
        domain = urlparse(url).netloc
        if not domain or domain in seen:
            continue
        if any(x in domain for x in ignored):
            continue
        seen.add(domain)
        out.append({"title": item.get("title"), "link": url, "snippet": item.get("snippet", "")})
    return out


# ─── STEP 2 · Extração IA por Página (OpenAI) ──────────────────────────
def extract_page_data_ai(content, product_name, url, openai_key):
    conn = http.client.HTTPSConnection("api.openai.com")
    system_prompt = (
        "Você é um robô de QA de compras da CARBO CLEAR. Sua missão é extrair dados de páginas de e-commerce que vendem o produto buscado.\n"
        "REGRAS ABSOLUTAS (sem exceções):\n"
        "1. Se a página NÃO mostrar um preço numérico explícito em R$ no corpo da página (ex: R$ 49,90), defina preco=null e disponivel=false.\n"
        "2. Páginas que pedem para 'entrar em contato', 'solicitar orçamento', 'fale conosco', 'sob consulta' ou 'pedir cotação' NÃO têm preço público — retorne preco=null.\n"
        "3. Páginas de blog, notícia, guia, catálogo sem preço, artigo ou YouTube retorne preco=null.\n"
        "4. Só defina disponivel=true se existir preço numérico visível E o produto estiver em estoque (sem mensagem de 'esgotado', 'indisponível' ou 'avise-me').\n"
        "5. Identifique se o produto é vendido individualmente ou em kit/caixa/conjunto:\n"
        "   - Se for produto INDIVIDUAL: tipo_preco='unitario', quantidade_por_embalagem=1, preco_unitario=preco.\n"
        "   - Se for KIT com quantidade CONHECIDA (ex: 'kit 6 unidades', 'caixa com 10', 'par'): tipo_preco='kit', quantidade_por_embalagem=N, preco_unitario=preco/N. 'Par' = 2.\n"
        "   - Se for KIT com quantidade DESCONHECIDA (ex: 'kit de EPIs', 'caixa de óculos' sem número explícito): tipo_preco='kit', quantidade_por_embalagem=null, preco_unitario=null.\n"
        "   - NÃO invente quantidades. Se não estiver explícito na página, use quantidade_por_embalagem=null.\n"
        "6. Extraia o nome exato do produto anunciado e o nome do fornecedor/loja.\n"
        "7. Extraia E-mail e Telefone comerciais se visíveis. Se não houver, retorne null.\n"
        "8. Identifique Cidade e Estado da empresa. Se não encontrar, retorne null.\n"
        "9. Defina entrega_abc=true se for e-commerce nacional ou se mencionar entrega em SP/ABC Paulista."
    )
    user_content = f"URL do Produto: {url}\nProduto Buscado: {product_name}\n\nConteúdo da Página:\n{content}"
    
    schema = {
        "name": "product_page_extraction", "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "fornecedor_nome": {"type": "string"},
                "produto_nome": {"type": "string"},
                "preco": {"type": ["number", "null"]},
                "tipo_preco": {"type": "string", "enum": ["unitario", "kit"]},
                "quantidade_por_embalagem": {"type": ["integer", "null"]},
                "preco_unitario": {"type": ["number", "null"]},
                "disponivel": {"type": "boolean"},
                "email": {"type": ["string", "null"]},
                "telefone": {"type": ["string", "null"]},
                "cidade": {"type": ["string", "null"]},
                "estado": {"type": ["string", "null"]},
                "entrega_abc": {"type": "boolean"},
                "justificativa": {"type": "string"}
            },
            "required": [
                "fornecedor_nome", "produto_nome", "preco", "tipo_preco",
                "quantidade_por_embalagem", "preco_unitario", "disponivel",
                "email", "telefone", "cidade", "estado", "entrega_abc", "justificativa"
            ],
            "additionalProperties": False
        }
    }
    
    payload = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "response_format": {"type": "json_schema", "json_schema": schema},
        "temperature": 0.1
    })

    try:
        conn.request("POST", "/v1/chat/completions", payload,
                     {"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"})
        res = conn.getresponse()
        data = res.read().decode("utf-8")
        if res.status == 200:
            content_str = json.loads(data)["choices"][0]["message"]["content"]
            return json.loads(content_str)
        return None
    except Exception:
        return None

def _fetch_html(url, headers, timeout=8.0):
    """Baixa o conteúdo usando Jina Reader (r.jina.ai) para bypassar Cloudflare e ler SPAs. Retorna Markdown/HTML."""
    env = load_env()
    jina_key = env.get("JINA_API_KEY", "")
    
    jina_url = "https://r.jina.ai/" + url
    jina_headers = headers.copy()
    if jina_key:
        jina_headers["Authorization"] = f"Bearer {jina_key}"
        
    try:
        req = urllib.request.Request(jina_url, headers=jina_headers)
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_context) as response:
            data = response.read().decode('utf-8', errors='ignore')
            if data:
                return data
    except Exception:
        pass # Falhou no Jina, cai pro fallback

    # Fallback normal
    for current_url in [url, url.replace("https://", "http://")]:
        try:
            req = urllib.request.Request(current_url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout, context=ssl_context) as response:
                data = response.read().decode('utf-8', errors='ignore')
                if data:
                    return data
        except Exception:
            continue
    return ""

def _extract_footer_html(html):
    """Isola o conteúdo dentro da tag <footer> para priorizar dados do rodapé."""
    footer_match = re.search(r'<footer[^>]*>(.*?)</footer>', html, re.DOTALL | re.IGNORECASE)
    if footer_match:
        return footer_match.group(1)
    cutoff = int(len(html) * 0.75)
    return html[cutoff:]

def scrape_website_contacts(url):
    if not url:
        return None, None, None, None

    url = url.strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"

    email_regex = re.compile(r'[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-.]{2,}')
    phone_regex = re.compile(
        r'(?:\+55[\s\-]?)?'             # +55 opcional
        r'\(?0?([1-9][0-9])\)?'        # DDD (2 dígitos)
        r'[\s\-\.]?'
        r'(9?\d{4})[\s\-\.]?(\d{4})' # número
    )
    phone_0800 = re.compile(r'0800[\s\-\.]?\d{3}[\s\-\.]?\d{4}')

    cnpj_regex = re.compile(
        r'\b(\d{2})[.\-\s]?(\d{3})[.\-\s]?(\d{3})[/\-\s]?(\d{4})[\-\s]?(\d{2})\b'
    )
    address_regex = re.compile(
        r'(?:Rua|Av\.|Avenida|Alameda|Travessa|Praça|Rod\.|Rodovia|Estrada|R\.)'
        r'[^<\n\r]{5,120}',
        re.IGNORECASE
    )

    def _is_valid_address(text):
        bad = ['"', '{', '}', '[', ']', '=>', 'loader_text', 'submenu',
               'artigo', 'código penal', 'direito autoral', 'Loading', 'function(']
        low = text.lower()
        if any(b.lower() in low for b in bad):
            return False
        if not re.search(r'\d', text):
            return False
        return True

    user_agent = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    pages_to_try = [
        url,
        base_url + "/contato",
        base_url + "/contato.html",
        base_url + "/fale-conosco",
        base_url + "/sobre",
    ]

    all_emails = []
    all_phones = []
    footer_emails = []
    footer_phones = []
    found_cnpj = None
    found_address = None

    def _strip_tags(text):
        return re.sub(r'<[^>]+>', ' ', text)

    for page_url in pages_to_try:
        html_or_md = _fetch_html(page_url, user_agent, timeout=4.0)
        if not html_or_md:
            continue

        footer_html = _extract_footer_html(html_or_md)
        footer_text = _strip_tags(footer_html)

        for e in email_regex.findall(footer_html):
            e_l = e.lower()
            if not any(x in e_l for x in ['.png','.jpg','.gif','.svg','.woff','.css','.js','sentry','wix','example']):
                footer_emails.append(e)

        for m in phone_regex.findall(footer_html):
            ddd, part1, part2 = m
            if ddd and part1 and part2:
                footer_phones.append(f"({ddd}) {part1}-{part2}")
        for m in phone_0800.findall(footer_html):
            footer_phones.append(m)

        if not found_cnpj:
            for m in cnpj_regex.findall(footer_text):
                raw = ''.join(m)
                if len(raw) == 14:
                    found_cnpj = f"{raw[:2]}.{raw[2:5]}.{raw[5:8]}/{raw[8:12]}-{raw[12:14]}"
                    break

        if not found_address:
            addr_matches = [m for m in address_regex.findall(footer_text) if _is_valid_address(m)]
            if addr_matches:
                found_address = max(addr_matches, key=len).strip()

        full_text = _strip_tags(html_or_md)
        for e in email_regex.findall(html_or_md):
            e_l = e.lower()
            if not any(x in e_l for x in ['.png','.jpg','.gif','.svg','.woff','.css','.js','sentry','wix','example']):
                all_emails.append(e)

        for m in phone_regex.findall(html_or_md):
            ddd, part1, part2 = m
            if ddd and part1 and part2:
                all_phones.append(f"({ddd}) {part1}-{part2}")
        for m in phone_0800.findall(html_or_md):
            all_phones.append(m)

        if not found_cnpj:
            for m in cnpj_regex.findall(full_text):
                raw = ''.join(m)
                if len(raw) == 14:
                    found_cnpj = f"{raw[:2]}.{raw[2:5]}.{raw[5:8]}/{raw[8:12]}-{raw[12:14]}"
                    break

        if not found_address:
            addr_matches = [m for m in address_regex.findall(full_text) if _is_valid_address(m)]
            if addr_matches:
                found_address = max(addr_matches, key=len).strip()

        if footer_emails or footer_phones:
            break

    candidate_emails = footer_emails + all_emails
    candidate_phones = footer_phones + all_phones

    seen_e = set(); unique_emails = []
    for e in candidate_emails:
        if e.lower() not in seen_e:
            seen_e.add(e.lower()); unique_emails.append(e)

    seen_p = set(); unique_phones = []
    for p in candidate_phones:
        clean = re.sub(r'\D', '', p)
        if clean not in seen_p and len(clean) >= 10:
            seen_p.add(clean); unique_phones.append(p)

    best_email = None
    for e in unique_emails:
        if any(x in e.lower() for x in ['vendas','comercial','contato','sac','atendimento']):
            best_email = e
            break
    if not best_email and unique_emails:
        best_email = unique_emails[0]

    SP_DDDS = {"11","12","13","14","15","16","17","18","19"}
    best_phone = None
    for p in unique_phones:
        ddd = re.search(r'\((\d{2})\)', p)
        if ddd and ddd.group(1) in SP_DDDS:
            best_phone = p
            break
    if not best_phone and unique_phones:
        best_phone = unique_phones[0]

    return best_email, best_phone, found_cnpj, found_address

# ─── MAIN ────────────────────────────────────────────────────
def run(product_name):
    env = load_env()
    serper_key = env.get("SERPER_API_KEY", "")
    openai_key = env.get("OPENAI_API_KEY", "")

    if not serper_key or not openai_key:
        return {"error": "Chaves de API não configuradas no .env"}

    # ── Extrai número CA se presente no nome do produto (aumenta precisão) ──
    ca_match = re.search(r'CA[\s-]?(\d{4,6})', product_name, re.IGNORECASE)
    ca_number = ca_match.group(0).replace(' ', '').upper() if ca_match else None
    
    # Nome limpo sem o CA (evita travar buscas se o CA for inválido ou temporário)
    clean_name = re.sub(r'CA[\s-]?\d{4,6}', '', product_name, flags=re.IGNORECASE).strip()
    clean_name = re.sub(r'\s+', ' ', clean_name)

    # Step 1 — Busca pelo nome exato do produto em 3 fontes
    query = ca_number if ca_number else product_name

    r1 = search_serper(f'{query} comprar preço R$', serper_key)
    r2 = search_serper(f'site:mercadolivre.com.br {query}', serper_key)
    r3 = search_serper(f'site:shopee.com.br {query}', serper_key)

    all_results = r1 + r2 + r3

    # ── Advogado do diabo: prioriza snippets que já mencionam "R$" (têm preço visível) ──
    import re as _re
    price_in_snippet = lambda r: bool(_re.search(r'R\$\s*[\d.,]+', r.get('snippet', '')))
    all_results.sort(key=lambda r: (0 if price_in_snippet(r) else 1))

    organic = deduplicate(all_results)

    if not organic:
        return {"error": "Sem resultados no Google para este produto"}

    # Buscamos até 12 candidatos para ter margem após filtrar os sem preço
    targets = organic[:12]
    suppliers = []

    # Step 2 — Raspagem e Extração de Páginas Concorrente (Paralelo)
    def process_single_result(item):
        url = item.get("link")
        user_agent = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        # Baixa via Jina
        content = _fetch_html(url, user_agent, timeout=5.0)
        if not content:
            content = f"Título: {item.get('title')}\nResumo: {item.get('snippet')}"
            
        # Extrai com OpenAI
        extracted = extract_page_data_ai(content[:15000], product_name, url, openai_key)
        if extracted:
            extracted["link_fonte"] = url
            # Fallback de contatos usando regex do scraper nativo
            if not extracted.get("email") or not extracted.get("telefone"):
                sc_email, sc_phone, sc_cnpj, sc_address = scrape_website_contacts(url)
                if sc_email and not extracted.get("email"):
                    extracted["email"] = sc_email
                if sc_phone and not extracted.get("telefone"):
                    extracted["telefone"] = sc_phone
                if sc_cnpj and not extracted.get("cnpj"):
                    extracted["cnpj"] = sc_cnpj
                if sc_address and not extracted.get("cidade"):
                    extracted["endereco_site"] = sc_address
            return extracted
        return None

    # ThreadPool para rodar em paralelo (máximo de 10 conexões simultâneas)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(process_single_result, item): item for item in targets}
        for future in concurrent.futures.as_completed(futures):
            try:
                res = future.result()
                if res:
                    suppliers.append(res)
            except Exception:
                pass

    if not suppliers:
        return {"error": "A IA não conseguiu extrair ofertas válidas deste produto."}

    # ── FILTRO QA: apenas fornecedores com preço real e disponíveis ──
    # Descarta qualquer site que retornou preco=null (sob consulta, blog, etc)
    with_price = [s for s in suppliers if s.get("preco") is not None and s.get("disponivel") is True]

    # Se nenhum tem preço + disponível, aceita só os que têm preço (mesmo sem garantia de estoque)
    if not with_price:
        with_price = [s for s in suppliers if s.get("preco") is not None]

    # Se ainda não tem nenhum com preço, retorna erro claro
    if not with_price:
        return {"error": "Nenhum fornecedor encontrou este produto com preço público listado. Todos os sites encontrados exigem orçamento por contato."}

    # Ordena por menor preço unitário (kit com qtd conhecida usa preco_unitario, demais usam preco)
    def sort_key(s):
        pu = s.get("preco_unitario")
        return pu if pu is not None else s.get("preco", 9999)
    with_price.sort(key=sort_key)
    top3 = with_price[:3]

    return {"produto": product_name, "fornecedores_brutos": top3}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Nome do produto não informado"}))
        sys.exit(1)
    product = " ".join(sys.argv[1:])
    result = run(product)
    print(json.dumps(result, ensure_ascii=False))
