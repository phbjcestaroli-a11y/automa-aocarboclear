# Carbo Clear • Pesquisa de fornecedores

Aplicação para comparar fornecedores de produtos industriais. A busca parte do nome de um produto, reúne resultados da web, remove duplicatas e organiza informações comerciais e contatos para revisão.

## Arquitetura

| Diretório | Função |
| --- | --- |
| `front/` | Interface em HTML, CSS e JavaScript |
| `back/server.js` | Servidor HTTP em Node.js, catálogo e execução da pesquisa |
| `back/pipeline.py` | Busca, leitura de páginas e classificação de resultados |
| `back/tools/` | Utilitários de extração de contatos, validação de CNPJ e ranking |
| `back/database/` | Esquema SQL e scripts de integração com Supabase |
| `docs/architecture/` | Procedimentos de pesquisa e validação |

## Execução local

Instale Node.js e Python 3. Na raiz, com o ambiente virtual ativo, execute os comandos abaixo.

```bash
cp .env.example back/.env
npm ci
python -m pip install -r requirements.txt
npm start
```

Abra [localhost:3000](http://localhost:3000). A interface e a API usam a mesma origem. Para pesquisar, preencha `SERPER_API_KEY` e `OPENAI_API_KEY` em `back/.env`. O pipeline também aceita `JINA_API_KEY`.

Para usar o catálogo remoto, configure `SUPABASE_URL` e `SUPABASE_KEY`. Consulte o esquema em `back/database/supabase_schema.sql` e teste a conexão com `python back/database/test_supabase.py`. A chave de serviço deve permanecer no servidor.

## Verificação da interface

Com o servidor em execução, abra outro terminal no mesmo ambiente virtual.

```bash
python -m pip install playwright
python -m playwright install chromium
python back/qa_test.py
```

O teste gera `qa_report.json` localmente. Use credenciais de teste. O histórico do projeto registra exposição anterior de chaves. Revogue e substitua as credenciais afetadas antes de compartilhar o ambiente.
