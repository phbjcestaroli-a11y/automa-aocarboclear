#!/usr/bin/env python3
"""
import_produtos.py
Lê a planilha "Sem título.xls" e importa os produtos para o Supabase
(tabela: produtos_catalogo)
"""

import re
import json
import urllib.request
import urllib.error
import os
import sys

# ── Configuração ──────────────────────────────────────────────────────────────
def load_env():
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    values = {}
    if os.path.exists(env_path):
        with open(env_path, encoding='utf-8') as env_file:
            for line in env_file:
                if '=' in line and not line.lstrip().startswith('#'):
                    key, value = line.strip().split('=', 1)
                    values[key] = value
    return values

ENV = load_env()
SUPABASE_URL = ENV.get('SUPABASE_URL', '')
SUPABASE_KEY = ENV.get('SUPABASE_SERVICE_KEY') or ENV.get('SUPABASE_KEY', '')

XLS_PATH = os.path.join(os.path.dirname(__file__), '..', '‎Sem título.xls')

# ── Parse da planilha HTML ────────────────────────────────────────────────────
def parse_planilha(path):
    with open(path, 'rb') as f:
        content = f.read().decode('latin-1', errors='replace')

    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', content, re.DOTALL | re.IGNORECASE)
    data = []
    for row in rows:
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL | re.IGNORECASE)
        cells = [re.sub(r'<[^>]+>', '', c).replace('&nbsp;', ' ').strip() for c in cells]
        if cells and len(cells) >= 2:
            data.append(cells)

    # Pula: linha de título "Relação de Produtos" + linha de cabeçalho
    produtos = []
    for row in data[2:]:
        if len(row) < 2 or not row[0].strip().isdigit():
            continue
        try:
            def safe_float(v):
                try: return float(v.replace(',', '.')) if v and v.strip() else None
                except: return None

            produtos.append({
                "codigo":        int(row[0]),
                "descricao":     row[1].strip(),
                "referencia":    row[2].strip() if len(row) > 2 else None,
                "grupo":         row[3].strip() if len(row) > 3 else None,
                "unidade":       row[4].strip() if len(row) > 4 else None,
                "marca":         row[5].strip() if len(row) > 5 else None,
                "class_fiscal":  row[6].strip() if len(row) > 6 else None,
                "categoria":     row[7].strip() if len(row) > 7 else None,
                "cst":           row[8].strip() if len(row) > 8 else None,
                "obs":           row[9].strip() if len(row) > 9 else None,
                "ipi":           safe_float(row[10]) if len(row) > 10 else None,
                "valor_unit":    safe_float(row[11]) if len(row) > 11 else None,
                "valor_venda":   safe_float(row[12]) if len(row) > 12 else None,
                "valor_custo":   safe_float(row[13]) if len(row) > 13 else None,
                "peso_liq":      safe_float(row[14]) if len(row) > 14 else None,
                "estoque":       safe_float(row[15]) if len(row) > 15 else None,
            })
        except Exception as e:
            print(f"  ⚠️  Linha ignorada: {row[:3]} — {e}")

    return produtos

# ── Requisição ao Supabase ────────────────────────────────────────────────────
def supabase_request(method, endpoint, body=None):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError('Configure SUPABASE_URL e SUPABASE_SERVICE_KEY em backend/.env')
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': f'Bearer {SUPABASE_KEY}',
        'Content-Type': 'application/json',
        'Prefer': 'return=minimal',
    }
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, raw.decode('utf-8') if raw else ''
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8')
        return e.code, raw

# ── Upload em lotes ───────────────────────────────────────────────────────────
def upload_batch(produtos, batch_size=200):
    total = len(produtos)
    ok_count = 0
    err_count = 0

    for start in range(0, total, batch_size):
        batch = produtos[start:start + batch_size]
        end = min(start + batch_size, total)
        print(f"  📤 Enviando [{start+1}–{end}] de {total}...", end=' ', flush=True)

        status, body = supabase_request('POST', 'produtos_catalogo', batch)

        if status in (200, 201, 204):
            ok_count += len(batch)
            print(f"✅ OK")
        elif status == 409:
            # Conflito — tenta upsert
            print(f"⚠️  Conflito, tentando upsert...")
            req_headers_extra = '?on_conflict=codigo'
            status2, body2 = supabase_request('POST', f'produtos_catalogo{req_headers_extra}', batch)
            if status2 in (200, 201, 204):
                ok_count += len(batch)
                print(f"    ✅ Upsert OK")
            else:
                err_count += len(batch)
                print(f"    ❌ Erro {status2}: {body2[:200]}")
        else:
            err_count += len(batch)
            print(f"❌ Erro {status}: {body[:300]}")

    return ok_count, err_count

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("\n🔄 IMPORTAÇÃO DE PRODUTOS → SUPABASE")
    print("=" * 50)

    # 1. Parse
    print(f"\n📋 Lendo planilha: {os.path.basename(XLS_PATH)}")
    produtos = parse_planilha(XLS_PATH)
    print(f"  ✅ {len(produtos)} produtos encontrados\n")

    if not produtos:
        print("❌ Nenhum produto encontrado. Abortando.")
        sys.exit(1)

    # 2. Testa conexão Supabase
    print("🔗 Testando conexão com Supabase...")
    status, body = supabase_request('GET', 'produtos_catalogo?limit=1')
    if status == 200:
        print("  ✅ Conexão OK\n")
    elif status == 404:
        print(f"  ⚠️  Tabela 'produtos_catalogo' não existe ainda (status {status})")
        print("     Por favor, execute o SQL abaixo no Supabase antes de continuar:\n")
        print(CREATE_TABLE_SQL)
        sys.exit(1)
    else:
        print(f"  ❌ Erro de conexão (status {status}): {body[:300]}")
        sys.exit(1)

    # 3. Upload
    print(f"📤 Iniciando upload em lotes de 200...")
    ok, err = upload_batch(produtos)

    print("\n" + "=" * 50)
    print(f"✅ Concluído! {ok} produtos importados, {err} erros.")
    print("=" * 50 + "\n")


CREATE_TABLE_SQL = """
-- Execute este SQL no editor do Supabase:
CREATE TABLE IF NOT EXISTS produtos_catalogo (
    id BIGSERIAL PRIMARY KEY,
    codigo INTEGER UNIQUE NOT NULL,
    descricao TEXT NOT NULL,
    referencia TEXT,
    grupo TEXT,
    unidade TEXT,
    marca TEXT,
    class_fiscal TEXT,
    categoria TEXT,
    cst TEXT,
    obs TEXT,
    ipi NUMERIC,
    valor_unit NUMERIC,
    valor_venda NUMERIC,
    valor_custo NUMERIC,
    peso_liq NUMERIC,
    estoque NUMERIC,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Índice de busca full-text em português
CREATE INDEX IF NOT EXISTS idx_produtos_descricao ON produtos_catalogo USING gin(to_tsvector('portuguese', descricao));
CREATE INDEX IF NOT EXISTS idx_produtos_grupo ON produtos_catalogo (grupo);
CREATE INDEX IF NOT EXISTS idx_produtos_categoria ON produtos_catalogo (categoria);
"""

if __name__ == '__main__':
    main()
