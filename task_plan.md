# task_plan.md — Módulo de Fornecedores

**Projeto:** CARBO CLEAR | Módulo de Fornecedores  
**Protocolo:** V.L.A.E.G.  
**Status atual:** 🟡 FASE V — Visão

---

## FASE V — Visão ✅ CONCLUÍDA

- [x] Ler contrato e entender escopo
- [x] Ler protocolo VLAEG
- [x] Inicializar gemini.md (Constituição)
- [x] Inicializar task_plan.md
- [x] Inicializar findings.md
- [x] Inicializar progress.md
- [x] 5 Perguntas de Descoberta respondidas
- [x] Categoria inicial definida: EPI
- [x] Produtos reais mapeados (Pedido ARICAN N2026000177)
- [x] Algoritmo de ranking definido (Score 0–100)
- [x] Região confirmada: ABC Paulista
- [x] Schema de Dados confirmado em gemini.md
- [x] Infra mapeada (VPS Hetzner/Hostinger + Supabase/PostgreSQL)

---

## FASE L — Link ⬜

- [ ] Testar API Receita Federal (CNPJ lookup público)
- [ ] Testar acesso PGFN / Dívida Ativa
- [ ] Definir estratégia de busca de fornecedores (SerpAPI vs alternativas gratuitas)
- [ ] Verificar ferramentas de web scraping disponíveis
- [ ] Criar `.env` com estrutura de chaves

---

## FASE A — Arquitetura ⬜

- [ ] Escrever POP_01: Busca de Fornecedores por Produto
- [ ] Escrever POP_02: Validação de CNPJ (Receita Federal)
- [ ] Escrever POP_03: Verificação Fiscal (PGFN + Simples)
- [ ] Escrever POP_04: Extração de Contatos
- [ ] Escrever POP_05: Algoritmo de Ranking (Score)
- [ ] Implementar `tools/validate_cnpj.py`
- [ ] Implementar `tools/search_suppliers.py`
- [ ] Implementar `tools/check_fiscal.py`
- [ ] Implementar `tools/extract_contacts.py`
- [ ] Implementar `tools/rank_suppliers.py`
- [ ] Criar backend API (FastAPI)

---

## FASE E — Estilo ⬜

- [ ] Design do Web App (UI/UX)
- [ ] Implementar frontend (HTML/CSS/JS)
- [ ] Integrar frontend ↔ backend
- [ ] Dashboard de resultados (TOP 5 fornecedores)
- [ ] Filtros e formulário de busca
- [ ] Apresentar ao cliente para feedback

---

## FASE G — Gatilho ⬜

- [ ] Deploy em servidor (VPS)
- [ ] Configurar domínio/URL
- [ ] Integração WhatsApp (fase futura)
- [ ] Documentação final em gemini.md
