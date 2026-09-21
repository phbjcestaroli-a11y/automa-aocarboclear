# Módulo de Fornecedores

Aplicação para pesquisar, validar e ranquear fornecedores de produtos industriais.

## Estrutura

```text
frontend/              interface estática
backend/               API HTTP, pipeline e integrações
backend/database/      esquema, seeds e utilitários do Supabase
backend/tools/         etapas auxiliares de busca e validação
data/                  dados locais versionáveis
architecture/          POPs e documentação técnica
.tmp/                  saídas temporárias (ignoradas pelo Git)
```

## Configuração local

```bash
cp .env.example backend/.env
npm install
npm start
```

Abra `http://localhost:3000`. Preencha `backend/.env` com as suas chaves antes de usar integrações externas. O arquivo real nunca deve ser enviado ao Git.

## Utilitários

- `python3 backend/import_produtos.py`: importa a planilha local para o Supabase.
- `python3 backend/database/test_supabase.py`: testa a conexão REST.
- `python3 qa_test.py`: executa a verificação end-to-end (requer o servidor em execução).

## Segurança

`SUPABASE_SERVICE_KEY`, senhas e chaves de APIs devem existir somente em `backend/.env`. Como chaves já foram encontradas no histórico local de código, revogue-as/regenere-as no respectivo provedor antes de publicar o repositório.
