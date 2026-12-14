# POP_01 — Procedimento de Busca de Fornecedores por Produto

---

## 📌 1. Objetivo
Mapear fornecedores potenciais para um produto de referência, coletando dados brutos da internet e formatando-os em uma estrutura determinística de dados.

---

## 📥 2. Entradas do Processo
O motor de busca aceita os seguintes parâmetros de entrada:

| Campo | Tipo | Descrição | Exemplo |
|---|---|---|---|
| `produto` | String | Nome ou descrição técnica do produto | `"Bota PVC bico composite CA 46877"` |
| `regiao` | String | Região geográfica alvo para busca | `"ABC Paulista"` |
| `preco_referencia` | Float | Preço de referência pago atualmente | `99.90` |

---

## ⚙️ 3. Lógica de Pesquisa (Serper.dev)
1. O motor deve formular **3 consultas diferentes** no Google para garantir uma ampla coleta de dados:
    *   `"fornecedores [produto]"`
    *   `"distribuidor [produto] atacado"`
    *   `"comprar [produto] [regiao]"`
2. Limitar cada busca para o território do Brasil (`gl: br`, `hl: pt-br`).
3. Coletar até **10 resultados orgânicos** por consulta.
4. Unificar os resultados, removendo duplicidades baseadas na URL do domínio principal.

---

## 🧠 4. Processamento Cognitivo (OpenAI GPT-4o-mini)
Os resultados orgânicos unificados (Título, Link, Snippet) são enviados para a OpenAI com o seguinte objetivo:
*   Identificar se a página de fato representa um **fornecedor real** (descartar portais de notícias, artigos de blog ou concorrentes).
*   Extrair o **Nome da Empresa**.
*   Extrair o **CNPJ** se estiver exposto no snippet.
*   Extrair a **Cidade e Estado** da empresa se indicado.
*   Justificar por que a empresa foi incluída.

### 📋 JSON Schema de Saída Exigido da IA (Structured Outputs):
```json
{
  "tipo": "object",
  "properties": {
    "fornecedores": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "nome": { "type": "string" },
          "cnpj": { "type": ["string", "null"] },
          "site": { "type": "string" },
          "cidade": { "type": ["string", "null"] },
          "estado": { "type": ["string", "null"] },
          "confianca_score": { "type": "integer", "description": "Score de 1 a 10 se a empresa de fato vende o produto" },
          "justificativa": { "type": "string" }
        },
        "required": ["nome", "cnpj", "site", "cidade", "estado", "confianca_score", "justificativa"]
      }
    }
  },
  "required": ["fornecedores"]
}
```

---

## 🛡️ 5. Tratamento de Casos de Borda
*   **Nenhum resultado retornado:** Retornar erro descritivo sugerindo simplificação da busca do produto.
*   **Múltiplos links do mesmo domínio:** Unificar sob o domínio principal para não gastar tokens com páginas internas desnecessárias.
*   **Sites de varejo geral (Mercado Livre, Shopee, Amazon):** Serão descartados automaticamente no prompt da IA, priorizando distribuidores industriais (B2B).

---

## 📤 6. Saída do Processo
Um arquivo JSON contendo a lista limpa de fornecedores potenciais salvo temporariamente em `.tmp/search_results.json`.
