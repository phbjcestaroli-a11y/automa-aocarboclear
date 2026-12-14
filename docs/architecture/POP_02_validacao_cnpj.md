# POP_02 — Procedimento de Validação Oficial de CNPJ via BrasilAPI

---

## 📌 1. Objetivo
Tomar os CNPJs brutos descobertos no scraping ou informados manualmente e consultar a base oficial da Receita Federal (via BrasilAPI) para consolidar a localização real do fornecedor, Razão Social oficial e atestar se a empresa está ativa e regular.

---

## 📥 2. Entradas do Processo
*   O CNPJ numérico bruto de 14 dígitos extraído do site.

---

## ⚙️ 3. Integração com a API (BrasilAPI)
1. **Sanitização da Entrada:** Remover todos os caracteres não numéricos (pontos, barras, traços) do CNPJ, mantendo estritamente os 14 algarismos.
2. **Consumo do Endpoint:** Fazer uma requisição GET HTTPS para:
    `https://brasilapi.com.br/api/cnpj/v1/{cnpj}`
3. **Mapeamento de Dados Públicos Extraídos:**
    *   `razao_social` / `nome_fantasia`: Nome legal e comercial da empresa.
    *   `situacao_cadastral`: Código da situação cadastral (deve ser `2` para **ATIVA**).
    *   `descricao_situacao_cadastral`: Texto explicativo (ex: `ATIVA`).
    *   `municipio` / `uf`: Cidade e Estado oficiais de registro da empresa.
    *   `cnae_fiscal_descricao`: Ramo de atividade registrado (ex: `Comércio atacadista de equipamentos de proteção individual`).
    *   `opcao_pelo_simples`: Informação se a empresa opta pelo Simples Nacional.

---

## 🛡️ 4. Tratamento de Casos de Borda e Erros
*   **CNPJ Inválido ou Inexistente (HTTP 404):** Descartar o fornecedor ou marcá-lo como "Cadastro Inválido" para auditoria manual.
*   **Situação Cadastral Inativa/Inapta:** Empresas com situação cadastral diferente de **ATIVA** devem ser banidas/eliminadas imediatamente da lista de fornecedores elegíveis.
*   **Rate Limit da API (HTTP 429):** O sistema deve aguardar 2 segundos (sleep) e fazer mais 1 tentativa. Caso falhe, deve rodar o endpoint alternativo ou registrar o erro no log para execução posterior.

---

## 📤 5. Saída do Processo
Arquivo JSON consolidador definitivo salvo em `.tmp/enriched_suppliers.json` pronto para ser ranqueado pelo algoritmo de pontuação.
