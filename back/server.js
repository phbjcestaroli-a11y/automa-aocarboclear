const authorize = require('./authorize.cjs');
const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const PORT = 3000;
const FRONTEND_DIR = path.join(__dirname, '../front');
const PIPELINE_SCRIPT = path.join(__dirname, 'pipeline.py');

// ── Carrega .env dinâmicamente ──
function getEnvVariables() {
    const envPath = path.join(__dirname, '.env');
    const vars = {};
    if (fs.existsSync(envPath)) {
        const content = fs.readFileSync(envPath, 'utf8');
        content.split('\n').forEach(line => {
            const [key, ...valueParts] = line.split('=');
            if (['SUPABASE_URL', 'SUPABASE_KEY', 'SUPABASE_SERVICE_KEY'].includes(key)) {
                vars[key] = valueParts.join('=').trim();
            }
        });
    }
    return vars;
}

// ── Executa o pipeline Python real ──
function runPipeline(productName) {
    return new Promise((resolve, reject) => {
        let stdout = '';
        let stderr = '';

        const proc = spawn(process.platform === 'win32' ? 'python' : 'python3', [PIPELINE_SCRIPT, productName], {
            cwd: __dirname,
            env: { ...process.env, PYTHONUNBUFFERED: '1' }
        });

        proc.stdout.on('data', d => stdout += d.toString());
        proc.stderr.on('data', d => stderr += d.toString());

        proc.on('close', code => {
            if (code !== 0) {
                console.error(`⚠️ Pipeline saiu com código ${code}:\n${stderr}`);
                reject(new Error(stderr || `Pipeline exit ${code}`));
                return;
            }
            try {
                resolve(JSON.parse(stdout.trim()));
            } catch (e) {
                reject(new Error(`Saída inválida do pipeline: ${stdout}`));
            }
        });

        proc.on('error', err => reject(err));

        // Timeout de segurança de 3 minutos
        setTimeout(() => {
            proc.kill();
            reject(new Error('Timeout: pipeline demorou mais de 3 minutos'));
        }, 180000);
    });
}

// ── Helper: requisição HTTPS GET com Promise ──
function httpsGet(url) {
    return new Promise((resolve, reject) => {
        https.get(url, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => resolve({ status: res.statusCode, body: data }));
        }).on('error', reject);
    });
}

// ── Helper: requisição HTTPS POST com Promise ──
function httpsPost(hostname, path, body, headers) {
    return new Promise((resolve, reject) => {
        const bodyStr = JSON.stringify(body);
        const opts = {
            hostname,
            path,
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(bodyStr),
                ...headers
            }
        };
        const req = https.request(opts, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => resolve({ status: res.statusCode, ok: res.statusCode < 300, body: data }));
        });
        req.on('error', reject);
        req.write(bodyStr);
        req.end();
    });
}

// Cidades da região do ABC Paulista
const ABC_CIDADES = [
    "SANTO ANDRE", "SANTO ANDRÉ", 
    "SAO BERNARDO DO CAMPO", "SÃO BERNARDO DO CAMPO", 
    "SAO CAETANO DO SUL", "SÃO CAETANO DO SUL", 
    "DIADEMA", "MAUA", "MAUÁ", 
    "RIBEIRAO PIRES", "RIBEIRÃO PIRES", 
    "RIO GRANDE DA SERRA"
];

function processSuppliersEnrichment(suppliers) {
    // 1. Enriquece com flag de ABC físico
    const mapped = suppliers.map(s => {
        const cidadeUpper = (s.cidade || "").toUpperCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
        s.abc_fisico = ABC_CIDADES.some(c => c.normalize("NFD").replace(/[\u0300-\u036f]/g, "") === cidadeUpper);
        return s;
    });

    // 2. FILTRO GEOGRÁFICO: somente SP, ABC, ou localização desconhecida (null)
    // Excluídos: estado identificado fora de SP
    const geoFiltered = mapped.filter(s => {
        const estado = (s.estado || "").toUpperCase().trim();
        return s.abc_fisico || estado === "SP" || !s.estado;
    });
    const geoBase = geoFiltered.length > 0 ? geoFiltered : mapped;

    // 3. FILTRO QA: descarta qualquer oferta sem preço público visível
    const withPrice = geoBase.filter(s => s.preco !== null && s.preco !== undefined);
    const filtered = withPrice.length > 0 ? withPrice : geoBase;

    // 4. Ordena: disponível → prioridade geográfica (ABC > SP > local desconhecido) → menor preço unitário
    const geoTier = s => {
        if (s.abc_fisico) return 1;
        if ((s.estado || "").toUpperCase() === "SP") return 2;
        return 3;
    };

    filtered.sort((a, b) => {
        if (a.disponivel && !b.disponivel) return -1;
        if (!a.disponivel && b.disponivel) return 1;

        const tierDiff = geoTier(a) - geoTier(b);
        if (tierDiff !== 0) return tierDiff;

        const priceA = a.preco_unitario ?? a.preco;
        const priceB = b.preco_unitario ?? b.preco;

        if (priceA !== null && priceB === null) return -1;
        if (priceA === null && priceB !== null) return 1;
        if (priceA === null && priceB === null) return 0;

        return priceA - priceB;
    });

    // 5. Retorna apenas os 3 melhores
    return filtered.slice(0, 3);
}

async function saveToSupabase(productName, rankedSuppliers) {
    const env = getEnvVariables();
    const { SUPABASE_URL, SUPABASE_KEY } = env;
    if (!SUPABASE_URL || !SUPABASE_KEY) return;

    const hostname = SUPABASE_URL.replace('https://', '');
    const headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': `Bearer ${SUPABASE_KEY}`,
        'Prefer': 'return=minimal'
    };

    try {
        const topSuppliers = rankedSuppliers.slice(0, 4).map(s => ({
            nome: s.fornecedor_nome || "Não informado",
            cnpj: s.cnpj || null,
            email: s.email || null,
            telefone: s.telefone || null,
            cidade: s.cidade || null,
            estado: s.estado || null,
            produto_pesquisado: productName,
            score: s.preco !== null ? Math.round(s.preco) : 9999, // Armazena o preço como score numérico
            dados_completos: s
        }));

        const result = await httpsPost(hostname, '/rest/v1/fornecedores_mapeados', topSuppliers, headers);
        if (result.ok) {
            console.log(`[Supabase] Histórico gravado com sucesso para "${productName}"`);
        } else {
            console.warn(`[Supabase] Aviso ao gravar (tabela pode não existir ainda): ${result.status}`);
        }
    } catch (e) {
        console.error(`[Supabase] Erro de rede: ${e.message}`);
    }
}

// ── Produtos: Supabase (catálogo) + local (adições manuais) ──
const DATA_DIR  = path.join(__dirname, 'data');
const PROD_FILE = path.join(DATA_DIR, 'produtos.json');

function loadLocalProducts() {
    if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR, { recursive: true });
    if (!fs.existsSync(PROD_FILE)) fs.writeFileSync(PROD_FILE, '[]', 'utf8');
    try { return JSON.parse(fs.readFileSync(PROD_FILE, 'utf8')); }
    catch { return []; }
}

function saveProducts(list) {
    if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR, { recursive: true });
    fs.writeFileSync(PROD_FILE, JSON.stringify(list, null, 2), 'utf8');
}

// Busca produtos do Supabase (tabela produtos_referencia)
async function loadSupabaseProducts() {
    const env = getEnvVariables();
    const { SUPABASE_URL, SUPABASE_KEY } = env;
    if (!SUPABASE_URL || !SUPABASE_KEY) return [];

    const SERVICE_KEY = env.SUPABASE_SERVICE_KEY;
    if (!SERVICE_KEY) {
        console.warn('[Supabase] SUPABASE_SERVICE_KEY não configurada; catálogo remoto indisponível.');
        return [];
    }
    const hostname = SUPABASE_URL.replace('https://', '');
    const results = [];
    const PAGE = 1000;
    let offset = 0;
    let hasMore = true;

    while (hasMore) {
        const path = `/rest/v1/produtos_referencia?select=id,nome,preco_referencia&order=nome.asc&limit=${PAGE}&offset=${offset}`;
        try {
            const res = await new Promise((resolve, reject) => {
                const opts = {
                    hostname,
                    path,
                    method: 'GET',
                    headers: {
                        'apikey': SERVICE_KEY,
                        'Authorization': `Bearer ${SERVICE_KEY}`,
                        'Content-Type': 'application/json'
                    }
                };
                const req = https.request(opts, (r) => {
                    let data = '';
                    r.on('data', c => data += c);
                    r.on('end', () => resolve({ status: r.statusCode, body: data }));
                });
                req.on('error', reject);
                req.end();
            });
            if (res.status === 200) {
                const page = JSON.parse(res.body);
                page.forEach(p => results.push({
                    id: p.id,
                    nome: p.nome,
                    preco_referencia: p.preco_referencia,
                    source: 'supabase'
                }));
                hasMore = page.length === PAGE;
                offset += PAGE;
            } else {
                hasMore = false;
            }
        } catch (e) {
            console.error('[Supabase] Erro ao carregar produtos:', e.message);
            hasMore = false;
        }
    }
    return results;
}

// ── MIME Types ──
const MIME_TYPES = {
    '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript',
    '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
    '.gif': 'image/gif', '.svg': 'image/svg+xml'
};

// ── Lê corpo de requisição POST ──
function readBody(req) {
    return new Promise((resolve) => {
        let body = '';
        req.on('data', chunk => body += chunk.toString());
        req.on('end', () => {
            try { resolve(JSON.parse(body)); }
            catch { resolve({}); }
        });
    });
}

// ── Servidor HTTP ──
const server = http.createServer(async (req, res) => {
    if (!authorize(req,res)) return;
    const url = req.url.split('?')[0];
    console.log(`📡 [${new Date().toLocaleTimeString()}] ${req.method} ${url}`);

    // ── /api/config — variáveis do ambiente ──
    if (url === '/api/config') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        const env = getEnvVariables();
        // A chave de serviço nunca sai do backend.
        res.end(JSON.stringify({ SUPABASE_URL: env.SUPABASE_URL || '', SUPABASE_KEY: env.SUPABASE_KEY || '' }));
        return;
    }

    // ── /api/products — Supabase catálogo + CRUD local ──
    if (url === '/api/products') {
        const cors = { 'Content-Type': 'application/json; charset=utf-8' };

        if (req.method === 'GET') {
            try {
                // Carrega catálogo do Supabase (planilha importada)
                const supabaseList = await loadSupabaseProducts();
                // Complementa com produtos adicionados manualmente
                const localList = loadLocalProducts().map(p => ({ ...p, source: 'local' }));
                // Mescla: Supabase primeiro, sem duplicatas por nome
                const nomesSupa = new Set(supabaseList.map(p => p.nome.toLowerCase()));
                const localExtra = localList.filter(p => !nomesSupa.has(p.nome.toLowerCase()));
                const merged = [...supabaseList, ...localExtra]
                    .sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));
                res.writeHead(200, cors);
                res.end(JSON.stringify(merged));
            } catch (e) {
                // Fallback para lista local
                const list = loadLocalProducts().sort((a, b) => a.nome.localeCompare(b.nome));
                res.writeHead(200, cors);
                res.end(JSON.stringify(list));
            }
            return;
        }

        if (req.method === 'POST') {
            const body = await readBody(req);
            const nome = typeof body?.nome === 'string' ? body.nome.trim() : '';
            if (!nome || nome.length > 120 || /[<>"'\\]/.test(nome)) { res.writeHead(400, cors); res.end(JSON.stringify({ error: 'nome obrigatório' })); return; }
            const list = loadLocalProducts();
            const novo = { id: Date.now(), nome };
            list.push(novo);
            saveProducts(list);
            res.writeHead(201, cors);
            res.end(JSON.stringify(novo));
            return;
        }

        res.writeHead(405, cors); res.end('{}');
        return;
    }

    // DELETE /api/products/:id
    const deleteMatch = url.match(/^\/api\/products\/(\d+)$/);
    if (deleteMatch && req.method === 'DELETE') {
        const id = Number(deleteMatch[1]);
        const list = loadLocalProducts().filter(p => p.id !== id);
        saveProducts(list);
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ ok: true }));
        return;
    }

    // ── /api/search — BUSCA REAL via pipeline Python ──
    if (url === '/api/search' && req.method === 'POST') {
        const body = await readBody(req);
        const productName = typeof body?.product === 'string' ? body.product.trim() : '';

        if (!productName) {
            res.writeHead(400, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: 'Parâmetro product não informado' }));
            return;
        }

        console.log(`\n🔎 Iniciando busca de menor preço para: "${productName}"`);

        try {
            const rawResult = await runPipeline(productName);
            const suppliersRaw = rawResult.fornecedores_brutos || [];
            
            console.log(`⏳ Pipeline de raspagem concorrente concluído (${suppliersRaw.length} encontrados). Processando ranking de ofertas...`);
            
            const rankedSuppliers = processSuppliersEnrichment(suppliersRaw);
            
            // Retorna o ranking completo (máximo de 6 ofertas mais baratas)
            const finalResult = { produto: productName, ranking: rankedSuppliers };
            
            console.log(`✅ Ofertas qualificadas para "${productName}" — Menores preços ordenados.`);
            
            // Grava o histórico de forma assíncrona (não bloqueia a resposta ao usuário)
            saveToSupabase(productName, rankedSuppliers);
            
            res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
            res.end(JSON.stringify(finalResult));
        } catch (err) {
            console.error(`❌ Erro na orquestração:`, err.message);
            res.writeHead(500, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: err.message }));
        }
        return;
    }

    // ── Servir arquivos estáticos do front/ ──
    let filePath = (url === '/' || url === '')
        ? path.join(FRONTEND_DIR, 'index.html')
        : path.join(FRONTEND_DIR, url);

    if (!filePath.startsWith(FRONTEND_DIR + path.sep)) {
        res.writeHead(404);
        return res.end();
    }
    const ext = path.extname(filePath).toLowerCase();
    const contentType = MIME_TYPES[ext] || 'application/octet-stream';

    fs.readFile(filePath, (error, content) => {
        if (error) {
            if (error.code === 'ENOENT') {
                res.writeHead(404, { 'Content-Type': 'text/html' });
                res.end('<h1>404 — Arquivo não encontrado</h1>');
            } else {
                res.writeHead(500);
                res.end(`Erro interno: ${error.code}`);
            }
        } else {
            res.writeHead(200, { 'Content-Type': contentType });
            res.end(content, 'utf-8');
        }
    });
});

server.listen(PORT, () => {
    console.log('\n======================================================');
    console.log(`⚡ CARBO CLEAR — Módulo de Fornecedores iniciado!`);
    console.log(`🔗 Acesse: http://localhost:${PORT}`);
    console.log(`🐍 Backend de Menor Preço (Serper + Jina + OpenAI) ativo`);
    console.log('======================================================\n');
});
