-- Schema Oficial de Banco de Dados — CARBO CLEAR
-- Módulo de Fornecedores de EPI (Supabase / PostgreSQL)

-- 1. Habilitar extensões recomendadas para UUIDs automáticos
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Tabela de Produtos de Referência (Nossos Benchmarks)
CREATE TABLE IF NOT EXISTS public.produtos_referencia (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nome TEXT NOT NULL,
    preco_referencia DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 3. Tabela de Fornecedores Mapeados, Enriquecidos e Ranqueados
CREATE TABLE IF NOT EXISTS public.fornecedores_mapeados (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    produto_procurado_id UUID REFERENCES public.produtos_referencia(id) ON DELETE SET NULL,
    nome TEXT NOT NULL,
    razao_social TEXT,
    cnpj TEXT,
    site TEXT,
    email TEXT,
    telefone TEXT,
    cidade TEXT,
    estado TEXT,
    cnae_principal TEXT,
    optante_simples BOOLEAN,
    preco_encontrado DECIMAL(10, 2), -- Preço encontrado pelo mapeamento
    score_final INTEGER DEFAULT 0 NOT NULL,
    status_ranking TEXT NOT NULL, -- 'ATIVO_QUALIFICADO' ou 'DESCLASSIFIDADO'
    justificativa TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 4. Tabela de Histórico de Buscas dos Usuários
CREATE TABLE IF NOT EXISTS public.buscas_historico (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    produto TEXT NOT NULL,
    status TEXT NOT NULL, -- 'CONCLUIDA', 'PROCESSANDO', 'FALHA'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ==========================================
-- POLÍTICAS DE SEGURANÇA E RLS (Row Level Security)
-- ==========================================

-- Ativar RLS em todas as tabelas para proteger dados sensíveis corporativos
ALTER TABLE public.produtos_referencia ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.fornecedores_mapeados ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.buscas_historico ENABLE ROW LEVEL SECURITY;

-- Criar políticas para permitir acesso APENAS a usuários autenticados (Supabase Auth)

-- Políticas para produtos_referencia
CREATE POLICY "Permitir leitura de produtos para usuários autenticados" 
ON public.produtos_referencia FOR SELECT 
TO authenticated 
USING (true);

CREATE POLICY "Permitir inserção de produtos para usuários autenticados" 
ON public.produtos_referencia FOR INSERT 
TO authenticated 
WITH CHECK (true);

-- Políticas para fornecedores_mapeados
CREATE POLICY "Permitir leitura de fornecedores para usuários autenticados" 
ON public.fornecedores_mapeados FOR SELECT 
TO authenticated 
USING (true);

CREATE POLICY "Permitir inserção de fornecedores para usuários autenticados" 
ON public.fornecedores_mapeados FOR INSERT 
TO authenticated 
WITH CHECK (true);

-- Políticas para buscas_historico
CREATE POLICY "Permitir leitura de buscas do próprio usuário autenticado" 
ON public.buscas_historico FOR SELECT 
TO authenticated 
USING (auth.uid() = user_id);

CREATE POLICY "Permitir inserção de buscas do próprio usuário autenticado" 
ON public.buscas_historico FOR INSERT 
TO authenticated 
WITH CHECK (auth.uid() = user_id);

-- ==========================================
-- POPULAR DADOS INICIAIS DE TESTE (EPI BENCHMARKS)
-- ==========================================

INSERT INTO public.produtos_referencia (nome, preco_referencia) VALUES
('Bota PVC cano longo bico composite eletricista CA 46877', 42.90),
('Luva vaqueta cano curto CA 12345', 18.50),
('Óculos de proteção anti-risco e anti-embaçante CA 54321', 12.00),
('Capacete de segurança aba frontal com suspensão CA 98765', 25.00)
ON CONFLICT DO NOTHING;
