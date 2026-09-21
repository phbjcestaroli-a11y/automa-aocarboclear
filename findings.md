# findings.md — Módulo de Fornecedores

**Projeto:** CARBO CLEAR | Módulo de Fornecedores  
**Protocolo:** V.L.A.E.G.

---

## 🔍 Pesquisa: Como Verificar se Empresa Não Sonega Impostos

### 1. Consulta PGFN — Dívida Ativa da União
- **URL:** https://www.regularize.pgfn.gov.br/
- **API pública:** `https://solucoes.receita.fazenda.gov.br/Servicos/cnpjreva_solicitacao2.asp`
- **O que verifica:** Débitos inscritos na Dívida Ativa da União (impostos federais não pagos)
- **Acesso:** Público, sem autenticação
- **Limitação:** Não tem API REST oficial — requer scraping ou consulta manual

### 2. Consulta Situação Cadastral — Receita Federal
- **API pública (não oficial):** `https://brasilapi.com.br/api/cnpj/v1/{cnpj}`
- **O que retorna:** Razão social, situação (ATIVA/INAPTA), atividade, endereço, QSA
- **Rate limit:** Moderado — sem key obrigatória para uso básico
- **Confiável:** ✅ Dados da Receita Federal

### 3. Simples Nacional
- **Endpoint BrasilAPI:** Retorna se é optante do Simples Nacional
- **Significado:** Empresas no Simples Nacional pagam tributos de forma simplificada — menor risco de sonegação

### 4. Certidão Negativa de Débitos (CND)
- **Portal:** https://solucoes.receita.fazenda.gov.br/Servicos/certidaointernet/PJ/Emitir
- **O que verifica:** Débitos federais + FGTS + previdenciários
- **Automação:** Requer scraping (sem API REST pública)

### 5. Cadastro de Empregadores (Lista Suja MTE)
- **URL:** https://sit.trabalho.gov.br/radar/
- **O que verifica:** Empresas com autuações trabalhistas graves
- **Relevância:** Compliance trabalhista

---

## 🔍 Pesquisa: Ferramentas de Busca de Fornecedores

### BrasilAPI (Gratuito)
- CNPJ lookup completo
- Endpoint: `https://brasilapi.com.br/api/cnpj/v1/{cnpj}`
- Sem autenticação para uso básico

### SerpAPI
- Busca Google programática
- $50/mês plano básico (100 searches/day)
- Útil para encontrar fornecedores por produto

### Serper.dev
- Alternativa mais barata ao SerpAPI
- $50/mês para 50k buscas

### ReceitaWS (pago)
- API mais completa de dados CNPJ
- https://receitaws.com.br/
- Plano gratuito: 3 req/min

### Crawl4AI / BeautifulSoup
- Extração de contatos de sites de fornecedores
- Gratuito, open source

---

## 🖥️ Infraestrutura — Hospedagem e Banco de Dados

### Opção A: VPS (Recomendado para este projeto)

| Provedor | Plano Sugerido | Custo Aprox. | Observação |
|---|---|---|---|
| **Hetzner Cloud** | CX21 (2vCPU, 4GB RAM) | ~€5/mês (~R$30) | Melhor custo-benefício |
| **DigitalOcean** | Basic Droplet (2GB) | $12/mês (~R$60) | Interface simples, boa doc |
| **Hostinger VPS** | KVM 2 (2vCPU, 8GB) | ~R$50/mês | Suporte em PT, fácil pagamento BR |
| **Contabo** | VPS S (4vCPU, 8GB) | ~€5/mês (~R$30) | Mais recursos pelo preço |

> ✅ **Recomendação:** Hetzner ou Contabo — melhor custo para o que precisamos. O VPS já está previsto no contrato como parte da infraestrutura mensal de R$400.

**O que roda no VPS:**
- Backend Python (FastAPI)
- Banco de dados (PostgreSQL)
- Workers de pesquisa (scripts de busca de fornecedores)
- Web App (servido via Nginx)
- Futuro: Bot WhatsApp

---

### Banco de Dados — Onde Inserir Produtos e Fornecedores

**Recomendação: PostgreSQL** (no próprio VPS)

```
Tabelas principais:
├── produtos          → Base de produtos/peças da CARBO CLEAR
├── categorias        → Categorias de material (sucata, metal, plástico...)
├── fornecedores      → Fornecedores já pesquisados (cache)
├── pesquisas         → Histórico de buscas realizadas
└── blacklist         → CNPJs bloqueados (PGFN, inativos)
```

**Interface de administração para inserir dados:**

| Ferramenta | Tipo | Custo | Observação |
|---|---|---|---|
| **pgAdmin** | Desktop/Web | Gratuito | Interface visual para PostgreSQL |
| **Retool** | Web admin panel | Gratuito (básico) | Cria painel de inserção sem código |
| **Painel próprio** | Web (construído por nós) | — | Aba de admin no próprio web app |
| **Supabase** | BaaS (PostgreSQL gerenciado) | Gratuito até 500MB | Alternativa ao VPS puro — já tem painel visual |

> **Opção mais prática:** Supabase para desenvolvimento e banco gerenciado (gratuito, painel visual embutido, API REST automática) + migração para PostgreSQL no VPS quando for para produção. Assim você já insere produtos e categorias hoje, sem precisar do VPS pronto.

---

### Stack Técnica Proposta (Completa)

```
[USUÁRIO / CARBO CLEAR]
        ↓
[Web App — HTML/CSS/JS]
        ↓
[FastAPI Backend — VPS]
        ↓
    ┌───────────────────────────────┐
    │  PostgreSQL (produtos/cache)  │
    │  Motor de Busca (SerpAPI)     │
    │  Validador CNPJ (BrasilAPI)   │
    │  Checker Fiscal (PGFN/RFB)    │
    └───────────────────────────────┘
```

---

## ⚠️ Restrições e Riscos Identificados

1. **Não existe API oficial pública da PGFN** — consulta requer scraping ou acesso manual
2. **Dados de contato** são difíceis de obter programaticamente sem violar ToS de sites
3. **Rate limits** das APIs públicas podem ser problema para buscas em volume
4. **LGPD:** Dados de pessoa jurídica são públicos, mas dados de contato de PF associados precisam de atenção
5. **VPS precisa ser contratado** antes do deploy — recomendo Hetzner ou Hostinger
6. **Inserção de produtos** pode ser feita via Supabase (imediato) antes do VPS estar configurado
