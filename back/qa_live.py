"""
QA Live — Abre o Chrome VISÍVEL e testa o app em tempo real.
Mantém o browser aberto para inspeção manual.
"""
import asyncio
from playwright.async_api import async_playwright

APP_URL = "http://localhost:3000"

async def main():
    async with async_playwright() as p:
        print("🚀 Abrindo Chrome...")
        browser = await p.chromium.launch(
            headless=False,
            slow_mo=800,
            args=["--start-maximized"]
        )
        ctx = await browser.new_context(no_viewport=True, locale="pt-BR")
        page = await ctx.new_page()

        # 1. Abre o app
        print(f"📍 Navegando para {APP_URL}...")
        await page.goto(APP_URL, wait_until="networkidle")
        await page.wait_for_timeout(1500)
        print("   ✅ Login screen carregada")

        # 2. Entra em Demo Mode
        print("🎭 Clicando em 'Acesso de Demonstração'...")
        await page.click("#btnDemoMode")
        await page.wait_for_timeout(1500)
        print("   ✅ Dashboard aberto")

        # 3. Preenche o campo de produto
        produto = "capacete de segurança"
        print(f"⌨️  Digitando produto: '{produto}'...")
        await page.fill(".product-input", produto)
        await page.wait_for_timeout(800)

        # 4. Clica em buscar
        print("🔍 Clicando em 'Mapear Menores Preços'...")
        await page.click("#btnSearch")

        # 5. Aguarda resultados
        print("⏳ Aguardando resultados (máx. 3 min)...")
        try:
            await page.wait_for_selector(".supplier-card", timeout=180000)
            cards = await page.query_selector_all(".supplier-card")
            print(f"\n✅ {len(cards)} card(s) encontrado(s)!")
            
            # Lê o texto de cada card
            for i, card in enumerate(cards):
                text = await card.inner_text()
                lines = [l.strip() for l in text.split("\n") if l.strip()][:5]
                print(f"\n  Card {i+1}:")
                for line in lines:
                    print(f"    {line}")
        except Exception as e:
            print(f"\n⚠️  Sem resultados ou erro: {e}")

        print("\n\n🔓 Browser aberto — inspecione à vontade. Pressione CTRL+C para fechar.")
        # Mantém aberto por 15 minutos
        await page.wait_for_timeout(900000)
        await browser.close()

asyncio.run(main())
