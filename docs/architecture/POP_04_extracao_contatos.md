# POP_04 — Procedimento de Extração de Contatos e CNPJ via Scraping

---

## 📌 1. Objetivo
Acessar os sites dos fornecedores identificados no motor de busca e varrer o conteúdo público para extrair CNPJs, e-mails e telefones de contato/WhatsApp.

---

## 📥 2. Entradas do Processo
O script consome o arquivo [.tmp/search_results.json](file:///Users/pedrocestaroli/Documents/ANTIGRAVITY/CARBO%20CLEAR/MODULO%20DE%20FORNECEDORES/.tmp/search_results.json).

---

## ⚙️ 3. Política de Rastreamento (Scraping)
1. **Conexão Segura:** Fazer requisições HTTP com cabeçalhos realistas (`User-Agent` de navegador comum) para evitar bloqueios de servidores WAF.
2. **Varredura Multifásica:**
    *   **Fase 1 (Homepage):** Baixar o HTML da página inicial do fornecedor. Se o CNPJ, e-mail ou telefone forem encontrados lá (geralmente no rodapé), a extração para este fornecedor é concluída.
    *   **Fase 2 (Páginas Secundárias):** Se não encontrar na home, identificar links internos com as palavras-chave `"contato"`, `"fale-conosco"`, `"quem-somos"`, `"sobre"`, `"politica"` ou `"termos"`. Acessar até 2 páginas secundárias para buscar os dados.
3. **Timeout Rígido:** Definir timeout de no máximo **5 segundos** por página para garantir que o script seja extremamente veloz.

---

## 🔍 4. Algoritmos de Extração (Expressões Regulares)

Para garantir máxima velocidade e zero custo, utilizaremos regex (Expressões Regulares) compiladas antes de recorrer a qualquer IA:

*   **CNPJ:** `\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}` (Formato clássico com pontos/barra/traço) ou `\d{14}` (Formato bruto numérico).
*   **E-mail:** `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`
*   **Telefones/WhatsApp:** `(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}-?\d{4}`

---

## 🛡️ 5. Tratamento de Erros e Casos de Borda
*   **Bloqueio HTTP (403, 404, 500):** O script deve ignorar o erro silenciosamente, marcar as informações como `null` e prosseguir para o próximo fornecedor da lista.
*   **Múltiplos CNPJs no mesmo site:** Capturar o primeiro CNPJ válido encontrado na varredura.
*   **Falta de CNPJ:** Caso nenhum CNPJ seja extraído por regex, o campo é mantido como `null`, forçando a identificação futura manual ou via chatbot.

---

## 📤 6. Saída do Processo
Os resultados enriquecidos de scraping são salvos temporariamente na mesma estrutura de dados, preenchendo os campos de CNPJ que estavam nulos.
