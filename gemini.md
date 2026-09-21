# 🏛️ gemini.md — Constituição do Projeto
## Módulo de Fornecedores | CARBO CLEAR × Fluxo.AI

**Status:** ✅ FASE V — Visão CONCLUÍDA → 🟡 FASE L em preparação
**Última atualização:** 2026-05-12

---

## 📌 Contexto do Contrato

| Campo | Valor |
|---|---|
| Contratado | Pedro Henrique Bueno Janotti Cestaroli (CNPJ: 66.736.783/0001-84) |
| Contratante | CARBO CLEAR (CNPJ: 44.104.375/0001-77) |
| Módulo | Fornecedores |
| Entregável | Web app: pesquisa de fornecedores por peça/produto, funil TOP 5, filtro fiscal |
| Integração | Chatbot WhatsApp (fase futura) |

---

## ✅ Respostas de Descoberta (Fase V — CONFIRMADAS)

| # | Pergunta | Resposta |
|---|---|---|
| 1 | Estrela Guia | **Uso interno** da CARBO CLEAR — sem login público |
| 2 | Categoria inicial | **EPI** (Equipamentos de Proteção Individual) |
| 3 | Integrações/APIs | A contratar juntos na Fase L |
| 4 | Payload adicional | Botão de WhatsApp para contato direto (fase futura) |
| 5 | Regras de ranking | Reviews Google + sites + preço + proximidade geográfica (ABC Paulista) |

**Região de referência:** ABC Paulista (Santo André, São Bernardo do Campo, São Caetano do Sul)

---

## 📦 Categoria Inicial: EPI

### Produtos reais extraídos do Pedido N2026000177 (ARICAN):

| Código | Produto | Marca Atual | Preço Unit. | Qtde |
|---|---|---|---|---|
| 46877 | Bota PVC Forrada Preta Cano Longo Bico Composite Eletricista | CARBO | R$99,90 | 4 |
| 38753 | Botina Elástico Bico Composite Couro Solado PU | CARTOM | R$75,80 | 8 |
| 31519 | Luva Fibra Sintética Cinza Resistente a Corte TAM G | ULTRATECH | R$21,65 | 30 |
| 9722 | Óculos de Segurança Policarb Incolor Armação Nylon Regulável | DANNY | R$4,75 | 10 |

> **Fornecedor atual:** ARICAN EQUIPAMENTOS (CNPJ: 72.804.057/0002-35) — será usado como **benchmark de preço** no ranking.

---

## 🧠 Esquema de Dados (Data Schema) — ✅ CONFIRMADO

### Input
```json
{
  "produto": "string",           // ex: "bota PVC cano longo CA 46877"
  "categoria": "EPI",            // categoria confirmada para v1
  "regiao_referencia": "ABC Paulista",
  "preco_referencia": 99.90,     // preço atual pago — base para comparação
  "filtros": {
    "excluir_devedores_pgfn": true,
    "apenas_cnpj_ativo": true,
    "avaliar_reclamacoes_reclame_aqui": true,
    "raio_km": 150               // raio máximo de busca a partir do ABC
  }
}
```

### Output (Payload — TOP 5 Fornecedores)
```json
{
  "produto_pesquisado": "string",
  "data_pesquisa": "ISO8601",
  "fornecedores": [
    {
      "rank": 1,
      "razao_social": "string",
      "nome_fantasia": "string",
      "cnpj": "string",
      "situacao_cadastral": "ATIVA|INAPTA|SUSPENSA",
      "pgfn_limpo": true,
      "simples_nacional": true,
      "endereco": {
        "cidade": "string",
        "estado": "string",
        "cep": "string"
      },
      "contatos": {
        "telefone": ["string"],
        "email": ["string"],
        "whatsapp": "string|null",
        "site": "string|null"
      },
      "score_total": 85,
      "justificativa": "string"
    }
  ]
}
```

---

## 📐 Regras Arquiteturais (Invariantes)

1. **Nunca chamar API sem antes validar CNPJ ativo na Receita Federal.**
2. **Filtro PGFN é obrigatório** — fornecedores com dívida ativa na União são automaticamente descartados.
3. **Score de ranking** deve ser determinístico e auditável (não dependente de LLM para o cálculo final).
4. **Dados de contato** devem ser extraídos de fontes verificáveis (não inventados por LLM).
5. **Rate limiting:** Respeitar limites de todas as APIs públicas utilizadas.
6. **`.tmp/`** para todos os dados intermediários. Nunca persistir dados brutos na raiz do projeto.
7. **Preço de referência** vem da base de pedidos históricos da CARBO CLEAR — economia gerada deve ser calculada e exibida.
8. **Região primária:** ABC Paulista — fornecedores locais recebem bônus de pontuação.

---

## 🏆 Algoritmo de Ranking (Score 0–100)

| Critério | Peso | Fonte |
|---|---|---|
| Compliance fiscal (PGFN limpo + CNPJ ativo) | 30 pts | BrasilAPI + PGFN |
| Avaliação Google (estrelas) | 20 pts | Google Places API / SerpAPI |
| Preço vs. referência (quanto mais barato, melhor) | 25 pts | Scraping/site fornecedor |
| Proximidade geográfica (ABC Paulista) | 15 pts | Geocoding API |
| Presença digital (site ativo, e-mail, WhatsApp) | 10 pts | Web scraping |
| **TOTAL** | **100 pts** | |

---

## 🔗 Integrações Planejadas

| Serviço | Finalidade | Status |
|---|---|---|
| Receita Federal (API pública) | Validar CNPJ, situação cadastral | ⬜ Pendente |
| PGFN / Dívida Ativa | Verificar débitos com a União | ⬜ Pendente |
| Google / Bing Search | Localizar fornecedores por produto | ⬜ Pendente |
| SerpAPI ou Serper.dev | Scraping de resultados de busca | ⬜ Pendente |
| Web Scraping (pydantic/crawl4ai) | Extrair contatos de sites de fornecedores | ⬜ Pendente |
| WhatsApp (Baileys/Z-API) | Integração chatbot (fase futura) | ⬜ Fase futura |

---

## 🏗️ Arquitetura (3 Camadas A.N.T.)

```
MODULO DE FORNECEDORES/
├── gemini.md              # ← Esta constituição
├── .env                   # Chaves de API
├── architecture/          # Camada 1: POPs técnicos
│   ├── POP_01_busca_fornecedor.md
│   ├── POP_02_validacao_cnpj.md
│   ├── POP_03_verificacao_fiscal.md
│   ├── POP_04_extracao_contatos.md
│   └── POP_05_ranking_score.md
├── tools/                 # Camada 3: Scripts Python
│   ├── search_suppliers.py
│   ├── validate_cnpj.py
│   ├── check_fiscal.py
│   ├── extract_contacts.py
│   └── rank_suppliers.py
├── app/                   # Frontend Web App
│   ├── index.html
│   ├── style.css
│   └── app.js
└── .tmp/                  # Dados intermediários
```

---

## ✅ Fase V — CONCLUÍDA

Todas as perguntas de descoberta foram respondidas. Schema confirmado. Blueprint aprovado.
**Próxima fase:** L — Link (conectividade e teste de APIs)
