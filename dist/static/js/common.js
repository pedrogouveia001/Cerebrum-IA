let invoke = null;
if (window.__TAURI__) {
    invoke = window.__TAURI__.core.invoke;
} else {
    // Modo navegador (Acesso móvel do iPhone)
    invoke = async function(cmd, args) {
        try {
            const response = await fetch('/api/invoke', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ cmd, args: args || {} })
            });
            if (!response.ok) {
                const errText = await response.text();
                throw new Error(errText || `Erro HTTP ${response.status}`);
            }
            const data = await response.json();
            if (data.error) {
                throw new Error(data.error);
            }
            return data.result;
        } catch (e) {
            console.error("Erro na chamada da API:", e);
            throw e;
        }
    };
}


// Read user from localStorage
let currentUser = null;
try {
    const userStr = localStorage.getItem('cerebrum_user');
    if (userStr) {
        currentUser = JSON.parse(userStr);
    }
} catch (e) {
    console.error("Error loading user session", e);
}

// Route guard: Check auth requirements
const currentPath = window.location.pathname.split('/').pop() || 'index.html';
const isAuthPage = currentPath === 'login.html' || currentPath === 'register.html' || currentPath === 'index.html';

if (!currentUser && !isAuthPage) {
    // Redirect to login if not authenticated
    window.location.href = 'login.html';
} else if (currentUser && isAuthPage && currentPath !== 'index.html') {
    // Redirect to dashboard if already authenticated and trying to access login/register
    window.location.href = 'dashboard.html';
}

// Initialize Theme
if (currentUser && currentUser.tema) {
    document.documentElement.setAttribute('data-theme', currentUser.tema);
} else {
    document.documentElement.setAttribute('data-theme', 'dark');
}

// Render Header and Footer on DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
    renderHeader();
    renderFooter();
    renderStoredFlashMessages();
});

function renderHeader() {
    const headerContainer = document.getElementById('app-header-container');
    if (!headerContainer) return;

    let navHtml = '';
    if (currentUser) {
        navHtml = `
            <a href="dashboard.html" class="nav-link"><i class="fa-solid fa-chart-line"></i> Painel</a>
            <a href="study.html" class="nav-link"><i class="fa-solid fa-graduation-cap"></i> Estudar</a>
            <a href="chat.html" class="nav-link"><i class="fa-solid fa-robot"></i> Tutor IA</a>
            <a href="conceitos.html" class="nav-link"><i class="fa-solid fa-lightbulb"></i> Conceitos</a>
            <a href="stats.html" class="nav-link"><i class="fa-solid fa-chart-pie"></i> Estatísticas</a>
            <a href="baralho.html" class="nav-link"><i class="fa-solid fa-layer-group"></i> Baralho</a>
            <a href="import.html" class="nav-link"><i class="fa-solid fa-file-import"></i> Importar</a>
            <a href="settings.html" class="nav-link"><i class="fa-solid fa-gear"></i> Config.</a>
            <a href="how_it_works.html" class="nav-link"><i class="fa-solid fa-circle-info"></i> Como Funciona</a>
            <a href="#" id="logout-btn" class="nav-btn-logout"><i class="fa-solid fa-right-from-bracket"></i> Sair</a>
        `;
    } else {
        navHtml = `
            <a href="login.html" class="nav-link">Entrar</a>
            <a href="register.html" class="nav-btn-signup">Cadastrar</a>
        `;
    }

    headerContainer.innerHTML = `
        <header class="app-header">
            <div class="header-container">
                <a href="${currentUser ? 'dashboard.html' : 'login.html'}" class="app-logo">
                    <i class="fa-solid fa-brain logo-icon"></i>
                    <span class="logo-text">Cerebrum<span class="logo-accent">.IA</span></span>
                </a>
                <nav class="app-nav">
                    ${navHtml}
                </nav>
            </div>
        </header>
    `;

    // Active link highlighting
    const navLinks = headerContainer.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href && currentPath.includes(href)) {
            link.classList.add('active');
        }
    });

    // Logout event handler
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            localStorage.removeItem('cerebrum_user');
            setFlashMessage('Você saiu do sistema.', 'info');
            window.location.href = 'login.html';
        });
    }
}

function renderFooter() {
    const footerContainer = document.getElementById('app-footer-container');
    if (!footerContainer) return;

    footerContainer.innerHTML = `
        <footer class="app-footer">
            <p>&copy; 2026 Cerebrum.IA &mdash; Sistema de Repetição Espaçada com Inteligência Comportamental</p>
        </footer>
    `;
}

// Flash notifications utilities
function setFlashMessage(message, category) {
    sessionStorage.setItem('flash_message', JSON.stringify({ message, category }));
}

function renderStoredFlashMessages() {
    const stored = sessionStorage.getItem('flash_message');
    if (stored) {
        try {
            const { message, category } = JSON.parse(stored);
            showFlash(message, category);
        } catch (e) {
            console.error(e);
        }
        sessionStorage.removeItem('flash_message');
    }
}

function showFlash(message, category) {
    const container = document.getElementById('flash-messages-container');
    if (!container) return;

    const div = document.createElement('div');
    div.className = `flash-message alert-${category || 'info'}`;
    
    let iconClass = 'fa-circle-info';
    if (category === 'success') iconClass = 'fa-circle-check';
    else if (category === 'danger') iconClass = 'fa-triangle-exclamation';
    else if (category === 'warning') iconClass = 'fa-circle-exclamation';

    div.innerHTML = `
        <i class="fa-solid ${iconClass} alert-icon"></i>
        <span class="alert-text">${message}</span>
    `;

    container.appendChild(div);

    // Auto dismiss after 5s
    setTimeout(() => {
        div.style.opacity = '0';
        div.style.transition = 'opacity 0.5s ease';
        setTimeout(() => div.remove(), 500);
    }, 5000);
}

// Open PDF in default viewer via Tauri command
function openPdfFile(filename, page) {
    if (invoke) {
        invoke('open_pdf', { filename, page })
            .catch(err => console.error("Erro ao abrir PDF:", err));
    } else {
        console.log("Fora do Tauri. PDF:", filename, "Página:", page);
    }
}
