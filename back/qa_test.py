"""
QA Tester — CARBO CLEAR | Módulo de Fornecedores
Usa Playwright para:
  1. Abrir o app, entrar em Demo Mode
  2. Buscar um produto real
  3. Capturar os links dos resultados
  4. Abrir cada link e verificar se tem preço visível e produto correto
"""
import asyncio
import json
import re
import sys
from playwright.async_api import async_playwright

APP_URL = "http://localhost:3000"
PRODUCT  = "capacete de segurança"   # produto de teste

PRICE_RE = re.compile(
    r'R\$\s*[\d.,]+|'           # R$ 99,90
    r'[\d]{1,4}[,.][\d]{2}'     # 99,90 / 99.90
)

async def check_supplier_link(page, url: str, product_name: str) -> dict:
    """Abre a URL e verifica se tem preço e menção ao produto."""
    result = {"url": url, "accessible": False, "has_price": False, "has_product": False, "price_found": None, "verdict": "❌ REPROVADO"}
    try:
        resp = await page.goto(url, timeout=15000, wait_until="domcontentloaded")
        if resp and resp.status < 400:
            result["accessible"] = True
        await page.wait_for_timeout(2000)

        text = (await page.inner_text("body")).lower()

        # 1) Verifica preço
        prices = PRICE_RE.findall(await page.inner_text("body"))
        if prices:
            result["has_price"] = True
            result["price_found"] = prices[0]

        # 2) Verifica menção ao produto (palavras-chave)
        keywords = [w for w in product_name.lower().split() if len(w) > 3]
        if any(kw in text for kw in keywords):
            result["has_product"] = True

        # 3) Detecta se é só "pedir orçamento" / sem preço
        contact_only_signals = ["solicite orçamento", "solicitar cotação", "entre em contato para preço",
                                  "consulte-nos", "fale conosco para preço", "peça um orçamento",
                                  "sob consulta", "entre em contato"]
        is_contact_only = any(s in text for s in contact_only_signals) and not result["has_price"]

        if result["accessible"] and result["has_price"] and result["has_product"] and not is_contact_only:
            result["verdict"] = "✅ APROVADO"
        elif is_contact_only:
            result["verdict"] = "⚠️  APENAS COTAÇÃO (sem preço público)"
        elif not result["accessible"]:
            result["verdict"] = "❌ INACESSÍVEL"
        elif not result["has_price"]:
            result["verdict"] = "❌ SEM PREÇO VISÍVEL"
        elif not result["has_product"]:
            result["verdict"] = "⚠️  PRODUTO NÃO IDENTIFICADO"

    except Exception as e:
        result["verdict"] = f"❌ ERRO: {str(e)[:80]}"
    return result


async def main():
    print(f"\n{'='*60}")
    print("  🔍 QA TESTER — CARBO CLEAR | Módulo de Fornecedores")
    print(f"  Produto testado: {PRODUCT}")
    print(f"{'='*60}\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            locale="pt-BR"
        )
        page = await context.new_page()

        # ── FASE 1: Abre o app e entra em Demo Mode ───────────────
        print("📌 FASE 1 — Verificando acesso ao app...")
        await page.goto(APP_URL, wait_until="networkidle")
        await page.screenshot(path="qa_01_login.png")

        # Clica em Demo Mode
        demo_btn = page.locator("#btnDemoMode")
        if await demo_btn.count() > 0:
            await demo_btn.click()
            await page.wait_for_timeout(1000)
            print("   ✅ Entrou em Demo Mode com sucesso")
        else:
            print("   ❌ Botão Demo não encontrado! Abortando.")
            await browser.close()
            return

        await page.screenshot(path="qa_02_dashboard.png")
        print("   ✅ Dashboard carregado")

        # ── FASE 2: Faz uma busca real ────────────────────────────
        print(f"\n📌 FASE 2 — Fazendo busca por: '{PRODUCT}'...")
        product_input = page.locator(".product-input").first
        await product_input.fill(PRODUCT)

        search_btn = page.locator("#btnSearch")
        await search_btn.click()
        print("   ⏳ Aguardando resultados (pode levar até 2 min)...")

        # Aguarda até os cards aparecerem ou timeout de 3min
        try:
            await page.wait_for_selector(".supplier-card", timeout=180000)
            await page.wait_for_timeout(2000)
            print("   ✅ Resultados carregados!")
        except Exception:
            print("   ⚠️  Timeout aguardando resultados. Capturando estado atual...")

        await page.screenshot(path="qa_03_results.png")

        # ── FASE 3: Coleta os links dos cards ─────────────────────
        print(f"\n📌 FASE 3 — Coletando links dos resultados...")
        cards = await page.query_selector_all(".supplier-card")
        print(f"   📦 Total de cards encontrados: {len(cards)}")

        links = []
        for card in cards:
            # Pega o botão "Acessar Oferta ↗"
            anchors = await card.query_selector_all("a[href]")
            for a in anchors:
                href = await a.get_attribute("href")
                text = (await a.inner_text()).strip()
                if href and href.startswith("http") and "Acessar Oferta" in text:
                    links.append(href)

        print(f"   🔗 Links únicos coletados: {len(links)}")

        # ── FASE 4: QA — Abre cada link e verifica ───────────────
        print(f"\n📌 FASE 4 — QA: Verificando cada link individualmente...\n")
        link_page = await context.new_page()
        qa_results = []

        for i, url in enumerate(links):
            print(f"   [{i+1}/{len(links)}] Testando: {url[:70]}...")
            result = await check_supplier_link(link_page, url, PRODUCT)
            qa_results.append(result)
            print(f"         Acessível  : {'Sim' if result['accessible'] else 'Não'}")
            print(f"         Tem preço  : {'Sim → ' + str(result['price_found']) if result['has_price'] else 'NÃO'}")
            print(f"         Tem produto: {'Sim' if result['has_product'] else 'NÃO'}")
            print(f"         Veredicto  : {result['verdict']}\n")

        await link_page.close()
        await browser.close()

        # ── FASE 5: Relatório Final ───────────────────────────────
        print(f"\n{'='*60}")
        print("  📊 RELATÓRIO FINAL DO QA")
        print(f"{'='*60}")
        approved  = [r for r in qa_results if "APROVADO" in r["verdict"]]
        rejected  = [r for r in qa_results if "REPROVADO" in r["verdict"] or "INACESSÍVEL" in r["verdict"] or "SEM PREÇO" in r["verdict"]]
        contact_only = [r for r in qa_results if "COTAÇÃO" in r["verdict"]]

        print(f"\n  ✅ Aprovados (preço + produto): {len(approved)}")
        for r in approved:
            print(f"     → {r['url'][:70]}  [{r['price_found']}]")

        print(f"\n  ⚠️  Apenas cotação (sem preço): {len(contact_only)}")
        for r in contact_only:
            print(f"     → {r['url'][:70]}")

        print(f"\n  ❌ Reprovados / inacessíveis: {len(rejected)}")
        for r in rejected:
            print(f"     → {r['url'][:70]}  [{r['verdict']}]")

        print(f"\n{'='*60}")
        print(f"  CONCLUSÃO: {len(approved)} de {len(qa_results)} links têm preço e produto válidos.")
        print(f"  Screenshots salvas: qa_01_login.png, qa_02_dashboard.png, qa_03_results.png")
        print(f"{'='*60}\n")

        # Salva relatório JSON
        with open("qa_report.json", "w", encoding="utf-8") as f:
            json.dump({"produto": PRODUCT, "total": len(qa_results), "resultados": qa_results}, f, ensure_ascii=False, indent=2)
        print("  📄 Relatório salvo em: qa_report.json\n")

if __name__ == "__main__":
    asyncio.run(main())
