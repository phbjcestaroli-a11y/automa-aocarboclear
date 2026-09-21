# POP_05 — Procedimento do Algoritmo de Ranking e Score de Fornecedores

---

## 📌 1. Objetivo
Processar a base de dados de fornecedores enriquecidos e aplicar a fórmula matemática de pontuação baseada em múltiplos critérios objetivos para classificar, ranquear e selecionar os melhores fornecedores de EPI para a CARBO CLEAR.

---

## 📥 2. Entradas do Processo
*   A base de dados de fornecedores consolidada em [.tmp/enriched_suppliers.json](file:///Users/pedrocestaroli/Documents/ANTIGRAVITY/CARBO%20CLEAR/MODULO%20DE%20FORNECEDORES/.tmp/enriched_suppliers.json).

---

## 📐 3. O Algoritmo de Pontuação (Score de 0 a 100)

O cálculo do score de cada fornecedor é feito pela soma ponderada de 4 critérios:

### 🗺️ A. Localidade Geográfica (Peso: 25%)
*   **25 Pontos:** Se o fornecedor estiver registrado em uma cidade do **ABC Paulista** (Santo André, São Bernardo do Campo, São Caetano do Sul, Diadema, Mauá, Ribeirão Pires, Rio Grande da Serra).
*   **15 Pontos:** Se o fornecedor estiver em qualquer outra cidade do estado de **São Paulo (SP)**.
*   **5 Pontos:** Se estiver localizado em qualquer outro estado brasileiro.

### 🏢 B. Adequação do Ramo (CNAE Principal) (Peso: 25%)
*   **25 Pontos:** Se a descrição do CNAE principal contiver termos explícitos de equipamentos profissionais de proteção, tais como: `"EPI"`, `"proteção"`, `"segurança do trabalho"`, `"calçados de segurança"`, `"vestuário profissional"` ou `"roupas profissionais"`.
*   **15 Pontos:** Se for do ramo de comércio varejista ou atacadista geral de ferragens, ferramentas ou materiais de construção.
*   **5 Pontos:** Outros setores econômicos (como consultorias gerais ou serviços terceirizados).

### 📧 C. Presença Digital e Canais de Contato (Peso: 25%)
*   **25 Pontos:** Se a ferramenta conseguiu recuperar **ambos** o e-mail corporativo e um telefone/WhatsApp de contato.
*   **15 Pontos:** Se recuperou **apenas um** dos contatos (ou e-mail ou telefone).
*   **0 Pontos:** Se não há dados de contato disponíveis para o fornecedor.

### 🧠 D. Confiança e Foco do Produto (Relevância IA) (Peso: 25%)
*   A OpenAI atribui uma nota de relevância (`confianca_score`) de 1 a 10 indicando a aderência do site ao item de EPI procurado. Essa nota é multiplicada por **2.5** para escalar até 25 pontos.

---

## 🚫 4. Critérios de Desclassificação (Banimento)
Qualquer fornecedor que apresentar as seguintes condições receberá **Score 0** e será marcado como `DESCLASSIFICADO`:
1.  **CNPJ Ausente ou Inválido:** Não ter CNPJ mapeado.
2.  **Situação Cadastral Irregular:** Se a `situacao_cadastral` na Receita Federal for diferente de `ATIVA` (ex: `BAIXADA`, `INAPTA`, `SUSPENSA`).

---

## 📤 5. Saída do Processo
Arquivo JSON ordenado descendentemente pelo score final do fornecedor, salvo em `.tmp/ranked_suppliers.json`.
