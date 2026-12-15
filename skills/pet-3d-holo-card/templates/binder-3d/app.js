import { HoloCardStage } from './card2-webgl.js';
import { OrbitalCardStage } from './card3-orbital-webgl.js';

const $ = (id) => document.getElementById(id);

let config = null;
let flippedCount = 1; // 0 = closed leather cover; 1 = spread 1 (pages 1-2); 2 = spread 2 (pages 3-4)
const sheetEls = [];

let activeCard = null;
let activePocketEl = null;
let activeStage = null;
const stages = new Map(); // cardId -> HoloCardStage | OrbitalCardStage
let isAnimatingTransition = false;

const params = new URLSearchParams(window.location.search);
if (params.get('clean') === '1') {
  document.body.classList.add('clean-capture');
}

async function ensureStage(card) {
  if (stages.has(card.id)) return stages.get(card.id);
  const host = document.createElement('div');
  host.className = 'webgl-stage-slot';
  host.dataset.cardId = card.id;
  host.style.cssText = 'position:absolute;inset:0;display:none;';
  $('webgl-stage').appendChild(host);

  let st = null;
  if (card.engine === 'webgl-6layer') {
    st = new HoloCardStage(host, card.assetBase, card.name);
  } else if (card.engine === 'webgl-orbital') {
    st = new OrbitalCardStage(host, card.assetBase, card.name, { cats: card.cats, deckScale: card.deckScale });
  }
  if (!st) return null;
  await st.init();
  stages.set(card.id, { stage: st, host });
  return stages.get(card.id);
}

async function initBinder() {
  const res = await fetch('./binder-config.json');
  config = await res.json();

  build3DSheets();
  updateBookSpread();
  bindChromeControls();

  // Pre-warm flagship WebGL2 cards in background so clicking opens in 0ms!
  for (const p of config.pages) {
    for (const c of p.slots) {
      if (c && (c.engine === 'webgl-6layer' || c.engine === 'webgl-orbital')) {
        await ensureStage(c);
      }
    }
  }

  const openParam = params.get('open');
  if (openParam && findCardById(openParam)) {
    const c = findCardById(openParam);
    const el = document.querySelector(`.pocket-card[data-card-id="${openParam}"]`);
    if (el) openCardImmediate(c, el);
  } else if (window.location.hash === '#card2') {
    const c = findCardById('card2');
    const el = document.querySelector('.pocket-card[data-card-id="card2"]');
    if (c && el) openCardImmediate(c, el);
  }

  window.__binder = {
    ready: true,
    openCard: (id = 'card2') => {
      const c = findCardById(id);
      const el = document.querySelector(`.pocket-card[data-card-id="${id}"]`);
      if (c && el) return extractCardFromPocket(c, el);
    },
    openCardInstant: (id = 'card2') => {
      const c = findCardById(id);
      const el = document.querySelector(`.pocket-card[data-card-id="${id}"]`);
      if (c && el) openCardImmediate(c, el);
    },
    closeCard: () => returnCardToSleeve(),
    setTilt: (deg, pitch = 3, instant = false) => activeStage?.setTilt(deg, pitch, instant),
    setFlashlight: (lx, ly, instant = false) => activeStage?.setFlashlight?.(lx, ly, instant),
    setAutoPlay: (on) => { if (activeStage) activeStage.autoPlay = Boolean(on); },
    setSlab: (on) => {
      if (!activeStage) return;
      activeStage.setSlab(on);
      $('btn-slab').classList.toggle('active', activeStage.slabEnabled);
    },
    setCoverClosed: (closed) => {
      flippedCount = closed ? 0 : 1;
      updateBookSpread();
    },
    setSpread: (n) => {
      flippedCount = Math.max(0, Math.min(2, n));
      updateBookSpread();
    },
    getStage: (id) => (id ? stages.get(id)?.stage : activeStage),
  };
}

function findCardById(id) {
  for (const p of config.pages) {
    for (const s of p.slots) {
      if (s && s.id === id) return s;
    }
  }
  return null;
}

function renderPocketPageContent(pageObj, isLeftBackFace) {
  const wrap = document.createElement('div');
  wrap.className = `sheet-face ${isLeftBackFace ? 'back' : 'front'} pocket-page`;

  const grid = document.createElement('div');
  grid.className = 'pocket-grid';

  (pageObj?.slots ?? [null, null, null, null]).forEach((card) => {
    const slot = document.createElement('div');
    slot.className = 'pocket-slot';
    if (!card) {
      slot.innerHTML = `<div class="pocket-empty"><span>+</span></div>`;
    } else {
      const cardEl = document.createElement('div');
      cardEl.className = 'pocket-card';
      cardEl.dataset.cardId = card.id;
      cardEl.innerHTML = `
        <img src="${card.thumb}" alt="${card.name}">
        <div class="sleeve-glint"></div>
      `;
      cardEl.onclick = (e) => {
        e.stopPropagation();
        if (card.engine === 'webgl-6layer' || card.engine === 'webgl-orbital') {
          extractCardFromPocket(card, cardEl);
        } else if (card.href) {
          window.location.href = card.href;
        }
      };
      slot.appendChild(cardEl);
    }
    grid.appendChild(slot);
  });

  wrap.appendChild(grid);
  return wrap;
}

function build3DSheets() {
  const host = $('sheets-host');
  host.innerHTML = '';
  sheetEls.length = 0;

  const s0 = document.createElement('div');
  s0.className = 'sheet';
  const coverFront = document.createElement('div');
  coverFront.className = 'sheet-face front cover-front';
  coverFront.innerHTML = `
    <div class="cover-emblem">🐾</div>
    <h2>宠物闪卡册</h2>
    <span class="cover-open-cta">翻开</span>
  `;
  coverFront.onclick = () => { flippedCount = 1; updateBookSpread(); };
  s0.appendChild(coverFront);
  s0.appendChild(renderPocketPageContent(config.pages[0], true));
  host.appendChild(s0);
  sheetEls.push(s0);

  const s1 = document.createElement('div');
  s1.className = 'sheet';
  s1.appendChild(renderPocketPageContent(config.pages[1], false));
  s1.appendChild(renderPocketPageContent(config.pages[2], true));
  host.appendChild(s1);
  sheetEls.push(s1);

  const s2 = document.createElement('div');
  s2.className = 'sheet';
  s2.appendChild(renderPocketPageContent(config.pages[3], false));
  const backLiner = document.createElement('div');
  backLiner.className = 'sheet-face back cover-front';
  backLiner.innerHTML = `<div class="cover-emblem">🐾</div>`;
  s2.appendChild(backLiner);
  host.appendChild(s2);
  sheetEls.push(s2);
}

function updateBookSpread() {
  const book = $('binder-book');
  book.classList.toggle('is-closed', flippedCount === 0);
  book.classList.toggle('is-open', flippedCount > 0);

  sheetEls.forEach((sheet, idx) => {
    const isFlipped = idx < flippedCount;
    sheet.classList.toggle('flipped', isFlipped);
    sheet.style.zIndex = isFlipped ? String(10 + idx) : String(40 - idx);
  });

  $('btn-prev-page').disabled = flippedCount <= 1;
  $('btn-next-page').disabled = flippedCount >= 2;
  $('btn-toggle-cover').textContent = flippedCount === 0 ? '翻开卡册' : '合上封面';
}

function bindChromeControls() {
  $('btn-prev-page').onclick = () => { if (flippedCount > 1) { flippedCount--; updateBookSpread(); } };
  $('btn-next-page').onclick = () => { if (flippedCount < 2) { flippedCount++; updateBookSpread(); } };
  $('btn-toggle-cover').onclick = () => { flippedCount = flippedCount === 0 ? 1 : 0; updateBookSpread(); };

  $('btn-return-sleeve').onclick = () => returnCardToSleeve();
  $('btn-slab').onclick = () => {
    if (!activeStage) return;
    activeStage.setSlab(!activeStage.slabEnabled);
    $('btn-slab').classList.toggle('active', activeStage.slabEnabled);
  };

  $('inspect-backdrop').onclick = (e) => {
    if (e.target === $('inspect-backdrop')) returnCardToSleeve();
  };

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && activeCard) returnCardToSleeve();
  });
}

function activateStageSlot(cardId) {
  for (const [id, entry] of stages.entries()) {
    const on = id === cardId;
    entry.host.style.display = on ? 'block' : 'none';
    entry.stage.visible = on;
    if (on) {
      activeStage = entry.stage;
      entry.stage.resize();
    }
  }
}

function openCardImmediate(card, pocketEl) {
  activeCard = card;
  activePocketEl = pocketEl;
  pocketEl.classList.add('is-extracted');
  document.body.classList.add('is-inspecting');
  $('inspect-backdrop').classList.add('is-open');
  $('inspect-backdrop').setAttribute('aria-hidden', 'false');
  activateStageSlot(card.id);
  $('webgl-stage').classList.add('is-visible');
}

async function extractCardFromPocket(card, pocketEl) {
  if (isAnimatingTransition) return;
  const entry = await ensureStage(card);
  if (!entry) return;
  isAnimatingTransition = true;
  activeCard = card;
  activePocketEl = pocketEl;

  const rect = pocketEl.getBoundingClientRect();
  const proxy = $('flip-proxy');
  const proxyImg = $('flip-proxy-img');
  proxyImg.src = card.thumb;

  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const targetH = Math.min(vh * 0.72, vw * 0.76 * (4 / 3));
  const targetW = targetH * 0.75;
  const targetL = (vw - targetW) / 2;
  const targetT = (vh - targetH) / 2;

  pocketEl.classList.add('is-extracted');
  document.body.classList.add('is-inspecting');
  $('inspect-backdrop').classList.add('is-open');
  $('inspect-backdrop').setAttribute('aria-hidden', 'false');

  proxy.hidden = false;
  proxy.style.transition = 'none';
  proxy.style.left = `${rect.left}px`;
  proxy.style.top = `${rect.top}px`;
  proxy.style.width = `${rect.width}px`;
  proxy.style.height = `${rect.height}px`;
  proxy.style.transform = 'perspective(1400px) rotateY(0deg) scale(1)';
  proxy.style.opacity = '1';
  proxy.getBoundingClientRect();

  proxy.style.transition = 'all 0.60s cubic-bezier(0.22, 1, 0.36, 1)';
  proxy.style.left = `${targetL}px`;
  proxy.style.top = `${targetT}px`;
  proxy.style.width = `${targetW}px`;
  proxy.style.height = `${targetH}px`;
  proxy.style.transform = 'perspective(1400px) rotateY(360deg) scale(1.02)';

  activateStageSlot(card.id);
  activeStage.setSlab(false);
  $('btn-slab').classList.remove('active');
  activeStage.setTilt(card.id === 'card2' ? -20 : -14, 4, true);
  activeStage.autoPlay = true;
  activeStage.autoPhase = card.id === 'card2' ? -Math.PI * 0.5 : 0;

  await new Promise((r) => setTimeout(r, 540));

  $('webgl-stage').classList.add('is-visible');
  proxy.style.transition = 'opacity 0.20s ease';
  proxy.style.opacity = '0';
  await new Promise((r) => setTimeout(r, 200));
  proxy.hidden = true;
  isAnimatingTransition = false;
}

async function returnCardToSleeve() {
  if (isAnimatingTransition || !activeCard || !activePocketEl) return;
  isAnimatingTransition = true;

  const proxy = $('flip-proxy');
  const proxyImg = $('flip-proxy-img');
  if (activeStage?.slabEnabled) {
    activeStage.setSlab(false);
    $('btn-slab').classList.remove('active');
  }
  proxyImg.src = activeCard.thumb;

  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const startH = Math.min(vh * 0.72, vw * 0.76 * (4 / 3));
  const startW = startH * 0.75;
  const startL = (vw - startW) / 2;
  const startT = (vh - startH) / 2;

  document.body.classList.remove('is-inspecting');
  await new Promise((r) => requestAnimationFrame(r));
  const rect = activePocketEl.getBoundingClientRect();

  proxy.hidden = false;
  proxy.style.transition = 'none';
  proxy.style.left = `${startL}px`;
  proxy.style.top = `${startT}px`;
  proxy.style.width = `${startW}px`;
  proxy.style.height = `${startH}px`;
  proxy.style.transform = 'perspective(1400px) rotateY(0deg) scale(1.02)';
  proxy.style.opacity = '1';
  proxy.getBoundingClientRect();

  $('webgl-stage').classList.remove('is-visible');
  if (activeStage) activeStage.visible = false;

  proxy.style.transition = 'all 0.62s cubic-bezier(0.22, 1, 0.36, 1)';
  proxy.style.left = `${rect.left}px`;
  proxy.style.top = `${rect.top}px`;
  proxy.style.width = `${rect.width}px`;
  proxy.style.height = `${rect.height}px`;
  proxy.style.transform = 'perspective(1400px) rotateY(-360deg) scale(1)';

  $('inspect-backdrop').classList.remove('is-open');
  $('inspect-backdrop').setAttribute('aria-hidden', 'true');

  await new Promise((r) => setTimeout(r, 580));

  activePocketEl.classList.remove('is-extracted');
  proxy.style.transition = 'opacity 0.14s ease';
  proxy.style.opacity = '0';
  await new Promise((r) => setTimeout(r, 150));
  proxy.hidden = true;

  for (const entry of stages.values()) {
    entry.host.style.display = 'none';
    entry.stage.visible = false;
  }
  activeStage = null;
  activeCard = null;
  activePocketEl = null;
  isAnimatingTransition = false;
}

initBinder().catch((err) => console.error('Binder init failed:', err));
