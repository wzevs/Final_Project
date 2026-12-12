/* ============================================================
   GEEKSPOT — storefront logic
   - კატალოგი: data/products.json (გენერირდება scripts/export_site_catalog.py-ით)
   - fallback: ჩაშენებული ნიმუში, თუ JSON არ იტვირთება (მაგ. file://)
   ============================================================ */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  /* ---------- Icons (inline SVG, stroke) ---------- */
  const ICONS = {
    gpu: `<svg viewBox="0 0 64 64"><rect x="6" y="18" width="52" height="26" rx="3"/><circle cx="22" cy="31" r="8"/><circle cx="42" cy="31" r="8"/><path d="M22 23v16M14 31h16M42 23v16M34 31h16"/><path d="M10 44v6h22"/><path d="M14 50h4M20 50h4M26 50h4"/></svg>`,
    cpu: `<svg viewBox="0 0 64 64"><rect x="16" y="16" width="32" height="32" rx="3"/><rect x="25" y="25" width="14" height="14"/><path d="M24 16V8M32 16V8M40 16V8M24 56v-8M32 56v-8M40 56v-8M16 24H8M16 32H8M16 40H8M56 24h-8M56 32h-8M56 40h-8"/></svg>`,
    mb: `<svg viewBox="0 0 64 64"><rect x="8" y="8" width="48" height="48" rx="3"/><rect x="18" y="18" width="16" height="16"/><path d="M40 18h8v6h-8zM40 30h8v6h-8zM18 42h30M18 48h20"/><circle cx="48" cy="46" r="3"/></svg>`,
    ram: `<svg viewBox="0 0 64 64"><rect x="6" y="20" width="52" height="22" rx="2"/><path d="M12 26h8v10h-8zM24 26h8v10h-8zM36 26h8v10h-8zM48 26h4v10h-4z"/><path d="M10 42v6M18 42v6M26 42v6M34 42v6M42 42v6M50 42v6"/></svg>`,
    storage: `<svg viewBox="0 0 64 64"><rect x="10" y="14" width="44" height="36" rx="3"/><path d="M10 38h44"/><circle cx="20" cy="26" r="3"/><circle cx="20" cy="44" r="2"/><path d="M28 26h18"/></svg>`,
    psu: `<svg viewBox="0 0 64 64"><rect x="8" y="14" width="48" height="36" rx="3"/><circle cx="24" cy="32" r="10"/><path d="M24 22v20M14 32h20"/><path d="M42 24h8M42 32h8M42 40h8"/></svg>`,
    case: `<svg viewBox="0 0 64 64"><rect x="14" y="6" width="36" height="52" rx="3"/><path d="M22 6v52"/><circle cx="36" cy="18" r="6"/><circle cx="36" cy="34" r="6"/><circle cx="36" cy="50" r="6"/></svg>`,
    cooling: `<svg viewBox="0 0 64 64"><rect x="8" y="8" width="48" height="48" rx="4"/><circle cx="32" cy="32" r="5"/><path d="M32 27c0-8 4-14 10-14-3 6-5 10-10 14zM37 32c8 0 14 4 14 10-6-3-10-5-14-10zM32 37c0 8-4 14-10 14 3-6 5-10 10-14zM27 32c-8 0-14-4-14-10 6 3 10 5 14 10z"/></svg>`,
    monitor: `<svg viewBox="0 0 64 64"><rect x="6" y="10" width="52" height="32" rx="2"/><path d="M32 42v10M20 52h24"/><path d="M14 36l10-10 8 6 10-12 8 8" /></svg>`,
    keyboard: `<svg viewBox="0 0 64 64"><rect x="4" y="18" width="56" height="28" rx="3"/><path d="M12 26h4M20 26h4M28 26h4M36 26h4M44 26h4M12 33h4M20 33h4M28 33h4M36 33h4M44 33h4M16 40h32"/></svg>`,
    mouse: `<svg viewBox="0 0 64 64"><rect x="18" y="8" width="28" height="48" rx="14"/><path d="M32 8v16M18 24h28"/><path d="M32 14v6"/></svg>`,
    headset: `<svg viewBox="0 0 64 64"><path d="M12 36v-6a20 20 0 0 1 40 0v6"/><rect x="8" y="34" width="10" height="16" rx="3"/><rect x="46" y="34" width="10" height="16" rx="3"/><path d="M50 50v4a6 6 0 0 1-6 6h-8"/></svg>`,
    mic: `<svg viewBox="0 0 64 64"><rect x="24" y="6" width="16" height="30" rx="8"/><path d="M16 28a16 16 0 0 0 32 0M32 44v12M22 56h20"/></svg>`,
    pad: `<svg viewBox="0 0 64 64"><rect x="6" y="14" width="52" height="36" rx="3"/><path d="M6 24h52"/></svg>`,
    chair: `<svg viewBox="0 0 64 64"><path d="M20 10h24v24H20z"/><path d="M16 34h32v8H16zM32 42v10M20 58l12-6 12 6"/></svg>`,
    laptop: `<svg viewBox="0 0 64 64"><rect x="12" y="12" width="40" height="28" rx="2"/><path d="M4 48h56l-4 6H8z"/></svg>`,
    network: `<svg viewBox="0 0 64 64"><rect x="6" y="36" width="52" height="14" rx="3"/><path d="M14 43h4M22 43h4"/><path d="M44 36V14M44 14l-6 6M44 14l6 6"/></svg>`,
    cable: `<svg viewBox="0 0 64 64"><path d="M14 10v16a10 10 0 0 0 20 0V14a8 8 0 0 1 16 0v40"/><rect x="8" y="4" width="12" height="8"/></svg>`,
    cart: `<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>`,
    arrow: `<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>`,
  };

  /* ---------- Category rules ---------- */
  const has = (list) => (p) => list.includes(p.category);
  const rx = (re) => (p) => re.test(p.name);
  const not = (fn) => (p) => !fn(p);
  const all = (...fns) => (p) => fns.every((f) => f(p));
  const any = (...fns) => (p) => fns.some((f) => f(p));

  const isNotebook = rx(/notebook|laptop|ლეპტოპ|ნოუთბუქ/i);
  const isBag = rx(/ჩანთა|bag|backpack|sleeve|ზურგჩანთა/i);

  const CATEGORIES = [
    { id: "gpu", label: "ვიდეო ბარათები", en: "GRAPHICS CARDS", match: all(any(has(["Video Cards", "VGA", "ვიდეო ბარათები"]), rx(/GeForce|Radeon|RTX\s?\d{4}|RX\s?\d{4}/i)), not(isNotebook)) },
    { id: "cpu", label: "პროცესორები", en: "PROCESSORS", match: all(any(has(["Processors", "CPU", "პროცესორები"]), rx(/^(AMD|Intel)\s+(Ryzen|Core)/i)), not(isNotebook)) },
    { id: "mb", label: "დედა დაფები", en: "MOTHERBOARDS", match: has(["Motherboard", "Motherboards", "დედა დაფები"]) },
    { id: "ram", label: "ოპერატიული", en: "MEMORY", match: all(any(has(["RAM", "ოპერატიული"]), rx(/\bDDR[45]\b/i)), rx(/DDR|DIMM|SODIMM/i)) },
    { id: "storage", label: "SSD / მეხსიერება", en: "STORAGE", match: has(["Storage", "SSD", "External SSD", "მყარი დისკები", "Flash Drive", "SD Card"]) },
    { id: "psu", label: "კვების ბლოკები", en: "POWER SUPPLIES", match: all(has(["PSU", "კვების ბლოკები"]), not(rx(/\bUSB\b/i))) },
    { id: "case", label: "ქეისები", en: "CASES", match: all(has(["Cases", "Computer Case", "Computer case", "ქეისები"]), not(isBag)) },
    { id: "cooling", label: "გაგრილება", en: "COOLING", match: has(["Cooling", "Cooler", "Liquid Cooler", "Case Fan", "Case fan", "ქულერები", "Notebook Cooler", "თერმოპასტა", "Thermal Paste"]) },
    { id: "monitor", label: "მონიტორები", en: "MONITORS", match: all(has(["მონიტორები"]), not(rx(/mount|საკიდი|\barm\b|stand/i))) },
    { id: "keyboard", label: "კლავიატურები", en: "KEYBOARDS", match: has(["კლავიატურები"]) },
    { id: "mouse", label: "მაუსები", en: "MICE", match: has(["მაუსები"]) },
    { id: "headset", label: "ყურსასმენები", en: "HEADSETS", match: has(["ყურსასმენები"]) },
    { id: "mic", label: "მიკროფონები", en: "MICROPHONES", match: has(["მიკროფონები", "Microphones"]) },
    { id: "pad", label: "მაუსპედები", en: "MOUSEPADS", match: has(["მაუსპედი"]) },
    { id: "chair", label: "ავეჯი", en: "FURNITURE", match: has(["სკამები/მაგიდები"]) },
    { id: "laptop", label: "ლეპტოპები", en: "LAPTOPS", match: any(has(["ლეპტოპები"]), all(rx(/^Notebook\//i), not(has(["Video Cards"])))) },
    { id: "network", label: "ქსელი და UPS", en: "NETWORK & UPS", match: has(["Router", "Routers", "UPS", "Surge Protector", "Wi-Fi Adapter"]) },
    { id: "cable", label: "კაბელები", en: "CABLES", match: (p) => p.group === "კაბელები და ადაპტერები" },
  ];
  const CAT_BY_ID = Object.fromEntries(CATEGORIES.map((c) => [c.id, c]));
  const GRID_CATS = ["gpu", "cpu", "mb", "monitor", "keyboard", "headset", "psu", "cooling", "mouse", "case"];
  const TAB_CATS = ["gpu", "cpu", "mb", "ram", "storage", "monitor", "keyboard", "mouse", "headset", "case", "cooling", "psu"];
  const PAGE = 8;

  /* ---------- Fallback sample catalog ---------- */
  const SAMPLE = {
    generated_at: null,
    currency: "₾",
    products: [
      { id: 1, sku: "90YV0LX0-M0NA00", brand: "ASUS", name: "ASUS GeForce RTX 5080 16GB GDDR7 OC PRIME", price: 5699, category: "VGA", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 2, sku: "11348-02-20G", brand: "Sapphire", name: "SAPPHIRE Radeon RX 9070 XT 16GB GDDR6 PURE GAMING OC", price: 2699, category: "VGA", group: "PC კომპონენტები", stock: "ბოლო ერთეულები" },
      { id: 3, sku: "100-100000910WOF", brand: "AMD", name: "AMD Ryzen 7 7800X3D 8-Core 4.2GHz AM5", price: 1399, category: "Processors", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 4, sku: "9117E57002", brand: "MSI", name: "MSI Motherboard B840 GAMING PLUS WIFI sAM5 DDR5 ATX", price: 549, category: "Motherboard", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 5, sku: "90LM0CS0-B01371", brand: "ASUS", name: 'Monitor Asus 27" ROG Strix XG27UCGR 4K 162Hz / FHD 485Hz dual mode', price: 1605, category: "მონიტორები", group: "მონიტორები", stock: "მარაგშია" },
      { id: 6, sku: "RZ03-04691800-R3M1", brand: "RAZER", name: "Razer BlackWidow V4 Mechanical Keyboard, Yellow Switch, RGB", price: 499, category: "კლავიატურები", group: "აქსესუარები", stock: "მარაგშია" },
      { id: 7, sku: "RZ0405170100R3M1", brand: "RAZER", name: "Razer Kraken V4 Wireless Gaming Headset, RGB", price: 549, category: "ყურსასმენები", group: "აქსესუარები", stock: "მარაგშია" },
      { id: 8, sku: "KF560C36BBEAK2-32", brand: "Kingston", name: "Kingston FURY Beast RGB 32GB (2x16) DDR5 6000MHz CL36", price: 489, category: "RAM", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 9, sku: "TR-PA120SE", brand: "THERMALRIGHT", name: "Thermalright Peerless Assassin 120 SE Dual Tower CPU Cooler", price: 169, category: "Cooling", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 10, sku: "ZM-P7", brand: "Zalman", name: "Zalman P30 Mesh Micro-ATX Case, 3x ARGB Fans", price: 229, category: "Cases", group: "PC კომპონენტები", stock: "ბოლო ერთეულები" },
      { id: 11, sku: "PS-TPD-0850FNFAGE-3", brand: "Thermaltake", name: "Thermaltake Toughpower GF3 850W 80+ Gold ATX 3.0", price: 449, category: "PSU", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 12, sku: "SNV3S/1000G", brand: "Kingston", name: "Kingston NV3 1TB NVMe PCIe 4.0 SSD", price: 229, category: "SSD", group: "PC კომპონენტები", stock: "მარაგშია" },
      { id: 13, sku: "62000", brand: "Logitech", name: "Logitech G PRO X SUPERLIGHT 2 Wireless Gaming Mouse, Black", price: 489, category: "მაუსები", group: "აქსესუარები", stock: "მარაგშია" },
      { id: 14, sku: "90LM0AP1-B01171", brand: "ASUS", name: 'Monitor Asus 31.5" TUF Gaming VG32WQ3B 2560x1440 180Hz Curved', price: 859, category: "მონიტორები", group: "მონიტორები", stock: "მარაგშია" },
      { id: 15, sku: "RZ03-02360100-R3M1", brand: "RAZER", name: "Razer Joro Ultra Low-Profile Wireless Keyboard, RGB", price: 399, category: "კლავიატურები", group: "აქსესუარები", stock: "მარაგშია" },
      { id: 16, sku: "GV-N5070WF3OC-12GD", brand: "GIGABYTE", name: "GIGABYTE GeForce RTX 5070 WINDFORCE OC 12GB GDDR7", price: 2399, category: "Video Cards", group: "PC კომპონენტები", stock: "მარაგშია" },
    ],
  };

  /* ---------- State ---------- */
  const state = {
    products: [],
    byCat: {},
    activeTab: "gpu",
    shown: PAGE,
    cart: loadCart(),
  };

  /* ---------- Helpers ---------- */
  const fmtPrice = (n) => `${Math.round(n).toLocaleString("en-US").replace(/,/g, "\u2009")}`;
  const escape = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const initials = (brand) => (brand || "GS").replace(/[^A-Za-z0-9ა-ჰ]/g, "").slice(0, 2).toUpperCase() || "GS";

  function categorize(products) {
    const byCat = {};
    for (const c of CATEGORIES) byCat[c.id] = [];
    for (const p of products) {
      for (const c of CATEGORIES) {
        if (c.match(p)) { byCat[c.id].push(p); p._cat = p._cat || c.id; break; }
      }
    }
    // premium first — ყველაზე ძვირი პირველ რიგში, შემდეგ ბრენდი
    for (const id in byCat) byCat[id].sort((a, b) => b.price - a.price);
    return byCat;
  }

  function loadCart() {
    try { return JSON.parse(localStorage.getItem("gs_cart") || "[]"); } catch { return []; }
  }
  function saveCart() { localStorage.setItem("gs_cart", JSON.stringify(state.cart)); }

  /* ---------- Rendering ---------- */
  function renderCategoryGrid() {
    const grid = $("[data-cat-grid]");
    if (!grid) return;
    grid.innerHTML = GRID_CATS.map((id) => {
      const c = CAT_BY_ID[id];
      const count = (state.byCat[id] || []).length;
      return `
        <a class="cat reveal" href="#featured" data-cat="${id}">
          ${count ? `<span class="cat__count">${count}</span>` : ""}
          <div class="cat__icon">${ICONS[id]}</div>
          <div class="cat__label"><span>${escape(c.label)}</span>${ICONS.arrow}</div>
        </a>`;
    }).join("");
    observeReveal(grid);
  }

  function renderTabs() {
    const tabs = $("[data-featured-tabs]");
    if (!tabs) return;
    const available = TAB_CATS.filter((id) => (state.byCat[id] || []).length);
    if (!available.includes(state.activeTab)) state.activeTab = available[0] || "gpu";
    tabs.innerHTML = available.map((id) => `
      <button type="button" role="tab" class="tab ${id === state.activeTab ? "is-active" : ""}" data-tab="${id}" aria-selected="${id === state.activeTab}">
        ${escape(CAT_BY_ID[id].label)}
      </button>`).join("");
  }

  function productCard(p, i) {
    const low = p.stock === "ბოლო ერთეულები";
    const icon = ICONS[p._cat] || ICONS.cpu;
    const media = p.image
      ? `<img src="${escape(p.image)}" alt="${escape(p.name)}" loading="lazy" />`
      : `<span class="product__mono">${escape(initials(p.brand))}</span><span class="product__ico">${icon}</span>`;
    return `
      <article class="product" style="animation-delay:${Math.min(i, 7) * 50}ms" data-id="${p.id}">
        <div class="product__media">
          ${media}
          <span class="product__badge ${low ? "product__badge--low" : ""}">${escape(p.stock || "მარაგშია")}</span>
        </div>
        <div class="product__body">
          <div class="product__brand">${escape(p.brand || "GeekSpot")}</div>
          <h3 class="product__name" title="${escape(p.name)}">${escape(p.name)}</h3>
          <div class="product__cat">${escape(CAT_BY_ID[p._cat]?.label || p.category)} · SKU ${escape(p.sku)}</div>
        </div>
        <div class="product__foot">
          <div class="product__price">${fmtPrice(p.price)}<small>₾</small></div>
          <button type="button" class="product__add" aria-label="კალათაში დამატება" data-add="${p.id}">${ICONS.cart}</button>
        </div>
      </article>`;
  }

  function renderProducts() {
    const grid = $("[data-product-grid]");
    const more = $("[data-load-more]");
    if (!grid) return;
    const list = state.byCat[state.activeTab] || [];
    const slice = list.slice(0, state.shown);
    grid.innerHTML = slice.length
      ? slice.map(productCard).join("")
      : `<div class="product-grid__empty">ამ კატეგორიაში პროდუქტები ჯერ არ არის</div>`;
    if (more) more.hidden = list.length <= state.shown;
  }

  function setTab(id, scroll = false) {
    if (!CAT_BY_ID[id]) return;
    state.activeTab = id;
    state.shown = PAGE;
    renderTabs();
    renderProducts();
    if (scroll) $("#featured")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderMeta(catalog) {
    const el = $("[data-catalog-meta]");
    if (!el) return;
    const total = state.products.length;
    if (catalog.generated_at) {
      const d = new Date(catalog.generated_at);
      el.textContent = `${total.toLocaleString("en-US")} პროდუქტი მარაგში · განახლდა ${d.toLocaleDateString("ka-GE", { day: "2-digit", month: "short" })} ${d.toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`;
    } else {
      el.textContent = `${total} პროდუქტი · დემო კატალოგი`;
    }
  }

  /* ---------- Cart ---------- */
  function addToCart(id, btn) {
    const p = state.products.find((x) => x.id === Number(id));
    if (!p) return;
    const line = state.cart.find((x) => x.id === p.id);
    if (line) line.qty += 1; else state.cart.push({ id: p.id, qty: 1 });
    saveCart();
    renderCart();
    toast(`დაემატა · ${p.brand} ${fmtPrice(p.price)} ₾`);
    if (btn) { btn.classList.add("is-added"); setTimeout(() => btn.classList.remove("is-added"), 700); }
  }

  function removeFromCart(id) {
    state.cart = state.cart.filter((x) => x.id !== Number(id));
    saveCart();
    renderCart();
  }

  function renderCart() {
    const count = state.cart.reduce((s, l) => s + l.qty, 0);
    const badge = $("[data-cart-count]");
    if (badge) { badge.textContent = count; badge.hidden = count === 0; }
    const items = $("[data-cart-items]");
    const total = $("[data-cart-total]");
    if (!items) return;
    const lines = state.cart.map((l) => ({ ...l, p: state.products.find((x) => x.id === l.id) })).filter((l) => l.p);
    items.innerHTML = lines.length
      ? lines.map((l) => `
        <div class="cart__item">
          <div>
            <div class="name">${escape(l.p.name)}</div>
            <div class="meta"><span>${escape(l.p.brand)}</span><span>×${l.qty}</span><button type="button" class="remove" data-remove="${l.id}">წაშლა</button></div>
          </div>
          <div class="price">${fmtPrice(l.p.price * l.qty)} ₾</div>
        </div>`).join("")
      : `<div class="cart__empty">კალათა ცარიელია</div>`;
    if (total) total.textContent = `${fmtPrice(lines.reduce((s, l) => s + l.p.price * l.qty, 0))} ₾`;
  }

  /* ---------- Toast ---------- */
  let toastTimer;
  function toast(msg) {
    const el = $("[data-toast]");
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }

  /* ---------- Search ---------- */
  function openSearch() {
    const s = $("[data-search]");
    if (!s) return;
    s.hidden = false;
    document.body.classList.add("no-scroll");
    setTimeout(() => $("[data-search-input]")?.focus(), 30);
  }
  function closeSearch() {
    const s = $("[data-search]");
    if (!s) return;
    s.hidden = true;
    document.body.classList.remove("no-scroll");
  }
  function runSearch(q) {
    const box = $("[data-search-results]");
    if (!box) return;
    const query = q.trim().toLowerCase();
    if (query.length < 2) {
      box.innerHTML = `<p class="search__hint">დაიწყე წერა — ვეძებთ ბრენდში, დასახელებასა და SKU-ში</p>`;
      return;
    }
    const terms = query.split(/\s+/).filter(Boolean);
    const hits = state.products
      .filter((p) => {
        const hay = `${p.brand} ${p.name} ${p.sku} ${p.category}`.toLowerCase();
        return terms.every((t) => hay.includes(t));
      })
      .slice(0, 30);
    if (!hits.length) {
      box.innerHTML = `<p class="search__hint">„${escape(q)}" — ვერაფერი მოიძებნა</p>`;
      return;
    }
    const hl = (text) => {
      let out = escape(text);
      for (const t of terms) out = out.replace(new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "ig"), "<mark>$1</mark>");
      return out;
    };
    box.innerHTML = hits.map((p) => `
      <div class="search__item" data-add="${p.id}" role="button" tabindex="0">
        <div>
          <div class="search__brand">${hl(p.brand)}</div>
          <div class="search__name">${hl(p.name)}</div>
          <div class="search__cat">${escape(CAT_BY_ID[p._cat]?.label || p.category)} · ${escape(p.sku)} · ${escape(p.stock)}</div>
        </div>
        <div class="search__price">${fmtPrice(p.price)} ₾</div>
      </div>`).join("");
  }

  /* ---------- Hero slider ---------- */
  function initHero() {
    const hero = $("[data-hero]");
    if (!hero) return;
    const slides = $$("[data-slide]", hero);
    const dotsWrap = $("[data-hero-dots]", hero);
    const pauseBtn = $("[data-hero-pause]", hero);
    const DUR = 7000;
    let idx = 0, timer = null, paused = false;
    hero.style.setProperty("--hero-dur", `${DUR}ms`);

    dotsWrap.innerHTML = slides.map((_, i) => `<button type="button" class="hero__dot ${i === 0 ? "is-active" : ""}" aria-label="სლაიდი ${i + 1}" data-dot="${i}"></button>`).join("");
    const dots = $$("[data-dot]", dotsWrap);

    function go(n) {
      idx = (n + slides.length) % slides.length;
      slides.forEach((s, i) => s.classList.toggle("is-active", i === idx));
      dots.forEach((d, i) => {
        d.classList.remove("is-active");
        if (i === idx) { void d.offsetWidth; d.classList.add("is-active"); }
      });
      hero.dataset.accent = slides[idx].dataset.accent || "yellow";
      restart();
    }
    function restart() {
      clearTimeout(timer);
      if (!paused) timer = setTimeout(() => go(idx + 1), DUR);
    }
    dots.forEach((d) => d.addEventListener("click", () => go(Number(d.dataset.dot))));
    pauseBtn?.addEventListener("click", () => {
      paused = !paused;
      hero.classList.toggle("is-paused", paused);
      if (paused) clearTimeout(timer); else go(idx);
    });
    document.addEventListener("visibilitychange", () => { if (document.hidden) clearTimeout(timer); else restart(); });
    hero.dataset.accent = slides[0].dataset.accent || "yellow";
    restart();
  }

  /* ---------- Reveal on scroll ---------- */
  const io = "IntersectionObserver" in window
    ? new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("is-visible"); io.unobserve(e.target); } });
    }, { threshold: 0.12 })
    : null;
  function observeReveal(root = document) {
    $$(".reveal", root).forEach((el) => (io ? io.observe(el) : el.classList.add("is-visible")));
  }

  /* ---------- Wire up ---------- */
  function bindEvents() {
    // header scroll
    const header = $("#header");
    const onScroll = () => header?.classList.toggle("is-scrolled", window.scrollY > 8);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();

    // burger
    $("[data-menu-toggle]")?.addEventListener("click", () => document.body.classList.toggle("menu-open"));

    // mega menu toggle (click for touch / keyboard)
    $$(".has-mega > .nav__link").forEach((btn) => {
      btn.addEventListener("click", () => {
        const li = btn.closest(".nav__item");
        const open = li.classList.toggle("is-open");
        btn.setAttribute("aria-expanded", String(open));
      });
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".has-mega")) $$(".has-mega.is-open").forEach((li) => li.classList.remove("is-open"));
    });

    // delegated: category links, tabs, add to cart, remove
    document.addEventListener("click", (e) => {
      const catLink = e.target.closest("[data-cat]");
      if (catLink) {
        e.preventDefault();
        document.body.classList.remove("menu-open");
        $$(".has-mega.is-open").forEach((li) => li.classList.remove("is-open"));
        setTab(catLink.dataset.cat, true);
        return;
      }
      const tab = e.target.closest("[data-tab]");
      if (tab) { setTab(tab.dataset.tab); return; }
      const add = e.target.closest("[data-add]");
      if (add) { addToCart(add.dataset.add, add.classList.contains("product__add") ? add : null); return; }
      const rm = e.target.closest("[data-remove]");
      if (rm) { removeFromCart(rm.dataset.remove); return; }
    });

    $("[data-load-more]")?.addEventListener("click", () => { state.shown += PAGE; renderProducts(); });

    // search
    $("[data-search-open]")?.addEventListener("click", openSearch);
    $("[data-search-close]")?.addEventListener("click", closeSearch);
    $("[data-search]")?.addEventListener("click", (e) => { if (e.target === e.currentTarget) closeSearch(); });
    $("[data-search-input]")?.addEventListener("input", (e) => runSearch(e.target.value));
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openSearch(); }
      if (e.key === "Escape") { closeSearch(); closeCart(); document.body.classList.remove("menu-open"); }
    });

    // cart
    $("[data-cart-open]")?.addEventListener("click", () => { $("[data-cart]").hidden = false; document.body.classList.add("no-scroll"); });
    $("[data-cart-close]")?.addEventListener("click", closeCart);
    $("[data-cart]")?.addEventListener("click", (e) => { if (e.target === e.currentTarget) closeCart(); });

    // newsletter
    $("[data-newsletter]")?.addEventListener("submit", (e) => {
      e.preventDefault();
      toast("მადლობა — გამოწერა გააქტიურდა");
      e.target.reset();
    });
  }
  function closeCart() {
    const c = $("[data-cart]");
    if (c && !c.hidden) { c.hidden = true; document.body.classList.remove("no-scroll"); }
  }

  /* ---------- Boot ---------- */
  async function loadCatalog() {
    try {
      const res = await fetch("data/products.json", { cache: "no-store" });
      if (!res.ok) throw new Error(res.statusText);
      const data = await res.json();
      if (!Array.isArray(data.products) || !data.products.length) throw new Error("empty");
      return data;
    } catch (err) {
      console.info("[GeekSpot] products.json ვერ ჩაიტვირთა — დემო კატალოგი", err?.message);
      return SAMPLE;
    }
  }

  async function init() {
    bindEvents();
    initHero();
    $$(".duo__card, .cine__card, .build, .guide, .section__head").forEach((el) => el.classList.add("reveal"));
    observeReveal();

    const catalog = await loadCatalog();
    state.products = catalog.products;
    state.byCat = categorize(state.products);
    renderCategoryGrid();
    renderTabs();
    renderProducts();
    renderMeta(catalog);
    renderCart();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
