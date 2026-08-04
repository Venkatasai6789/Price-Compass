// PRICECOMPASS // MODERN CLIENT ENGINE (2026 EDITION)

const API_BASE = '/api/v1';

// Helper to proxy external image URLs to bypass CORS and anti-hotlinking
function getProductImageUrl(url) {
  if (!url) return '/static/logos/placeholder.svg';
  if (url.startsWith('/static/') || url.startsWith('data:')) return url;
  if (url.startsWith('/api/v1/image-proxy')) return url;
  return `/api/v1/image-proxy?url=${encodeURIComponent(url)}`;
}

// Global App State
const state = {
  user: null,
  token: localStorage.getItem('token') || null,
  activeCategory: 'all',
  searchQuery: '',
  searchSort: 'relevance',
  watchlist: [],
  currentProduct: null,
  trendingItems: [],
  hoveringNode: false
};

// INITIALIZE APP
document.addEventListener('DOMContentLoaded', () => {
  initAuth();
  loadCategories();
  loadTrendingDeals();
  setupEventListeners();
  runTelemetryLoop();
  bindRadarEvents();
  
  // Apply 3D tilt to primary hero dashboard card
  const heroRadar = document.getElementById('hero-radar-card');
  if (heroRadar) {
    init3DTilt(heroRadar);
  }
});

// AUTHENTICATION MANAGEMENT
async function initAuth() {
  if (state.token) {
    try {
      const response = await fetch(`${API_BASE}/auth/me`, {
        headers: { 'Authorization': `Bearer ${state.token}` }
      });
      if (response.ok) {
        const user = await response.json();
        state.user = user;
        updateUserUI();
        loadWatchlist();
      } else {
        logout(false); // Silent logout on expired session
      }
    } catch (err) {
      console.error('Failed to verify session:', err);
      state.user = null;
      updateUserUI();
    }
  } else {
    updateUserUI();
  }
}

function logout(notify = true) {
  state.token = null;
  state.user = null;
  state.watchlist = [];
  localStorage.removeItem('token');
  updateUserUI();
  if (notify) {
    showToast('LOGGED OUT SUCCESSFULLY');
  }
  
  // Reset active state
  closeDrawer();
  syncDockActive('dock-btn-deals');
}

function updateUserUI() {
  const container = document.getElementById('auth-nav-container');
  if (!container) return;

  if (state.user) {
    container.innerHTML = `
      <div class="user-profile-menu">
        <span class="user-welcome">HI, <strong>${state.user.username.toUpperCase()}</strong></span>
        <button class="btn btn-secondary btn-sm" id="btn-logout">LOGOUT</button>
      </div>
    `;
    const logoutBtn = document.getElementById('btn-logout');
    if (logoutBtn) logoutBtn.addEventListener('click', () => logout(true));
  } else {
    container.innerHTML = `<button class="btn btn-secondary btn-sm" id="btn-header-login">LOGIN</button>`;
    const loginBtn = document.getElementById('btn-header-login');
    if (loginBtn) loginBtn.addEventListener('click', () => showAuthModal('login'));
  }
  updateWatchlistBadge();
}

// WATCHLIST BADGE
function updateWatchlistBadge() {
  const badge = document.getElementById('nav-watchlist-count');
  if (!badge) return;

  if (state.user && state.watchlist.length > 0) {
    badge.textContent = state.watchlist.length;
    badge.style.display = 'inline-block';
  } else {
    badge.style.display = 'none';
  }
}

// EVENT LISTENERS SETUP
function setupEventListeners() {
  // Navigation / logo click -> Home reset
  const logo = document.getElementById('logo-trigger');
  if (logo) {
    logo.addEventListener('click', (e) => {
      e.preventDefault();
      resetToHome();
    });
  }

  const homeBtn = document.getElementById('nav-btn-home');
  if (homeBtn) {
    homeBtn.addEventListener('click', (e) => {
      e.preventDefault();
      resetToHome();
    });
  }
  
  // Watchlist nav trigger (desktop)
  const watchlistBtn = document.getElementById('nav-btn-watchlist');
  if (watchlistBtn) {
    watchlistBtn.addEventListener('click', (e) => {
      e.preventDefault();
      openWatchlistDrawer();
    });
  }
  
  // Header search submission
  const searchForm = document.getElementById('header-search-form');
  if (searchForm) {
    searchForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const q = document.getElementById('header-search-input').value.trim();
      if (q) performSearch(q);
    });
  }

  // Sort change handler
  const sortSelect = document.getElementById('grid-sort-select');
  if (sortSelect) {
    sortSelect.addEventListener('change', (e) => {
      state.searchSort = e.target.value;
      if (state.searchQuery) {
        performSearch(state.searchQuery, false);
      }
    });
  }

  // URL Form Lookup handler
  const urlForm = document.getElementById('hero-url-form');
  if (urlForm) {
    urlForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const url = document.getElementById('hero-url-input').value.trim();
      if (url) lookupProductURL(url);
    });
  }

  // Price Drop Alert Form
  const dropsForm = document.getElementById('drops-alert-form');
  if (dropsForm) {
    dropsForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const product = document.getElementById('alert-product-name').value;
      showToast(`ALERT CREATED FOR ${product.toUpperCase()}`);
      e.target.reset();
    });
  }

  // Modals & Drawer dismissals
  document.getElementById('btn-modal-close').addEventListener('click', hideModal);
  document.getElementById('btn-drawer-close').addEventListener('click', closeDrawer);
  
  // Backdrop dismissals
  document.getElementById('app-modal-backdrop').addEventListener('click', (e) => {
    if (e.target.id === 'app-modal-backdrop') hideModal();
  });
  document.getElementById('app-drawer-backdrop').addEventListener('click', (e) => {
    if (e.target.id === 'app-drawer-backdrop') closeDrawer();
  });

  // Footer navigation triggers
  document.getElementById('footer-link-home').addEventListener('click', (e) => {
    e.preventDefault();
    resetToHome();
  });
  document.getElementById('footer-link-watchlist').addEventListener('click', (e) => {
    e.preventDefault();
    openWatchlistDrawer();
  });
  document.getElementById('footer-link-lookup').addEventListener('click', (e) => {
    e.preventDefault();
    const urlContainer = document.querySelector('.url-lookup-container');
    if (urlContainer) {
      urlContainer.scrollIntoView({ behavior: 'smooth', block: 'center' });
      document.getElementById('hero-url-input').focus();
    }
  });

  // Category Bar Buttons click delegation
  const categoryContainer = document.getElementById('category-pills-list');
  if (categoryContainer) {
    categoryContainer.addEventListener('click', (e) => {
      const btn = e.target.closest('.category-btn');
      if (!btn) return;
      
      const categoryId = btn.dataset.id;
      state.activeCategory = categoryId;
      
      // Update active visuals
      document.querySelectorAll('.category-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      if (state.searchQuery) {
        performSearch(state.searchQuery, false);
      } else {
        loadTrendingDeals();
      }
    });
  }

  // Mobile Dock Buttons listeners
  const dockHome = document.getElementById('dock-btn-deals');
  if (dockHome) {
    dockHome.addEventListener('click', () => {
      resetToHome();
      syncDockActive('dock-btn-deals');
    });
  }

  const dockSearch = document.getElementById('dock-btn-search');
  if (dockSearch) {
    dockSearch.addEventListener('click', () => {
      showMobileSearchModal();
      syncDockActive('dock-btn-search');
    });
  }

  const dockWatch = document.getElementById('dock-btn-watchlist');
  if (dockWatch) {
    dockWatch.addEventListener('click', () => {
      openWatchlistDrawer();
      syncDockActive('dock-btn-watchlist');
    });
  }

  const dockAuth = document.getElementById('dock-btn-auth');
  if (dockAuth) {
    dockAuth.addEventListener('click', () => {
      handleMobileAuthNav();
      syncDockActive('dock-btn-auth');
    });
  }
}

// RESET TO HOME STATE
function resetToHome() {
  state.searchQuery = '';
  const searchInput = document.getElementById('header-search-input');
  if (searchInput) searchInput.value = '';
  
  const heroView = document.getElementById('hero-view');
  if (heroView) heroView.style.display = 'block';
  
  const filtersBar = document.getElementById('search-filters-bar');
  if (filtersBar) filtersBar.style.display = 'none';
  
  const homeBtn = document.getElementById('nav-btn-home');
  if (homeBtn) homeBtn.classList.add('active');
  
  loadTrendingDeals();
  syncDockActive('dock-btn-deals');
}

// MODAL FLOWS
function showModalContent(html) {
  const container = document.getElementById('modal-content-area');
  const backdrop = document.getElementById('app-modal-backdrop');
  
  container.innerHTML = html;
  backdrop.classList.add('open');
}

function hideModal() {
  const backdrop = document.getElementById('app-modal-backdrop');
  backdrop.classList.remove('open');
  
  // Clear mobile active dock classes if modal closes
  if (window.innerWidth <= 768) {
    syncDockActive('dock-btn-deals');
  }
}

// AUTH MODAL TEMPLATE RENDERERS
function showAuthModal(viewType = 'login') {
  if (viewType === 'login') {
    showModalContent(`
      <div id="auth-login-view" class="auth-login-view">
        <h2 class="auth-title">SIGN IN // PRICECOMPASS</h2>
        <p class="auth-subtitle">Verify credentials to synchronize watches, targets, and pricing indices.</p>
        <div class="alert alert-error" id="login-error-alert" style="display: none;"></div>
        <form id="login-form">
          <div class="form-group">
            <label for="login-email">EMAIL ADDRESS</label>
            <input type="email" id="login-email" required placeholder="name@domain.com">
          </div>
          <div class="form-group">
            <label for="login-password">PASSWORD</label>
            <input type="password" id="login-password" required placeholder="••••••••">
          </div>
          <button type="submit" class="btn btn-primary btn-block auth-submit">LOG IN</button>
        </form>
        <p class="auth-footer">DON'T HAVE AN ACCOUNT? <a href="#" id="link-show-register">REGISTER HERE</a></p>
      </div>
    `);
    
    document.getElementById('login-form').addEventListener('submit', handleLoginSubmit);
    document.getElementById('link-show-register').addEventListener('click', (e) => {
      e.preventDefault();
      showAuthModal('register');
    });
  } else {
    showModalContent(`
      <div id="auth-register-view" class="auth-register-view">
        <h2 class="auth-title">CREATE ACCOUNT</h2>
        <p class="auth-subtitle">Subscribe to unlimited watchlist entries and hourly parallel crawlers.</p>
        <div class="alert alert-error" id="register-error-alert" style="display: none;"></div>
        <form id="register-form">
          <div class="form-row">
            <div class="form-group">
              <label for="reg-first-name">FIRST NAME</label>
              <input type="text" id="reg-first-name" required placeholder="John">
            </div>
            <div class="form-group">
              <label for="reg-last-name">LAST NAME</label>
              <input type="text" id="reg-last-name" required placeholder="Doe">
            </div>
          </div>
          <div class="form-group">
            <label for="reg-username">USERNAME</label>
            <input type="text" id="reg-username" required minlength="3" placeholder="johndoe">
          </div>
          <div class="form-group">
            <label for="reg-email">EMAIL ADDRESS</label>
            <input type="email" id="reg-email" required placeholder="john@doe.com">
          </div>
          <div class="form-group">
            <label for="reg-password">PASSWORD</label>
            <input type="password" id="reg-password" required minlength="6" placeholder="MIN 6 CHARACTERS">
          </div>
          <button type="submit" class="btn btn-primary btn-block auth-submit">REGISTER</button>
        </form>
        <p class="auth-footer">ALREADY HAVE AN ACCOUNT? <a href="#" id="link-show-login">SIGN IN HERE</a></p>
      </div>
    `);

    document.getElementById('register-form').addEventListener('submit', handleRegisterSubmit);
    document.getElementById('link-show-login').addEventListener('click', (e) => {
      e.preventDefault();
      showAuthModal('login');
    });
  }
}

// MOBILE DOCK AUTH TRIGGER
function handleMobileAuthNav() {
  if (state.user) {
    showModalContent(`
      <div class="user-account-modal-view">
        <h2 class="auth-title">YOUR ACCOUNT</h2>
        <p class="auth-subtitle font-geom">LOGGED IN AS <strong>${state.user.username.toUpperCase()}</strong></p>
        <div style="background-color: var(--bg-input); border: 1px solid var(--border-dim); padding: 1.5rem; border-radius: var(--border-radius-md); margin-bottom: 2rem;">
          <p style="font-size: 0.8rem; color: var(--text-secondary); margin-bottom: 0.75rem; font-family: var(--font-geom);">EMAIL: <strong>${state.user.email}</strong></p>
          <p style="font-size: 0.8rem; color: var(--text-secondary); font-family: var(--font-geom);">NAME: <strong>${state.user.first_name} ${state.user.last_name}</strong></p>
        </div>
        <button class="btn btn-primary btn-block" id="btn-modal-logout">LOG OUT</button>
      </div>
    `);
    document.getElementById('btn-modal-logout').addEventListener('click', () => {
      hideModal();
      logout(true);
    });
  } else {
    showAuthModal('login');
  }
}

// MOBILE SEARCH OVERLAY TRIGGER
function showMobileSearchModal() {
  showModalContent(`
    <div class="mobile-search-modal-view">
      <h2 class="auth-title">SCAN PRICECOMPASS</h2>
      <p class="auth-subtitle">Search live retailer sheets for matched comparisons.</p>
      <form id="mobile-search-form" style="display:flex; flex-direction:column; gap:1.25rem; margin-top:1.5rem;">
        <div class="form-group" style="margin-bottom:0;">
          <input type="search" id="mobile-search-input" placeholder="SEARCH SHOES, CABLES, LAPTOPS..." required style="width:100%;" autofocus>
        </div>
        <button type="submit" class="btn btn-primary btn-block" style="padding:14px;">EXECUTE SCAN</button>
      </form>
    </div>
  `);
  
  const mInput = document.getElementById('mobile-search-input');
  if (mInput) mInput.focus();

  document.getElementById('mobile-search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const q = document.getElementById('mobile-search-input').value.trim();
    if (q) {
      hideModal();
      performSearch(q);
    }
  });
}

// SYNC ACTIVE CLASSES IN BOTTOM DOCK
function syncDockActive(activeId) {
  document.querySelectorAll('.mobile-dock-btn').forEach(btn => {
    if (btn.id === activeId) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
}

// WATCHLIST DRAWER FLOWS
function openWatchlistDrawer() {
  const backdrop = document.getElementById('app-drawer-backdrop');
  backdrop.classList.add('open');
  renderWatchlistBody();
}

function closeDrawer() {
  const backdrop = document.getElementById('app-drawer-backdrop');
  backdrop.classList.remove('open');
  
  // Clear active dock classes on closing drawer
  if (window.innerWidth <= 768) {
    syncDockActive('dock-btn-deals');
  }
}

function renderWatchlistBody() {
  const container = document.getElementById('app-drawer-body');
  if (!container) return;
  
  if (!state.user) {
    container.innerHTML = `
      <div class="watchlist-logged-out">
        <svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
        <h3>SIGN IN REQUIRED</h3>
        <p>Log in to map and sync saved items across devices.</p>
        <button class="btn btn-secondary btn-sm" id="btn-watchlist-login" style="margin-top:0.5rem;">SIGN IN</button>
      </div>
    `;
    document.getElementById('btn-watchlist-login').addEventListener('click', () => {
      closeDrawer();
      showAuthModal('login');
    });
    return;
  }

  if (state.watchlist.length === 0) {
    container.innerHTML = `
      <div class="watchlist-empty">
        <svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
        <h3>WATCHLIST EMPTY</h3>
        <p>Save items from searches to track their pricing progress.</p>
      </div>
    `;
  } else {
    container.innerHTML = `
      <div class="watchlist-items-container">
        ${state.watchlist.map(item => {
          const imgUrl = getProductImageUrl(item.image_url);

          return `
            <div class="watchlist-item" data-id="${item.product_id}">
              <div class="watchlist-item-img">
                <img src="${imgUrl}" alt="${item.canonical_title}" onerror="window.handleImageError(this, '${item.brand}')">
              </div>
              
              <div class="watchlist-item-details">
                <span class="watchlist-item-title">${item.canonical_title}</span>
                <div class="watchlist-item-price-row">
                  <span class="watchlist-item-price">₹${item.best_price.toLocaleString()}</span>
                  <span class="watchlist-item-store">via ${item.best_store.toUpperCase()}</span>
                </div>
              </div>

              <button class="watchlist-item-delete" data-id="${item.product_id}" aria-label="Remove">&times;</button>
            </div>
          `;
        }).join('')}
      </div>
    `;

    // Attach listeners
    container.querySelectorAll('.watchlist-item').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target.closest('.watchlist-item-delete')) return;
        closeDrawer();
        showProductDetails(el.dataset.id);
      });
    });

    container.querySelectorAll('.watchlist-item-delete').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        toggleFavorite(btn.dataset.id);
      });
    });
  }
}

// API CALLS: CATEGORIES LIST
async function loadCategories() {
  try {
    const r = await fetch(`${API_BASE}/categories`);
    const data = await r.json();
    renderCategories(data.categories);
  } catch (err) {
    console.error('Failed to load categories:', err);
  }
}

function renderCategories(categories) {
  const container = document.getElementById('category-pills-list');
  if (!container) return;

  const icons = {
    grid: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>',
    smartphone: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>',
    shirt: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.38 3.46L16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.85 5.68a2 2 0 0 0 2 1.71h1.07a2 2 0 0 1 2 2v6.23a2 2 0 0 0 2 2h3.36a2 2 0 0 0 2-2v-6.23a2 2 0 0 1 2-2h1.07a2 2 0 0 0 2-1.71l.85-5.68a2 2 0 0 0-1.34-2.23z"/></svg>',
    footprints: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 16v-2.38C4 11.5 5.88 9.85 6 7c.1-3 1-5 2.5-6 1.4 0 2 1.2 1.5 3-.4 1.7 0 3 .8 3.7.8.7 1.2 2 1.2 3.3V16c0 1.1-.9 2-2 2H6a2 2 0 0 1-2-2zM15 16v-2.38C15 11.5 13.12 9.85 13 7c-.1-3-1-5-2.5-6-1.4 0-2 1.2-1.5 3 .4 1.7 0 3-.8 3.7-.8.7-1.2 2-1.2 3.3V16c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2z"/></svg>',
    cpu: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2" ry="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="15" x2="23" y2="15"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="15" x2="4" y2="15"/></svg>',
    home: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>'
  };

  container.innerHTML = categories.map(cat => {
    const activeClass = cat.id === state.activeCategory ? 'active' : '';
    const icon = icons[cat.icon] || icons.grid;
    return `
      <button class="category-btn ${activeClass}" data-id="${cat.id}" role="tab" aria-selected="${cat.id === state.activeCategory ? 'true' : 'false'}">
        ${icon}
        <span>${cat.label.toUpperCase()}</span>
      </button>
    `;
  }).join('');
}

// API CALLS: TRENDING DEALS
async function loadTrendingDeals() {
  renderSkeletons(4);
  document.getElementById('grid-title-display').textContent = 'TRENDING DEALS';
  document.getElementById('grid-meta-display').textContent = 'PRE-FETCHED DYNAMICALLY';

  try {
    let url = `${API_BASE}/products/trending?limit=8`;
    if (state.activeCategory !== 'all') {
      url += `&category=${state.activeCategory}`;
    }
    const r = await fetch(url);
    const data = await r.json();
    state.trendingItems = data.trending;
    
    renderProductCards(state.trendingItems);
    
    if (data.last_refreshed) {
      const date = new Date(data.last_refreshed);
      document.getElementById('grid-meta-display').textContent = `REFRESHED ${date.toLocaleTimeString()}`;
    }
  } catch (err) {
    console.error(err);
    renderEmptyResults();
  }
}

// API CALLS: SEARCH PRODUCTS
async function performSearch(query, updateInput = true) {
  if (!query) return;
  state.searchQuery = query;

  if (updateInput) {
    const searchInput = document.getElementById('header-search-input');
    if (searchInput) searchInput.value = query.toUpperCase();
  }

  // Hide hero visual & switch navigation
  const heroView = document.getElementById('hero-view');
  if (heroView) heroView.style.display = 'none';
  
  const filtersBar = document.getElementById('search-filters-bar');
  if (filtersBar) filtersBar.style.display = 'block';
  
  document.getElementById('grid-title-display').textContent = `SEARCH: "${query.toUpperCase()}"`;
  document.getElementById('grid-meta-display').textContent = 'SCRAPING LIVE NETWORKS...';
  renderSkeletons(4);

  // Sync dock layout for mobile
  syncDockActive('dock-btn-search');

  try {
    let url = `${API_BASE}/products/search?q=${encodeURIComponent(query)}&sort=${state.searchSort}`;
    if (state.activeCategory !== 'all') {
      url += `&category=${state.activeCategory}`;
    }

    const r = await fetch(url);
    if (!r.ok) throw new Error('Search failed');
    const data = await r.json();

    if (data.results && data.results.length > 0) {
      renderProductCards(data.results);
      document.getElementById('grid-meta-display').textContent = `${data.results.length} DEALS MATCHED LIVE`;
    } else {
      renderEmptyResults();
    }
  } catch (err) {
    console.error(err);
    showToast('SCRAPER BUSY or CRAWL FAILURE', 'error');
    renderEmptyResults();
  }
}

// API CALLS: URL LOOKUP
async function lookupProductURL(url) {
  showModalContent(`
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 320px; text-align: center; gap: 1.5rem; padding: 2rem;">
      <div class="radar-pulse-dot" style="width: 24px; height: 24px; background-color: var(--accent-blue);"></div>
      <h3 style="font-family: var(--font-geom); font-weight: 800; letter-spacing: 1px; font-size:1.1rem;">CRAWLER LOOKUP ACTIVE</h3>
      <p style="color: var(--text-secondary); font-size: 0.8rem; max-width: 300px; line-height:1.6;">Crawling target details, parsing catalog ID, and looking up alternate e-commerce listings...</p>
    </div>
  `);
  
  try {
    const r = await fetch(`${API_BASE}/products/lookup-url`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: url })
    });

    if (r.ok) {
      const product = await r.json();
      state.currentProduct = product;
      renderProductDetailModal(product);
      showToast('PRODUCT IDENTIFIED');
    } else {
      const err = await r.json();
      hideModal();
      showToast(err.detail || 'UNSUPPORTED LINK or PARSING FAILURE', 'error');
    }
  } catch (err) {
    console.error(err);
    hideModal();
    showToast('CRAWLER API CONGESTION', 'error');
  }
}

// RENDER SKELETON CARDS
function renderSkeletons(count = 4) {
  const grid = document.getElementById('main-products-grid');
  if (!grid) return;
  
  let cards = '';
  for (let i = 0; i < count; i++) {
    cards += `<div class="skeleton-card"></div>`;
  }
  grid.innerHTML = cards;
}

// RENDER PRODUCT GRID
function renderProductCards(products) {
  const grid = document.getElementById('main-products-grid');
  if (!grid) return;

  grid.innerHTML = products.map(product => {
    const isFav = state.watchlist.some(f => f.product_id === product.product_id);
    const saveClass = isFav ? 'active' : '';
    
    const imgUrl = getProductImageUrl(product.image_url);
    const storeLogo = product.platforms && product.platforms[0] ? product.platforms[0].store_logo : '/static/logos/placeholder.svg';

    return `
      <div class="product-card tilt-card" data-id="${product.product_id}">
        <button class="btn-favorite-card ${saveClass}" data-id="${product.product_id}" aria-label="Toggle watchlist">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="${isFav ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>
          </svg>
        </button>
        
        <div class="product-img-wrap">
          <img src="${imgUrl}" alt="${product.canonical_title}" onerror="window.handleImageError(this, '${product.brand}')">
          ${product.discount_percent > 0 ? `<div class="card-discount-tag">-${product.discount_percent}%</div>` : ''}
        </div>

        <div class="product-info">
          <span class="product-brand">${product.brand}</span>
          <h3 class="product-title">${product.canonical_title}</h3>
          
          <div class="rating-row">
            <svg class="star-icon" xmlns="http://www.w3.org/2000/svg" width="11" height="11" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
            <span><strong>${product.rating ? product.rating.toFixed(1) : '0.0'}</strong> (${product.review_count || 0})</span>
          </div>
        </div>

        <div class="price-row">
          <div class="price-col">
            <span class="price-label">BEST PRICE</span>
            <span class="best-price-value">₹${product.best_price.toLocaleString()}</span>
          </div>
          
          <div class="store-badge">
            <img src="${storeLogo}" alt="${product.best_store}">
            <span class="store-badge-text">${product.best_store.toUpperCase()}</span>
          </div>
        </div>
      </div>
    `;
  }).join('');

  // Attach card interaction listeners
  grid.querySelectorAll('.product-card').forEach(card => {
    // 3D tilt initialization
    init3DTilt(card);

    card.addEventListener('click', (e) => {
      if (e.target.closest('.btn-favorite-card')) return;
      showProductDetails(card.dataset.id);
    });
  });

  // Watchlist buttons action hook
  grid.querySelectorAll('.btn-favorite-card').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      toggleFavorite(btn.dataset.id);
    });
  });
}

function renderEmptyResults() {
  const grid = document.getElementById('main-products-grid');
  if (!grid) return;

  grid.innerHTML = `
    <div class="empty-state" style="grid-column: 1 / -1;">
      <svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/></svg>
      <h3>NO MATCHES DISCOVERED</h3>
      <p>Our scanners bypassed checks but found no matches. Modify query spelling or check alternative parameters.</p>
    </div>
  `;
}

// API CALLS: DETAILS MODAL
async function showProductDetails(id) {
  showModalContent(`
    <div style="display: flex; align-items: center; justify-content: center; height: 320px; width: 100%;">
      <div class="radar-pulse-dot" style="width: 20px; height: 20px; background-color: var(--accent-blue);"></div>
    </div>
  `);

  try {
    const r = await fetch(`${API_BASE}/products/${id}`);
    if (!r.ok) throw new Error('Product details missing');
    const product = await r.json();
    state.currentProduct = product;
    renderProductDetailModal(product);
  } catch (err) {
    console.error(err);
    hideModal();
    showToast('PRODUCT DETAILS UNAVAILABLE', 'error');
  }
}

function renderProductDetailModal(product) {
  const isFav = state.watchlist.some(f => f.product_id === product.product_id);
  const saveLabel = isFav ? 'REMOVE WATCHLIST' : 'ADD WATCHLIST';
  const saveIconFill = isFav ? 'currentColor' : 'none';
  const imgUrl = getProductImageUrl(product.image_url);

  const html = `
    <div class="product-detail-modal-layout">
      <!-- Left column visual -->
      <div class="modal-product-visual">
        <div class="modal-img-wrap">
          <img src="${imgUrl}" alt="${product.canonical_title}" onerror="window.handleImageError(this, '${product.brand}')">
        </div>
        <button class="btn btn-secondary btn-block" id="modal-btn-save-detail" data-id="${product.product_id}">
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="${saveIconFill}" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>
          </svg>
          <span>${saveLabel}</span>
        </button>
      </div>

      <!-- Right column details -->
      <div class="modal-product-info">
        <div>
          <span class="modal-brand">${product.brand}</span>
          <h2 class="modal-title font-geom">${product.canonical_title}</h2>
          
          <div class="rating-row" style="margin-top:0.4rem;">
            <svg class="star-icon" xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
            <span><strong>${product.rating ? product.rating.toFixed(1) : '0.0'}</strong> (${product.review_count || 0} REVIEWS)</span>
          </div>
        </div>

        ${product.description ? `<p class="modal-desc">${product.description}</p>` : ''}

        <!-- Price Analyzer Panel -->
        <div class="modal-price-analysis">
          <div class="analysis-best-store">
            <span class="analysis-label">LOWEST PRICE CRAWLED</span>
            <span class="analysis-best-price">₹${product.best_price.toLocaleString()}</span>
            <span class="analysis-best-store-name">AT ${product.best_store.toUpperCase()}</span>
          </div>
          <div class="analysis-refresh-col">
            <button class="btn btn-secondary btn-sm" id="modal-btn-refresh" data-id="${product.product_id}">
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
              <span>REFRESH CRAWL</span>
            </button>
          </div>
        </div>

        <!-- comparison offers -->
        <div class="comparison-table-section">
          <div class="comparison-header-row">
            <span class="comparison-title font-geom">COMPARE OFFERS</span>
            <span class="analysis-label" style="font-size:0.6rem;">CRAWLED: ${new Date(product.last_updated).toLocaleTimeString()}</span>
          </div>

          <div class="comparison-grid">
            ${product.platforms.map(plat => {
              const isBest = plat.label === 'Best price';
              const rowClass = isBest ? 'best-deal' : '';
              const storeLogo = plat.store_logo || '/static/logos/placeholder.svg';
              return `
                <div class="comparison-row ${rowClass}">
                  <div class="comparison-store">
                    <img src="${storeLogo}" alt="${plat.store}">
                    <span class="comparison-store-name">${plat.store.toUpperCase()}</span>
                  </div>
                  
                  <div class="comparison-price-info">
                    <span class="comparison-value">₹${plat.price.toLocaleString()}</span>
                    <div style="display:flex; gap:6px;">
                      ${plat.mrp > plat.price ? `<span class="comparison-mrp">₹${plat.mrp.toLocaleString()}</span>` : ''}
                      ${plat.discount_percent > 0 ? `<span class="comparison-discount">-${plat.discount_percent}%</span>` : ''}
                    </div>
                  </div>

                  <div class="comparison-action">
                    <a href="${plat.product_url}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm" style="font-size:0.65rem;">
                      <span>VISIT</span>
                      <svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
                    </a>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>
      </div>
    </div>
  `;

  showModalContent(html);

  // Hook details triggers
  document.getElementById('modal-btn-save-detail').addEventListener('click', () => {
    toggleFavorite(product.product_id);
    setTimeout(() => showProductDetails(product.product_id), 300);
  });

  document.getElementById('modal-btn-refresh').addEventListener('click', async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.querySelector('span').textContent = 'SCANNING...';
    btn.querySelector('svg').style.animation = 'spin 1.2s linear infinite';

    try {
      const r = await fetch(`${API_BASE}/products/${product.product_id}/refresh`, { method: 'POST' });
      if (r.ok) {
        showToast('COMPLETED RE-SCAN');
        showProductDetails(product.product_id);
      } else {
        showToast('REFRESH QUEUE OVERLOADED', 'error');
        btn.disabled = false;
        btn.querySelector('span').textContent = 'REFRESH CRAWL';
        btn.querySelector('svg').style.animation = 'none';
      }
    } catch (err) {
      console.error(err);
      showToast('SCAN PIPELINE UNREACHABLE', 'error');
      btn.disabled = false;
      btn.querySelector('span').textContent = 'REFRESH CRAWL';
      btn.querySelector('svg').style.animation = 'none';
    }
  });
}

// WATCHLIST API INTERFACE
async function loadWatchlist() {
  if (!state.token) return;
  try {
    const r = await fetch(`${API_BASE}/favorites`, {
      headers: { 'Authorization': `Bearer ${state.token}` }
    });
    if (r.ok) {
      const data = await r.json();
      state.watchlist = data.favorites;
      updateWatchlistBadge();
      
      // Sync list body
      const drawerOpen = document.getElementById('app-drawer-backdrop').classList.contains('open');
      if (drawerOpen) {
        renderWatchlistBody();
      }
    }
  } catch (err) {
    console.error('Failed to load favorites:', err);
  }
}

async function toggleFavorite(id) {
  if (!state.user) {
    showToast('AUTHENTICATION REQUIRED', 'error');
    showAuthModal('login');
    return;
  }

  const isFav = state.watchlist.some(f => f.product_id === id);
  const method = isFav ? 'DELETE' : 'POST';

  try {
    const r = await fetch(`${API_BASE}/favorites/${id}`, {
      method: method,
      headers: { 'Authorization': `Bearer ${state.token}` }
    });

    if (r.ok) {
      if (isFav) {
        state.watchlist = state.watchlist.filter(f => f.product_id !== id);
        showToast('ITEM REMOVED');
      } else {
        // Fetch matches from states
        let prod = state.trendingItems.find(p => p.product_id === id);
        if (!prod && state.currentProduct && state.currentProduct.product_id === id) prod = state.currentProduct;
        
        if (prod) {
          state.watchlist.push(prod);
        } else {
          loadWatchlist();
        }
        showToast('ITEM SAVED');
      }
      
      syncSaveButtonsState(id, !isFav);
      updateWatchlistBadge();
      
      // Update sidebar drawer contents
      const drawerOpen = document.getElementById('app-drawer-backdrop').classList.contains('open');
      if (drawerOpen) {
        renderWatchlistBody();
      }
    } else {
      showToast('WATCHLIST SYNC FAILED', 'error');
    }
  } catch (err) {
    console.error(err);
    showToast('IDENTITY SYNC TIMEOUT', 'error');
  }
}

function syncSaveButtonsState(productId, isSaved) {
  document.querySelectorAll(`.btn-favorite-card[data-id="${productId}"]`).forEach(btn => {
    if (isSaved) {
      btn.classList.add('active');
      btn.querySelector('svg').setAttribute('fill', 'currentColor');
    } else {
      btn.classList.remove('active');
      btn.querySelector('svg').setAttribute('fill', 'none');
    }
  });
}

// LOG IN SUBMISSION HANDLER
async function handleLoginSubmit(e) {
  e.preventDefault();
  const email = document.getElementById('login-email').value;
  const password = document.getElementById('login-password').value;
  const errorAlert = document.getElementById('login-error-alert');

  if (errorAlert) errorAlert.style.display = 'none';

  try {
    const r = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });

    const data = await r.json();
    if (r.ok) {
      state.token = data.access_token;
      state.user = data.user;
      localStorage.setItem('token', data.access_token);
      
      hideModal();
      updateUserUI();
      loadWatchlist();
      showToast(`WELCOME, ${data.user.first_name.toUpperCase()}!`);
    } else {
      errorAlert.textContent = data.detail || 'INVALID EMAIL or PASSWORD';
      errorAlert.style.display = 'block';
    }
  } catch (err) {
    console.error(err);
    if (errorAlert) {
      errorAlert.textContent = 'IDENTITY SERVICE UNREACHABLE';
      errorAlert.style.display = 'block';
    }
  }
}

// REGISTER SUBMISSION HANDLER
async function handleRegisterSubmit(e) {
  e.preventDefault();
  const first_name = document.getElementById('reg-first-name').value;
  const last_name = document.getElementById('reg-last-name').value;
  const username = document.getElementById('reg-username').value;
  const email = document.getElementById('reg-email').value;
  const password = document.getElementById('reg-password').value;
  const errorAlert = document.getElementById('register-error-alert');

  if (errorAlert) errorAlert.style.display = 'none';

  try {
    const r = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ first_name, last_name, username, email, password })
    });

    const data = await r.json();
    if (r.ok) {
      showToast('ACCOUNT CREATED');
      showAuthModal('login');
      const loginEmail = document.getElementById('login-email');
      if (loginEmail) loginEmail.value = email;
    } else {
      errorAlert.textContent = data.detail || 'REGISTRATION ERROR';
      errorAlert.style.display = 'block';
    }
  } catch (err) {
    console.error(err);
    if (errorAlert) {
      errorAlert.textContent = 'IDENTITY SERVICE UNREACHABLE';
      errorAlert.style.display = 'block';
    }
  }
}

// TOAST SYSTEMS
function showToast(message, type = 'success') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type === 'error' ? 'error' : ''}`;
  
  const icon = type === 'success' 
    ? '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
    : '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>';
    
  toast.innerHTML = `
    ${icon}
    <span>${message.toUpperCase()}</span>
  `;
  
  container.appendChild(toast);
  
  setTimeout(() => {
    toast.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(12px)';
    setTimeout(() => toast.remove(), 400);
  }, 3000);
}

// 3D TILT ANIMATION FUNCTION (FOR LAPTOPS)
function init3DTilt(el) {
  // Disable 3D transforms on mobile/touch viewports for ergonomics
  if (window.innerWidth <= 768) return;

  el.addEventListener('mousemove', (e) => {
    const rect = el.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    // Relative percentages from center of card
    const xc = rect.width / 2;
    const yc = rect.height / 2;
    
    // Limits rotation angle to max 8-10 degrees
    const angleX = ((yc - y) / yc) * 8;
    const angleY = ((x - xc) / xc) * 8;
    
    el.style.setProperty('--rx', `${angleX}deg`);
    el.style.setProperty('--ry', `${angleY}deg`);
  });
  
  el.addEventListener('mouseleave', () => {
    el.style.setProperty('--rx', '0deg');
    el.style.setProperty('--ry', '0deg');
  });
}

// RADER DASHBOARD TELEMETRY LOOP
const TELEMETRY_PHRASES = [
  "STANDBY // CROSS-STORE COMPASS ONLINE",
  "BYPASSING SECURE SHIELDS [AJIO]...",
  "CRAWLING AMAZON IN: MATCHING BEST DEALS...",
  "NORMALIZING CRAWLER DATA MAPS...",
  "SYSTEM OK // CACHE INDEX FREE: 98.4%",
  "SCAN ENGINE: ACTIVE CRAWL WORKERS = 24",
  "FLIPKART GATEWAY: MATCH COMPLETED [OK]",
  "SECURITY BYPASS: MEESHO SCRAPING RESILIENT"
];
let telemetryIndex = 0;

function runTelemetryLoop() {
  const terminalText = document.getElementById('telemetry-terminal-text');
  const speedRate = document.getElementById('telemetry-speed-rate');
  if (!terminalText || !speedRate) return;
  
  setInterval(() => {
    if (state.hoveringNode) return;
    
    telemetryIndex = (telemetryIndex + 1) % TELEMETRY_PHRASES.length;
    terminalText.textContent = TELEMETRY_PHRASES[telemetryIndex];
    
    // Simulate real-time scraping latency fluctuations
    const randomLatency = Math.floor(Math.random() * 320) + 140;
    speedRate.textContent = `LATENCY: ${randomLatency}ms`;
  }, 4000);
}

// RADAR MOUSE NODES INTERACTION (COMPARISON DASHBOARD INTERACTIVE HOVERS)
function bindRadarEvents() {
  const terminalText = document.getElementById('telemetry-terminal-text');
  const speedRate = document.getElementById('telemetry-speed-rate');
  const mockPriceVal = document.getElementById('radar-mock-price');
  if (!terminalText || !speedRate || !mockPriceVal) return;

  const nodes = document.querySelectorAll('.radar-node');
  let cheapestNode = null;
  
  // Find the initially cheapest node (which has active-cheapest class)
  nodes.forEach(node => {
    if (node.classList.contains('active-cheapest')) {
      cheapestNode = node;
    }
  });

  nodes.forEach(node => {
    const label = node.querySelector('.radar-node-label').textContent;
    const query = node.dataset.query;
    const price = node.dataset.price;
    
    node.addEventListener('mouseenter', () => {
      state.hoveringNode = true;
      terminalText.textContent = `COMPARE: ${label} // QUERY = "${query.toUpperCase()}"`;
      speedRate.textContent = `STATUS: ACTIVE SCAN`;
      
      // Update central mock card price
      mockPriceVal.textContent = price;
      
      // Toggle active visual highlight
      nodes.forEach(n => n.classList.remove('active-cheapest'));
      node.classList.add('active-cheapest');
    });
    
    node.addEventListener('mouseleave', () => {
      state.hoveringNode = false;
      terminalText.textContent = "CRAWL COMPLETED // STANDBY";
      speedRate.textContent = `LATENCY: 0ms`;
      
      // Reset to cheapest node price
      if (cheapestNode) {
        mockPriceVal.textContent = cheapestNode.dataset.price;
        nodes.forEach(n => n.classList.remove('active-cheapest'));
        cheapestNode.classList.add('active-cheapest');
      }
    });
    
    node.addEventListener('click', () => {
      performSearch(query);
    });
  });
}

// IMAGE ERROR FALLBACK SYSTEM
window.handleImageError = (img, brand) => {
  img.style.display = 'none';
  const parent = img.parentElement;
  if (!parent) return;

  const fallback = document.createElement('div');
  fallback.style.width = '100%';
  fallback.style.height = '100%';
  fallback.style.display = 'flex';
  fallback.style.flexDirection = 'column';
  fallback.style.alignItems = 'center';
  fallback.style.justifyContent = 'center';
  fallback.style.backgroundColor = 'var(--bg-input)';
  fallback.style.color = 'var(--text-muted)';
  fallback.style.borderRadius = 'var(--border-radius-sm)';
  fallback.style.border = '1px dashed var(--border-dim)';
  fallback.style.fontFamily = 'var(--font-geom)';
  fallback.style.userSelect = 'none';

  fallback.innerHTML = `
    <span style="font-family: var(--font-display); font-size: 2.25rem; font-weight: 800; color: var(--text-dim);">${brand ? brand.charAt(0).toUpperCase() : 'P'}</span>
    <span style="font-size: 0.6rem; font-weight: 700; letter-spacing: 1.5px; color: var(--text-dim); text-transform: uppercase; margin-top: 0.25rem;">NO IMAGE</span>
  `;

  parent.appendChild(fallback);
};
