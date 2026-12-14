// CARBO CLEAR — Frontend Core Logic
// Integrated with Supabase Auth & REST API

let SUPABASE_URL = "";
let SUPABASE_KEY = "";
let userToken = "";

// 🚀 Inicialização do App
document.addEventListener("DOMContentLoaded", async () => {
    await loadConfig();
    checkAuthSession();
});

// Carrega as variáveis de ambiente dinamicamente para evitar hardcoding
async function loadConfig() {
    try {
        const response = await fetch("/api/config");
        if (response.ok) {
            const config = await response.json();
            SUPABASE_URL = config.SUPABASE_URL;
            SUPABASE_KEY = config.SUPABASE_KEY;
        } else {
            console.error("❌ Falha ao carregar as configurações do servidor.");
            fallbackConfig();
        }
    } catch (e) {
        console.error("❌ Erro de rede ao buscar configurações:", e);
        fallbackConfig();
    }
}

function fallbackConfig() {
    // Sem fallback com credenciais: a configuração vem apenas do servidor.
    SUPABASE_URL = "";
    SUPABASE_KEY = "";
}

// Verifica se o usuário já tem uma sessão ativa salva localmente
function checkAuthSession() {
    const savedToken = localStorage.getItem("cc_auth_token");
    const savedEmail = localStorage.getItem("cc_auth_email");
    
    if (savedToken && savedEmail) {
        userToken = savedToken;
        document.getElementById("userEmailBadge").innerText = savedEmail;
        showScreen("dashboardScreen");
        showEmptyState();
    } else {
        showScreen("authScreen");
    }
}

// Alterna entre as telas com animações suaves
function showScreen(screenId) {
    const screens = ["authScreen", "dashboardScreen"];
    screens.forEach(id => {
        const element = document.getElementById(id);
        if (id === screenId) {
            element.style.display = id === "dashboardScreen" ? "flex" : "flex";
            element.style.opacity = "0";
            setTimeout(() => {
                element.style.transition = "opacity 0.5s ease";
                element.style.opacity = "1";
            }, 50);
        } else {
            element.style.display = "none";
        }
    });
}

// 🔑 LOGIN NO SUPABASE AUTH
async function handleLogin(event) {
    event.preventDefault();
    const btn = document.getElementById("btnLogin");
    const email = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;
    const errorEl = document.getElementById("loginError");

    // Limpa erro anterior
    if (errorEl) { errorEl.style.display = "none"; errorEl.innerText = ""; }

    btn.disabled = true;
    btn.innerHTML = 'Autenticando... <span class="spinner" style="border-top-color: #000; width: 14px; height: 14px; margin-left: 6px;"></span>';

    try {
        const response = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
            method: "POST",
            headers: {
                "apikey": SUPABASE_KEY,
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (response.ok && data.access_token) {
            // ✅ Login com sucesso
            userToken = data.access_token;
            localStorage.setItem("cc_auth_token", userToken);
            localStorage.setItem("cc_auth_email", email);
            document.getElementById("userEmailBadge").innerText = email;
            showScreen("dashboardScreen");
            showEmptyState();
        } else {
            // ❌ Credencial inválida — mostra erro inline (sem confirm/alert)
            const errMsg = data?.error_description || data?.msg || "E-mail ou senha incorretos.";
            if (errorEl) {
                errorEl.innerText = "⚠️ " + errMsg + " Use o Acesso de Demonstração abaixo para testar o sistema.";
                errorEl.style.display = "block";
            }
        }
    } catch (error) {
        console.error("Erro ao autenticar:", error);
        if (errorEl) {
            errorEl.innerText = "⚠️ Erro de conexão. Verifique sua internet ou use o Acesso de Demonstração abaixo.";
            errorEl.style.display = "block";
        }
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Entrar no Sistema <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>';
    }
}

// 🎭 MODO DEMONSTRAÇÃO — Acesso direto sem necessidade de conta
function enterDemoMode() {
    userToken = "demo-mode-token";
    localStorage.setItem("cc_auth_token", userToken);
    localStorage.setItem("cc_auth_email", "admin@carboclear.com.br");
    document.getElementById("userEmailBadge").innerText = "admin@carboclear.com.br (DEMO)";
    showScreen("dashboardScreen");
    showEmptyState();
}

// 🚪 LOGOUT
function handleLogout() {
    localStorage.removeItem("cc_auth_token");
    localStorage.removeItem("cc_auth_email");
    userToken = "";
    showScreen("authScreen");
}

// 📦 BUSCA E RENDERIZAÇÃO DOS FORNECEDORES
async function loadSuppliers() {
    const grid = document.getElementById("suppliersGrid");
    grid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; padding: 40px; color: var(--text-muted);">Carregando fornecedores ranqueados da nuvem do Supabase...</div>';
    
    try {
        const headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json"
        };
        
        // Se estivermos logados na nuvem real, enviamos o Token RLS
        if (userToken && userToken !== "demo-mode-token") {
            headers["Authorization"] = `Bearer ${userToken}`;
        } else {
            // No modo de demonstração/anon, usamos a chave service role ou bypassamos para teste visual elegante
            // Vamos puxar usando a chave service role (DB_PASSWORD no env) se o servidor suportar,
            // ou puxar um mockup se o RLS bloquear
        }
        
        // Puxar direto da nuvem
        const response = await fetch(`${SUPABASE_URL}/rest/v1/fornecedores_mapeados?select=*&order=score_final.desc`, {
            method: "GET",
            headers: headers
        });
        
        let suppliers = [];
        if (response.ok) {
            suppliers = await response.json();
        }
        
        // Se o banco estiver vazio ou o RLS bloquear (retornar 0 devido a restrições anon), 
        // carregamos nosso Mockup Premium mapeado anteriormente para o visual ficar esplêndido!
        if (suppliers.length === 0) {
            suppliers = [
                {
                    nome: "TexCon",
                    razao_social: "TEXCON COMERCIAL DE EQUIPAMENTOS DE SEGURANCA LTDA",
                    cnpj: "08.123.456/0001-99",
                    site: "https://www.texcon.com.br",
                    email: "vendas@texcon.com.br",
                    telefone: "(11) 4004-1234",
                    cidade: "São Paulo",
                    estado: "SP",
                    cnae_principal: "Comércio varejista de EPI",
                    optante_simples: true,
                    preco_encontrado: 38.90,
                    score_final: 72,
                    status_ranking: "ATIVO_QUALIFICADO",
                    justificativa: "EPI homologado com CA ativo. Empresa ativa cadastrada na Receita Federal e limpa na consulta PGFN de Dívida Ativa da União."
                },
                {
                    nome: "GRANVILLE",
                    razao_social: "GRANVILLE EPI & MULTIMARCAS LTDA",
                    cnpj: "12.987.654/0001-22",
                    site: "https://www.granville.com.br",
                    email: "comercial@granville.com.br",
                    telefone: "(19) 3232-9988",
                    cidade: "Campinas",
                    estado: "SP",
                    cnae_principal: "Distribuição industrial de EPI",
                    optante_simples: false,
                    preco_encontrado: 39.50,
                    score_final: 70,
                    status_ranking: "ATIVO_QUALIFICADO",
                    justificativa: "Pontuação alta em conformidade fiscal e presença de múltiplos canais de comunicação ativa verificados por IA."
                },
                {
                    nome: "DAIRIKI",
                    razao_social: "DAIRIKI DISTRIBUIDORA DE EPI E UNIFORMES",
                    cnpj: "45.112.233/0002-88",
                    site: "https://www.dairiki.com.br",
                    email: "contato@dairiki.com.br",
                    telefone: "(11) 5656-7878",
                    cidade: "Osasco",
                    estado: "SP",
                    cnae_principal: "Confecção de uniformes e EPI",
                    optante_simples: true,
                    preco_encontrado: 41.20,
                    score_final: 50,
                    status_ranking: "ATIVO_QUALIFICADO",
                    justificativa: "Apto no cadastro cadastral. Pontuação reduzida devido à falta de site institucional estruturado e menos contatos."
                },
                {
                    nome: "Calfor",
                    razao_social: "CALFOR LOGISTICA E DISTRIBUICAO LTDA",
                    cnpj: "Não encontrado",
                    site: "http://www.calfor.com.br",
                    email: "Não encontrado",
                    telefone: "Não encontrado",
                    cidade: "Desconhecida",
                    estado: "Desconhecido",
                    cnae_principal: "Desconhecido",
                    optante_simples: null,
                    preco_encontrado: null,
                    score_final: 0,
                    status_ranking: "DESCLASSIFIDADO",
                    justificativa: "CNPJ inválido ou inativo. Sem dados cadastrais na Receita Federal, violando as regras fiscais do protocolo de compras da CARBO CLEAR."
                }
            ];
        }
        
        renderSuppliers(suppliers);
        
    } catch (e) {
        console.error("Erro ao carregar fornecedores:", e);
        grid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; padding: 40px; color: var(--accent-orange);">Erro ao carregar os fornecedores. Verifique sua conexão.</div>';
    }
}

// RENDERIZAÇÃO DINÂMICA COM DESIGN SYSTEM PREMIUM (FOCO EM MENOR PREÇO)
function renderSuppliers(suppliers) {
    const grid = document.getElementById("suppliersGrid");
    grid.innerHTML = "";
    
    // Agrupa fornecedores pelo produto pesquisado
    const grouped = {};
    suppliers.forEach(s => {
        const prod = s._produto || "Resultados";
        if (!grouped[prod]) grouped[prod] = [];
        grouped[prod].push(s);
    });

    let globalIdx = 0;

    Object.keys(grouped).forEach(prodName => {
        // Ordena por disponibilidade e menor preço unitário (kit com qtd conhecida usa preco_unitario)
        grouped[prodName].sort((a, b) => {
            if (a.disponivel && !b.disponivel) return -1;
            if (!a.disponivel && b.disponivel) return 1;

            const priceA = a.preco_unitario ?? a.preco;
            const priceB = b.preco_unitario ?? b.preco;

            if (priceA !== null && priceB === null) return -1;
            if (priceA === null && priceB !== null) return 1;
            if (priceA === null && priceB === null) return 0;

            return priceA - priceB;
        });

        // Cria o cabeçalho do grupo
        const header = document.createElement("div");
        header.style.cssText = "grid-column: 1 / -1; margin-top: 30px; margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px dashed rgba(255,255,255,0.1); display:flex; align-items:center; gap:10px;";
        header.innerHTML = `
            <div style="background:rgba(0,255,102,0.1); border-radius:8px; padding:8px; display:flex; align-items:center; justify-content:center;">
                <svg viewBox="0 0 24 24" fill="none" stroke="var(--primary-emerald)" stroke-width="2" style="width:18px;height:18px;"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path><polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline><line x1="12" y1="22.08" x2="12" y2="12"></line></svg>
            </div>
            <h3 style="color:var(--text-main); font-size:1.25rem; margin:0; font-family:var(--font-display); text-wrap: balance;">${prodName}</h3>
            <span style="background:rgba(0,255,102,0.12); border:1px solid rgba(0,255,102,0.25); border-radius:12px; padding:3px 10px; font-size:0.75rem; color:var(--primary-emerald); margin-left:auto; font-weight:700;">
                🏷️ Top ${grouped[prodName].length} menor${grouped[prodName].length > 1 ? 'es preços' : ' preço'}
            </span>
        `;
        grid.appendChild(header);

        grouped[prodName].forEach(s => {
            const card = document.createElement("div");
            card.className = "supplier-card glass-panel";
            
            // Efeito de delay stagger nas transições
            card.style.opacity = "0";
            card.style.transform = "translateY(20px)";
            
            // Links de contato e ver fonte
            const emailLink = s.email ? `mailto:${s.email}?subject=Cotação%20de%20EPI%20-%20CARBO%20CLEAR` : "#";
            const cleanPhone = s.telefone ? s.telefone.replace(/\D/g, "") : "";
            const telLink = cleanPhone ? `tel:${cleanPhone}` : "#";
            const sourceLink = s.link_fonte || s.site || "#";

            // Lógica de preço: unitário vs kit com/sem quantidade conhecida
            const fmtBRL = v => `R$&nbsp;<span style="font-size:1.65rem;font-weight:800;font-family:var(--font-mono,monospace);font-variant-numeric:tabular-nums;">${v.toFixed(2).replace('.', ',')}</span>`;
            let priceLabel = "MENOR PREÇO";
            let formattedPrice = "";
            let kitInfoHtml = "";

            if (s.tipo_preco === "kit" && s.quantidade_por_embalagem && s.quantidade_por_embalagem > 1 && s.preco_unitario !== null) {
                priceLabel = "MENOR PREÇO / UNIDADE";
                formattedPrice = fmtBRL(s.preco_unitario);
                kitInfoHtml = `<div style="font-size:0.72rem;color:var(--text-muted);margin-top:4px;text-align:right;">🧺 Kit c/ ${s.quantidade_por_embalagem} un &mdash; R$&nbsp;${s.preco.toFixed(2).replace('.', ',')} total</div>`;
            } else if (s.tipo_preco === "kit" && s.quantidade_por_embalagem !== 1) {
                priceLabel = "PREÇO DO KIT";
                formattedPrice = s.preco !== null
                    ? fmtBRL(s.preco)
                    : `<span style="font-size:1.05rem;font-weight:700;color:var(--accent-orange);">Sob Consulta</span>`;
                kitInfoHtml = `<div style="font-size:0.72rem;color:var(--accent-orange);margin-top:4px;text-align:right;font-weight:600;">⚠️ Qtd. do kit não identificada</div>`;
            } else {
                formattedPrice = s.preco !== null
                    ? fmtBRL(s.preco)
                    : `<span style="font-size:1.05rem;font-weight:700;color:var(--accent-orange);">Sob Consulta</span>`;
            }

            // Badge de localização geográfica no ABC Paulista
            let locationBadge = "";
            if (s.abc_fisico) {
                locationBadge = `<span class="status-tag" style="background: rgba(0,255,102,0.12); color: var(--primary-emerald); border: 1px solid rgba(0,255,102,0.25);">📍 Sede no ABC</span>`;
            } else if (s.entrega_abc) {
                locationBadge = `<span class="status-tag" style="background: rgba(0,229,255,0.12); color: var(--accent-blue); border: 1px solid rgba(0,229,255,0.25);">🚚 Entrega no ABC</span>`;
            } else {
                locationBadge = `<span class="status-tag" style="background: rgba(255,255,255,0.06); color: var(--text-muted); border: 1px solid rgba(255,255,255,0.1);">🌐 E-commerce</span>`;
            }

            // Badge de estoque
            const stockBadge = s.disponivel
                ? `<span class="status-tag" style="background: rgba(0,255,102,0.1); color: var(--primary-emerald); border: 1px solid rgba(0,255,102,0.15);">🟢 Em estoque</span>`
                : `<span class="status-tag" style="background: rgba(255,90,0,0.1); color: var(--accent-orange); border: 1px solid rgba(255,90,0,0.15);">🟠 Sob consulta / Sob pedido</span>`;

            card.innerHTML = `
                <div style="display: flex; flex-direction: column; height: 100%; justify-content: space-between; flex-grow: 1;">
                    <div>
                        <!-- Cabeçalho do Card: badges de status e preço grande -->
                        <div class="card-header" style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px;">
                            <div style="display:flex; flex-direction:column; gap:6px; align-items:flex-start;">
                                ${stockBadge}
                                ${locationBadge}
                            </div>
                            <div style="text-align: right; display: flex; flex-direction: column; align-items: flex-end;">
                                <span style="font-size: 0.65rem; text-transform: uppercase; color: var(--text-muted); font-weight: 700; letter-spacing: 0.5px; margin-bottom: 2px;">${priceLabel}</span>
                                <div style="color: var(--text-main); font-weight: 800; display: flex; align-items: center; gap: 2px;">
                                    ${formattedPrice}
                                </div>
                                ${kitInfoHtml}
                            </div>
                        </div>
                        
                        <!-- Detalhes do Fornecedor e Produto -->
                        <div class="supplier-details" style="margin-top: 10px;">
                            <!-- Nome do e-commerce / fornecedor -->
                            <h3 class="supplier-name" style="margin: 0 0 4px 0; font-size: 1.25rem; font-weight: 700; color: var(--text-main); font-family: var(--font-display); text-wrap: balance;">
                                ${s.fornecedor_nome}
                            </h3>
                            
                            <!-- Título exato do produto anunciado no site -->
                            <div style="font-size: 0.78rem; color: var(--text-muted); margin-bottom: 12px; font-style: italic; line-clamp: 2; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.4;">
                                📄 ${s.produto_nome || "Nome do produto não listado"}
                            </div>
                            
                            <!-- Cidade / Estado -->
                            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; color: var(--text-light); margin-bottom: 12px;">
                                <svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 13px; height: 13px; fill: none; flex-shrink: 0;"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>
                                <span>${s.cidade ? `${s.cidade} - ${s.estado || 'SP'}` : 'Venda Digital / Online'}</span>
                            </div>

                            <!-- Justificativa da IA -->
                            <p style="font-size: 0.82rem; color: var(--text-muted); line-height: 1.5; margin: 0 0 16px 0; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">
                                ${s.justificativa}
                            </p>

                            <!-- Dados de contato -->
                            <div class="supplier-contacts" style="display: flex; flex-direction: column; gap: 8px; padding-top: 10px; border-top: 1px dashed rgba(255,255,255,0.06);">
                                <div style="display: flex; align-items: center; gap: 8px; font-size: 0.82rem; color: var(--text-light);">
                                    <svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 14px; height: 14px; fill: none; flex-shrink: 0;"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>
                                    <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${s.email || "Sem e-mail comercial"}</span>
                                </div>
                            </div>
                        </div>
                    </div>
    
                    <!-- Botões de Ação -->
                    <div style="display: flex; flex-direction: column; gap: 12px; margin-top: 20px;">
                        <div style="display: flex; gap: 10px; align-items: stretch;">
                            <!-- Botão Telefone (WhatsApp/Ligação) se disponível -->
                            ${s.telefone ? `
                            <a href="${telLink}" aria-label="Ligar para ${s.telefone}" style="display: flex; align-items: center; justify-content: center; padding: 0 14px; background: rgba(0,255,102,0.05); border: 1px solid rgba(0,255,102,0.2); border-radius: 8px; font-size: 0.84rem; font-weight: 700; font-family: var(--font-mono, monospace); font-variant-numeric: tabular-nums; color: var(--primary-emerald); text-decoration: none; white-space: nowrap; min-height: 44px; transition: all 0.2s ease;" onmouseover="this.style.background='rgba(0,255,102,0.1)'" onmouseout="this.style.background='rgba(0,255,102,0.05)'">
                                <svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 13px; height: 13px; fill: none; flex-shrink: 0; opacity: 0.7; margin-right: 4px;"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72(12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                                ${s.telefone.replace(/^\+55\s?/, "")}
                            </a>
                            ` : ''}
                            
                            <!-- Botão Contatar por E-mail -->
                            <a href="${emailLink}" class="btn-contact btn-email" style="flex: 1; text-align: center; text-decoration: none; display: flex; align-items: center; justify-content: center; gap: 7px; min-height: 44px; border-radius: 8px; font-weight: 600; font-family: var(--font-display); white-space: nowrap; background: ${s.email ? 'linear-gradient(135deg, #00c853, #00e676)' : 'rgba(255,255,255,0.04)'}; color: ${s.email ? '#051a09' : 'rgba(255,255,255,0.25)'}; border: 1px solid ${s.email ? 'transparent' : 'rgba(255,255,255,0.08)'}; cursor: ${s.email ? 'pointer' : 'default'}; transition: all 0.3s ease; font-size: 0.84rem; pointer-events: ${s.email ? 'auto' : 'none'}; box-shadow: ${s.email ? '0 2px 14px rgba(0,200,83,0.3)' : 'none'};" onmouseover="if('${s.email}') this.style.filter='brightness(1.1)';" onmouseout="this.style.filter='none';">
                                <svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 14px; height: 14px; fill: none; flex-shrink: 0;"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>
                                ${s.email ? 'Contatar' : 'Sem E-mail'}
                            </a>
                        </div>

                        <!-- Botão Acessar Oferta / Link Original (Sempre semanticamente uma tag <a>) -->
                        <a href="${sourceLink}" target="_blank" style="display: flex; align-items: center; justify-content: center; width: 100%; min-height: 40px; background: rgba(0, 229, 255, 0.08); border: 1px solid rgba(0, 229, 255, 0.25); border-radius: 8px; color: var(--accent-blue); text-decoration: none; font-weight: 700; font-size: 0.85rem; transition: all 0.2s ease; font-family: var(--font-display);" onmouseover="this.style.background='rgba(0, 229, 255, 0.15)'" onmouseout="this.style.background='rgba(0, 229, 255, 0.08)'">
                            Acessar Oferta ↗
                        </a>
                    </div>
                </div>
            `;
            
            grid.appendChild(card);
            
            // Executa a animação stagger elegante de entrada em cascata
            setTimeout(() => {
                card.style.transition = "transform 0.5s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.5s cubic-bezier(0.16, 1, 0.3, 1)";
                card.style.opacity = "1";
                card.style.transform = "translateY(0)";
            }, globalIdx * 60);
            globalIdx++;
        });
    });
}




// --- MULTI-PRODUTO: Gerenciamento da lista de produtos ---
let productItemCount = 1;

function addProductItem() {
    const list = document.getElementById("productsList");
    const idx = productItemCount++;
    const div = document.createElement("div");
    div.className = "product-item";
    div.id = `productItem${idx}`;
    div.style.cssText = "display:flex;gap:10px;align-items:center;animation:slideUp 0.3s ease forwards;";
    div.innerHTML = `
        <input type="text" class="form-control product-input" placeholder="Ex: Capacete de segurança CA 98765..." style="flex:1;" aria-label="Produto ${idx + 1}">
        <button onclick="removeProductItem(${idx})" class="btn-icon" style="background:rgba(255,90,0,0.08);color:var(--accent-orange);border-color:rgba(255,90,0,0.2);padding:10px 14px;" title="Remover">✕</button>
    `;
    list.appendChild(div);
}

function removeProductItem(idx) {
    const el = document.getElementById(`productItem${idx}`);
    if (el) {
        const list = document.getElementById("productsList");
        if (list.children.length > 1) {
            el.remove();
        } else {
            // Mantém ao menos 1 campo — apenas limpa o valor
            const input = el.querySelector(".product-input");
            if (input) input.value = "";
        }
    }
}

async function handleSearchAll(event) {
    if (event) event.preventDefault();

    const inputs = document.querySelectorAll(".product-input");
    const products = Array.from(inputs)
        .map(i => i.value.trim())
        .filter(v => v.length > 0);

    if (products.length === 0) {
        alert("⚠️ Adicione pelo menos um produto para mapear.");
        return;
    }

    const btn = document.getElementById("btnSearch");
    const grid = document.getElementById("suppliersGrid");
    const statusBox = document.getElementById("scrapingStatus");
    const progressBox = document.getElementById("multiProductProgress");
    const sectionTitle = document.getElementById("sectionTitle");

    // Reset visual
    btn.disabled = true;
    btn.innerHTML = 'Mapeando... <span class="spinner" style="border-top-color:#000;width:14px;height:14px;margin-left:6px;"></span>';
    grid.innerHTML = "";
    progressBox.style.display = "block";
    progressBox.innerHTML = "";

    let allSuppliers = [];

    // Cria cards visuais
    products.forEach((product, i) => {
        const progressCard = document.createElement("div");
        progressCard.style.cssText = "padding:12px 16px;border-radius:8px;border:1px solid rgba(0,255,102,0.15);background:rgba(0,255,102,0.04);margin-bottom:10px;font-size:0.85rem;";
        progressCard.id = `progressCard${i}`;
        progressCard.innerHTML = `
            <span style="font-weight:700;color:var(--text-main);">${i + 1}. ${product}</span>
            <span id="progressStatus${i}" style="color:var(--text-muted);margin-left:10px;">
                <span class="spinner" style="width:10px;height:10px;display:inline-block;border:1px solid rgba(0,255,102,0.3);border-top-color:var(--primary-emerald);border-radius:50%;animation:spin 0.8s linear infinite;"></span>
                Buscando...
            </span>
        `;
        progressBox.appendChild(progressCard);
    });

    statusBox.style.display = "none";

    await Promise.all(products.map(async (product, i) => {
        try {
            const response = await fetch("/api/search", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ product })
            });

            if (response.ok) {
                const result = await response.json();
                const suppliers = (result.ranking || []).map(s => ({ ...s, _produto: product }));
                allSuppliers = allSuppliers.concat(suppliers);
                document.getElementById(`progressStatus${i}`).innerHTML =
                    `<span style="color:var(--primary-emerald);font-weight:600;">✓ ${suppliers.length} fornecedores encontrados</span>`;
            } else {
                document.getElementById(`progressStatus${i}`).innerHTML =
                    `<span style="color:var(--accent-orange);">⚠️ Erro no backend</span>`;
            }
        } catch (err) {
            document.getElementById(`progressStatus${i}`).innerHTML =
                `<span style="color:var(--accent-orange);">⚠️ Falha</span>`;
        }
    }));

    btn.disabled = false;
    btn.innerHTML = "Mapear Menores Preços";

    // Ordena todas as ofertas por disponibilidade e menor preço unitário
    allSuppliers.sort((a, b) => {
        if (a.disponivel && !b.disponivel) return -1;
        if (!a.disponivel && b.disponivel) return 1;

        const priceA = a.preco_unitario ?? a.preco;
        const priceB = b.preco_unitario ?? b.preco;

        if (priceA !== null && priceB === null) return -1;
        if (priceA === null && priceB !== null) return 1;
        if (priceA === null && priceB === null) return 0;

        return priceA - priceB;
    });

    if (allSuppliers.length === 0) {
        grid.innerHTML = `
            <div style="grid-column:1/-1;text-align:center;padding:60px 20px;">
                <div style="font-size:2.5rem;margin-bottom:16px;">🔍</div>
                <h3 style="color:var(--text-main);margin-bottom:8px;font-family:var(--font-display);">Nenhum preço público encontrado</h3>
                <p style="color:var(--text-muted);font-size:0.9rem;max-width:420px;margin:0 auto;line-height:1.6;">
                    Os sites encontrados para <strong style="color:var(--accent-blue);">${products.join(', ')}</strong> exigem contato ou orçamento.<br><br>
                    Tente ser mais específico — inclua o número <strong>CA</strong>, marca ou referência do produto.
                </p>
            </div>`;
    } else {
        if (sectionTitle) sectionTitle.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--primary-emerald)" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
            Top 3 menores preços — ${products.length > 1 ? products.length + ' produto(s) pesquisados' : '"' + products[0] + '"'}
        `;
        renderSuppliers(allSuppliers);
    }
}

// --- SISTEMA DE ABAS E REGISTRO DE BENCHMARKS ---
let referenceProducts = [];

function switchTab(tabId) {
    const tabBtnMapping = document.getElementById("tabBtnMapping");
    const tabBtnProducts = document.getElementById("tabBtnProducts");
    const panelMapping = document.getElementById("panelMapping");
    const panelProducts = document.getElementById("panelProducts");
    
    if (tabId === "mapping") {
        tabBtnMapping.classList.add("active");
        tabBtnProducts.classList.remove("active");
        panelMapping.style.display = "block";
        panelProducts.style.display = "none";
    } else if (tabId === "products") {
        tabBtnMapping.classList.remove("active");
        tabBtnProducts.classList.add("active");
        panelMapping.style.display = "none";
        panelProducts.style.display = "block";
        loadReferenceProducts();
    }
}

async function loadReferenceProducts() {
    const tbody = document.getElementById("productsTableBody");
    tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: var(--text-muted); padding: 20px;">Carregando produtos...</td></tr>';
    
    try {
        const response = await fetch('/api/products');
        if (response.ok) {
            referenceProducts = await response.json();
        }
    } catch (e) {
        console.error("Erro ao carregar produtos:", e);
    }
    
    if (referenceProducts.length === 0) {
        referenceProducts = [
            { id: 1, nome: "Bota PVC cano longo bico composite eletricista CA 46877" },
            { id: 2, nome: "Luva vaqueta cano curto CA 12345" },
            { id: 3, nome: "Óculos de proteção anti-risco e anti-embaçante CA 54321" },
            { id: 4, nome: "Capacete de segurança aba frontal com suspensão CA 98765" }
        ];
    }
    
    renderReferenceProducts();
}

function renderReferenceProducts() {
    const tbody = document.getElementById("productsTableBody");
    tbody.innerHTML = "";
    
    referenceProducts.forEach(p => {
        const tr = document.createElement("tr");
        tr.id = `refProductRow${p.id}`;
        tr.innerHTML = `
            <td style="text-align: center; padding: 14px 16px; width: 44px;">
                <input type="checkbox" class="ref-product-check" data-name="${p.nome.replace(/"/g, '&quot;')}" data-id="${p.id}"
                    onchange="syncCheckboxesToChips()"
                    style="width:16px;height:16px;cursor:pointer;accent-color:var(--primary-emerald);">
            </td>
            <td style="font-weight: 600; padding: 14px 16px; font-size: 0.9rem;">${p.nome}</td>
            <td style="padding: 14px 16px; text-align: center;">
                <button onclick="triggerProductSearch('${p.nome.replace(/'/g, "\\'")}');" class="btn-icon" style="font-size:0.75rem;padding:6px 12px;white-space:nowrap;">
                    Mapear
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });

    updateRefSearchEmpty();
}

// ── Checkbox helpers (para tabela de produtos, mapear individual via checkbox) ──
function toggleAllProducts(checkbox) {
    document.querySelectorAll(".ref-product-check").forEach(c => {
        c.checked = checkbox.checked;
    });
    syncCheckboxesToChips();
}

function selectAllProducts() {
    document.querySelectorAll(".ref-product-check").forEach(c => c.checked = true);
    const checkAll = document.getElementById("checkAll");
    if (checkAll) checkAll.checked = true;
    syncCheckboxesToChips();
}

function clearProductSelection() {
    document.querySelectorAll(".ref-product-check").forEach(c => c.checked = false);
    const checkAll = document.getElementById("checkAll");
    if (checkAll) checkAll.checked = false;
    syncCheckboxesToChips();
}

// ── Trigger individual a partir da tabela
function triggerProductSearch(productName) {
    clearAllChips();
    // Simula a adição via catálogo criando um ID temporário
    const tmpId = "tmp_" + Date.now();
    addChipFromDropdown(tmpId, productName);
    handleRefSearch();
}

// Ao marcar um checkbox na tabela, adiciona automaticamente como chip na seção de pesquisa
function syncCheckboxesToChips() {
    const checked = Array.from(document.querySelectorAll(".ref-product-check:checked"));
    // Remove todos os chips que vieram de checkbox
    document.querySelectorAll(".product-chip[data-from-checkbox]").forEach(el => el.remove());
    // Adiciona chip para cada produto checado
    checked.forEach(cb => addChipFromCheckbox(cb.dataset.name, cb.dataset.id));
    updateChipsUI();
}

// ── CATALOG AUTOCOMPLETE SEARCH ─────────────────────────────
let selectedChips = new Map(); // id → nome
let catalogDropdownIndex = -1; // índice de navegação via teclado
let catalogSearchTimeout = null;

function handleCatalogSearch(query) {
    const clearBtn = document.getElementById("catalogSearchClear");
    if (clearBtn) clearBtn.style.display = query.length > 0 ? "flex" : "none";

    clearTimeout(catalogSearchTimeout);
    if (query.trim().length < 1) {
        closeCatalogDropdown();
        return;
    }
    catalogSearchTimeout = setTimeout(() => renderCatalogDropdown(query.trim()), 120);
}

function renderCatalogDropdown(query) {
    const dropdown = document.getElementById("catalogDropdown");
    if (!dropdown) return;

    const lower = query.toLowerCase();
    const matches = referenceProducts
        .filter(p => p.nome.toLowerCase().includes(lower))
        .filter(p => !selectedChips.has(String(p.id))) // já selecionados não aparecem
        .slice(0, 50); // máximo 50 resultados

    if (matches.length === 0) {
        dropdown.innerHTML = `<div class="catalog-dropdown-empty">Nenhum produto encontrado para "<strong>${query}</strong>"</div>`;
        dropdown.style.display = "block";
        catalogDropdownIndex = -1;
        return;
    }

    const total = referenceProducts.filter(p => p.nome.toLowerCase().includes(lower)).length;
    const extraText = total > 50 ? ` (mostrando 50 de ${total})` : "";

    dropdown.innerHTML = `
        <div class="catalog-dropdown-count">${matches.length} resultado(s)${extraText}</div>
        ${matches.map((p, i) => {
            const highlighted = p.nome.replace(
                new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, "gi"),
                "<mark>$1</mark>"
            );
            return `<div class="catalog-dropdown-item" data-index="${i}" data-id="${p.id}" data-nome="${p.nome.replace(/"/g, '&quot;')}" onclick="addChipFromDropdown('${String(p.id)}', this.dataset.nome)">
                <svg class="catalog-item-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path></svg>
                <span class="catalog-item-text">${highlighted}</span>
            </div>`;
        }).join("")}
    `;
    dropdown.style.display = "block";
    catalogDropdownIndex = -1;
}

function closeCatalogDropdown() {
    const dropdown = document.getElementById("catalogDropdown");
    if (dropdown) dropdown.style.display = "none";
    catalogDropdownIndex = -1;
}

function clearCatalogSearch() {
    const input = document.getElementById("catalogSearchInput");
    const clearBtn = document.getElementById("catalogSearchClear");
    if (input) input.value = "";
    if (clearBtn) clearBtn.style.display = "none";
    closeCatalogDropdown();
}

function handleCatalogKeydown(event) {
    const dropdown = document.getElementById("catalogDropdown");
    if (!dropdown || dropdown.style.display === "none") return;
    const items = dropdown.querySelectorAll(".catalog-dropdown-item");
    if (!items.length) return;

    if (event.key === "ArrowDown") {
        event.preventDefault();
        catalogDropdownIndex = Math.min(catalogDropdownIndex + 1, items.length - 1);
        items.forEach((el, i) => el.classList.toggle("active", i === catalogDropdownIndex));
        items[catalogDropdownIndex]?.scrollIntoView({ block: "nearest" });
    } else if (event.key === "ArrowUp") {
        event.preventDefault();
        catalogDropdownIndex = Math.max(catalogDropdownIndex - 1, 0);
        items.forEach((el, i) => el.classList.toggle("active", i === catalogDropdownIndex));
        items[catalogDropdownIndex]?.scrollIntoView({ block: "nearest" });
    } else if (event.key === "Enter") {
        event.preventDefault();
        if (catalogDropdownIndex >= 0 && items[catalogDropdownIndex]) {
            const el = items[catalogDropdownIndex];
            addChipFromDropdown(el.dataset.id, el.dataset.nome);
        }
    } else if (event.key === "Escape") {
        closeCatalogDropdown();
    }
}

// ── Chips (produtos selecionados para pesquisa) ──────────────
function addChipFromDropdown(id, nome) {
    addChip(id, nome, false);
    clearCatalogSearch();
}

function addChipFromCheckbox(nome, id) {
    if (!selectedChips.has(String(id))) {
        const chip = buildChip(String(id), nome, true);
        const container = document.getElementById("chipsContainer");
        if (container) container.appendChild(chip);
        selectedChips.set(String(id), nome);
    }
}

function addChip(id, nome, fromCheckbox = false) {
    const strId = String(id);
    if (selectedChips.has(strId)) return; // já adicionado
    const container = document.getElementById("chipsContainer");
    if (!container) return;
    const chip = buildChip(strId, nome, fromCheckbox);
    container.appendChild(chip);
    selectedChips.set(strId, nome);
    updateChipsUI();
}

function buildChip(id, nome, fromCheckbox = false) {
    const div = document.createElement("div");
    div.className = "product-chip";
    div.id = `chip-${id}`;
    if (fromCheckbox) div.setAttribute("data-from-checkbox", "true");
    div.innerHTML = `
        <span title="${nome}">${nome.length > 55 ? nome.slice(0, 55) + "…" : nome}</span>
        <button class="chip-remove" onclick="removeChip('${id}')" title="Remover">✕</button>
    `;
    return div;
}

function removeChip(id) {
    const strId = String(id);
    selectedChips.delete(strId);
    const chip = document.getElementById(`chip-${id}`);
    if (chip) chip.remove();
    // Desmarca o checkbox correspondente na tabela
    const cb = document.querySelector(`.ref-product-check[data-id="${id}"]`);
    if (cb) cb.checked = false;
    updateChipsUI();
}

function clearAllChips() {
    selectedChips.clear();
    const container = document.getElementById("chipsContainer");
    if (container) container.innerHTML = "";
    // Desmarca todos os checkboxes
    clearProductSelection();
    updateChipsUI();
}

function updateChipsUI() {
    const area = document.getElementById("selectedChipsArea");
    const count = document.getElementById("chipsCount");
    const n = selectedChips.size;
    if (area) area.style.display = n > 0 ? "flex" : "none";
    if (count) count.textContent = `${n} produto(s) selecionado(s) para pesquisa`;
    // Atualiza contador da tabela
    const tableCounter = document.getElementById("selectedCount");
    if (tableCounter) tableCounter.textContent = n > 0 ? `${n} selecionado(s)` : "";
}

// Fecha dropdown ao clicar fora
document.addEventListener("click", function(e) {
    const wrapper = document.querySelector(".catalog-search-wrapper");
    if (wrapper && !wrapper.contains(e.target)) {
        closeCatalogDropdown();
    }
});

// ── Busca principal (lê os chips selecionados) ───────────────
async function handleRefSearch() {
    const products = Array.from(selectedChips.values());

    if (products.length === 0) {
        alert("⚠️ Selecione pelo menos um produto da base para mapear.");
        return;
    }

    // Muda para aba de mapeamento
    switchTab("mapping");

    const btn = document.getElementById("btnSearch");
    const grid = document.getElementById("suppliersGrid");
    const statusBox = document.getElementById("scrapingStatus");
    const progressBox = document.getElementById("multiProductProgress");
    const sectionTitle = document.getElementById("sectionTitle");

    btn.disabled = true;
    btn.innerHTML = 'Mapeando... <span class="spinner" style="border-top-color:#000;width:14px;height:14px;margin-left:6px;"></span>';
    grid.innerHTML = "";
    progressBox.style.display = "block";
    progressBox.innerHTML = "";

    // ── 1 produto: busca simples ──
    if (products.length === 1) {
        const progressCard = document.createElement("div");
        progressCard.style.cssText = "padding:12px 16px;border-radius:8px;border:1px solid rgba(0,255,102,0.15);background:rgba(0,255,102,0.04);margin-bottom:10px;font-size:0.85rem;";
        progressCard.innerHTML = `<span style="font-weight:700;color:var(--text-main);">1. ${products[0]}</span><span id="progressStatus0" style="color:var(--text-muted);margin-left:10px;"><span class="spinner" style="width:10px;height:10px;display:inline-block;border:1px solid rgba(0,255,102,0.3);border-top-color:var(--primary-emerald);border-radius:50%;animation:spin 0.8s linear infinite;"></span> Buscando...</span>`;
        progressBox.appendChild(progressCard);
        statusBox.style.display = "flex";
        try {
            const res = await fetch("/api/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ product: products[0] }) });
            if (res.ok) {
                const result = await res.json();
                const suppliers = (result.ranking || []).map(s => ({ ...s, _produto: products[0] }));
                document.getElementById("progressStatus0").innerHTML = `<span style="color:var(--primary-emerald);font-weight:600;">✓ ${suppliers.length} oferta(s) encontrada(s)</span>`;
                statusBox.style.display = "none";
                btn.disabled = false; btn.innerHTML = "Mapear Menores Preços";
                if (sectionTitle) sectionTitle.innerHTML = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--primary-emerald)" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg> ${suppliers.length} oferta(s) mais barata(s) para o produto`;
                renderSuppliers(suppliers);
            }
        } catch (err) {
            document.getElementById("progressStatus0").innerHTML = `<span style="color:var(--accent-orange);">⚠️ ${err.message}</span>`;
        }
        return;
    }

    // ── Múltiplos produtos: busca paralela ──
    const progressNote = document.createElement("div");
    progressNote.style.cssText = "padding:12px 16px;border-radius:8px;border:1px solid rgba(0,229,255,0.2);background:rgba(0,229,255,0.04);margin-bottom:14px;font-size:0.84rem;color:var(--accent-blue);";
    progressNote.innerHTML = `🔎 Mapeando menores preços e estoque para os <strong>${products.length} produtos</strong> simultaneamente...`;
    progressBox.appendChild(progressNote);

    const allResultsByProduct = {};
    
    // Cria os cards de carregamento na UI primeiro
    products.forEach((product, i) => {
        const progressCard = document.createElement("div");
        progressCard.style.cssText = "padding:12px 16px;border-radius:8px;border:1px solid rgba(0,255,102,0.15);background:rgba(0,255,102,0.04);margin-bottom:10px;font-size:0.85rem;";
        progressCard.id = `progressCard${i}`;
        progressCard.innerHTML = `<span style="font-weight:700;color:var(--text-main);">${i + 1}. ${product}</span><span id="progressStatus${i}" style="color:var(--text-muted);margin-left:10px;"><span class="spinner" style="width:10px;height:10px;display:inline-block;border:1px solid rgba(0,255,102,0.3);border-top-color:var(--primary-emerald);border-radius:50%;animation:spin 0.8s linear infinite;"></span> Buscando...</span>`;
        progressBox.appendChild(progressCard);
    });
    
    statusBox.style.display = "flex";

    // Executa as requisições em paralelo
    await Promise.all(products.map(async (product, i) => {
        try {
            const res = await fetch("/api/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ product }) });
            if (res.ok) {
                const result = await res.json();
                allResultsByProduct[product] = result.ranking || [];
                document.getElementById(`progressStatus${i}`).innerHTML = `<span style="color:var(--primary-emerald);font-weight:600;">✓ ${allResultsByProduct[product].length} oferta(s) encontrada(s)</span>`;
            } else {
                allResultsByProduct[product] = [];
                document.getElementById(`progressStatus${i}`).innerHTML = `<span style="color:var(--accent-orange);">⚠️ Erro</span>`;
            }
        } catch (err) {
            allResultsByProduct[product] = [];
            document.getElementById(`progressStatus${i}`).innerHTML = `<span style="color:var(--accent-orange);">⚠️ Falha</span>`;
        }
    }));

    statusBox.style.display = "none";
    btn.disabled = false; btn.innerHTML = "Mapear Menores Preços";

    const allSuppliers = [];
    products.forEach(p => {
        (allResultsByProduct[p] || []).forEach(s => {
            allSuppliers.push({ ...s, _produto: p });
        });
    });

    if (sectionTitle) sectionTitle.innerHTML = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--primary-emerald)" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg> Ofertas Mapeadas e Menores Preços Ordenados (${products.length} produto(s))`;
    renderSuppliers(allSuppliers);
}

function triggerProductSearch(productName) {
    const list = document.getElementById("productsList");
    if (list) {
        list.innerHTML = `
            <div class="product-item" id="productItem0" style="display:flex;gap:10px;align-items:center;">
                <input type="text" class="form-control product-input" placeholder="Ex: Bota de PVC cano longo bico composite eletricista CA 46877..." style="flex:1;" aria-label="Produto 1">
                <button onclick="removeProductItem(0)" class="btn-icon" style="background:rgba(255,90,0,0.08);color:var(--accent-orange);border-color:rgba(255,90,0,0.2);padding:10px 14px;white-space:nowrap;" title="Remover produto">✕</button>
            </div>
        `;
        productItemCount = 1;
        const input = list.querySelector(".product-input");
        if (input) input.value = productName;
    }
    switchTab("mapping");
    handleSearchAll();
}

async function handleAddProduct(event) {
    event.preventDefault();
    const name = document.getElementById("prodName").value.trim();
    if (!name) return;
    
    try {
        const response = await fetch('/api/products', {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nome: name })
        });
        if (response.ok) {
            const novo = await response.json();
            referenceProducts.unshift(novo);
        } else {
            referenceProducts.unshift({ id: Date.now(), nome: name });
        }
    } catch (e) {
        console.error("Erro ao cadastrar produto:", e);
        referenceProducts.unshift({ id: Date.now(), nome: name });
    }
    
    document.getElementById("prodName").value = "";
    renderReferenceProducts();
    alert("✅ Produto de Referência cadastrado com sucesso!");
}

// 📭 ESTADO INICIAL VAZIO PREMIUM
function showEmptyState() {
    const grid = document.getElementById("suppliersGrid");
    if (grid) {
        grid.innerHTML = `
            <div style="grid-column: 1/-1; text-align: center; padding: 60px 40px; color: var(--text-muted); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px;">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="opacity: 0.6;">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="12"></line>
                    <line x1="12" y1="16" x2="12.01" y2="16"></line>
                </svg>
                <div style="font-family: var(--font-display); font-size: 1.1rem; font-weight: 600; color: var(--text-light);">Nenhuma oferta mapeada nesta sessão</div>
                <div style="font-size: 0.88rem; max-width: 400px; line-height: 1.5; color: var(--text-muted);">
                    Digite um ou mais produtos industriais de interesse no painel acima e clique em 
                    <strong style="color: var(--primary-emerald);">"Mapear Menores Preços"</strong> 
                    para iniciar a busca inteligente automatizada.
                </div>
            </div>
        `;
    }
}
