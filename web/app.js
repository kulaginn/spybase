// Интерфейс SpyBase (Саргсян Л.). Все данные — через REST API, текст выводится через textContent (без innerHTML),
// чтобы подписи объявлений не могли внедрить разметку или скрипт (XSS).
"use strict";

const COUNTRIES = ["AR", "PL", "IT", "DE", "GB", "PE", "GT", "EC"];
const PAGE = 20;
let offset = 0;
let total = 0;

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
const login = () => $("#login").value.trim() || "demo_user";

async function api(path, opts = {}) {
  const headers = { ...opts.headers };
  if (path.startsWith("/api/favorites")) {
    if (!/^[a-zA-Z0-9_.-]{3,32}$/.test(login())) throw new Error("E-201: проверьте логин (3–32 латинских символа, цифры, точка, дефис или подчёркивание)");
    headers["X-User"] = login();
  }
  const res = await fetch(path, { ...opts, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = body.error ? `${body.error.code}: ${body.error.message}` : `Ошибка ${res.status}`;
    throw new Error(msg);
  }
  return body;
}

function showError(err) {
  const box = $("#error");
  box.textContent = err ? String(err.message || err) : "";
  box.hidden = !err;
}

function adRow(ad) {
  const row = el("article", "ad");
  const head = el("div", "ad-head");
  head.append(el("b", "", "@" + ad.advertiser), el("span", "chip", ad.country), el("span", "chip", ad.niche_title));
  if (ad.is_active) head.append(el("span", "chip live", "замечено менее 72 ч назад"));
  row.append(head, el("p", "caption", ad.caption || "— без подписи —"));
  row.append(el("p", "muted", `${ad.days_active} дн. наблюдения · встречалось ${ad.seen_count} раз · ${ad.landing_domain || "без лендинга"}`));
  const open = el("button", "", "Подробнее");
  open.type = "button";
  open.setAttribute("aria-label", "Подробнее об объявлении " + ad.advertiser);
  row.append(open);
  row.addEventListener("click", () => openCard(ad.id));
  return row;
}

let searchRequest = 0;
async function search(e) {
  const request = ++searchRequest;
  if (e) { e.preventDefault(); offset = 0; }
  showError(null);
  const params = new URLSearchParams(new FormData($("#filters")));
  if (!params.get("min_days")) params.set("min_days", "0");
  params.set("limit", PAGE);
  params.set("offset", offset);
  try {
    const data = await api("/api/ads?" + params);
    if (request !== searchRequest) return;
    total = data.total;
    const list = $("#list");
    list.replaceChildren(...data.items.map(adRow));
    if (!data.items.length) list.append(el("p", "muted", "Ничего не нашлось — попробуйте ослабить фильтры."));
    $("#summary").textContent = total === 0 ? "Нет совпадений" : `Найдено: ${total}. Показаны ${Math.min(offset + 1, total)}–${Math.min(offset + PAGE, total)}.`;
    $("#prev").disabled = offset === 0;
    $("#next").disabled = offset + PAGE >= total;
  } catch (err) { if (request === searchRequest) showError(err); }
}

let cardRequest = 0;
async function openCard(id) {
  const request = ++cardRequest;
  try {
    const ad = await api(`/api/ads/${id}`);
    if (request !== cardRequest) return;
    const d = $("#card");
    const close = el("button", "close", "×");
    close.setAttribute("aria-label", "Закрыть карточку");
    close.addEventListener("click", () => d.close());
    const fav = el("button", "", "★ В избранное");
    fav.addEventListener("click", async () => {
      fav.disabled = true;
      try {
        const r = await api(`/api/favorites/${id}`, { method: "POST" });
        fav.textContent = r.added ? "★ Добавлено" : "★ Уже в избранном";
      } catch (err) { fav.disabled = false; showError(err); }
    });
    const link = el("a", "", ad.landing_url || "—");
    if (ad.landing_url) { link.href = ad.landing_url; link.target = "_blank"; link.rel = "noopener noreferrer"; }
    const sim = el("div", "similar");
    sim.append(el("h4", "", `Похожие объявления (${ad.similar.length})`));
    ad.similar.forEach((s) => sim.append(el("p", "muted", `@${s.advertiser} · ${s.country} · ${s.caption.slice(0, 90)}`)));
    d.replaceChildren(
      close, el("h3", "", "@" + ad.advertiser), el("p", "caption", ad.caption),
      el("p", "", `Страна: ${ad.country} · Ниша: ${ad.niche_title} (уверенность ${Math.round(ad.niche_score * 100)}%)`),
      el("p", "", `Кнопка: ${ad.cta || "—"} · Период наблюдения: ${ad.first_seen.slice(0, 10)} — ${ad.last_seen.slice(0, 10)} (${ad.days_active} дн.) · Обнаружений: ${ad.seen_count}`),
      el("p", "muted", "Срок — полные сутки между первой и последней находкой плюс один день. Показ мог прерываться."),
      el("p", "", "Лендинг: "), link, fav, sim,
    );
    d.showModal();
  } catch (err) { if (request === cardRequest) showError(err); }
}

let favoriteRequest = 0;
async function loadFavorites() {
  const request = ++favoriteRequest;
  showError(null);
  try {
    const items = await api("/api/favorites");
    if (request !== favoriteRequest) return;
    const list = $("#favlist");
    list.replaceChildren(...items.map((ad) => {
      const row = adRow(ad);
      const del = el("button", "del", "Убрать");
      del.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        try { await api(`/api/favorites/${ad.id}`, { method: "DELETE" }); loadFavorites(); } catch (err) { showError(err); }
      });
      row.append(del);
      return row;
    }));
    if (!items.length) list.append(el("p", "muted", "В избранном пока пусто: откройте карточку и нажмите «★ В избранное»."));
  } catch (err) { if (request === favoriteRequest) showError(err); }
}

function switchView(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("on", t.dataset.view === name));
  $("#view-search").hidden = name !== "search";
  $("#view-fav").hidden = name !== "fav";
  if (name === "fav") loadFavorites();
}

async function init() {
  const cs = document.querySelector("[name=country]");
  COUNTRIES.forEach((c) => { const o = el("option", "", c); o.value = c; cs.append(o); });
  try {
    const niches = await api("/api/niches");
    const ns = document.querySelector("[name=niche]");
    Object.entries(niches).forEach(([code, title]) => { const o = el("option", "", title); o.value = code; ns.append(o); });
  } catch (err) { showError(err); }
  $("#login").addEventListener("input", () => {
    ++favoriteRequest;
    ++cardRequest;
    $("#card").close();
    $("#favlist").replaceChildren();
    if (!$("#view-fav").hidden) loadFavorites();
  });
  $("#filters").addEventListener("submit", search);
  $("#clearFilters").addEventListener("click", () => {
    $("#filters").reset();
    offset = 0;
    search();
  });
  $("#prev").addEventListener("click", () => { offset = Math.max(0, offset - PAGE); search(); });
  $("#next").addEventListener("click", () => { offset += PAGE; search(); });
  document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => switchView(t.dataset.view)));
  search();
}

init();

$("#refreshCounts").addEventListener("click", async () => {
  try {
    const c = await api("/api/activity");
    $("#counts").textContent = Object.entries({catalog:"Каталог", filter:"С фильтрами", card:"Карточки",
      add:"Добавления", remove:"Удаления"}).map(([k,label]) => label+" — "+(c[k]||0)).join("   •   ");
  } catch (err) { showError(err); }
});
