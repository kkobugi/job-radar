const SOURCE_NAME = { saramin: "사람인", wanted: "원티드", work24: "고용24", jobkorea: "잡코리아", linkedin: "링크드인", email: "알림 메일" };
const STORE_KEY = "job-radar:status"; // { [jobId]: "star" | "applied" | "hidden" }
const NEW_HOURS = 24;

// "다른 사이트에서 바로 검색" — 자동 수집하지 않는 사이트도 검색 결과로 바로 이동
const QUICK_SITES = [
  ["사람인", (q) => `https://www.saramin.co.kr/zf_user/search?searchword=${q}`],
  ["잡코리아", (q) => `https://www.jobkorea.co.kr/Search/?stext=${q}`],
  ["원티드", (q) => `https://www.wanted.co.kr/search?query=${q}`],
  ["링크드인", (q) => `https://www.linkedin.com/jobs/search/?keywords=${q}&location=South%20Korea`],
];

let jobs = [];
let categories = [];
let tab = "all";
let cat = "";
const status = JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
const $ = (s) => document.querySelector(s);

const esc = (s = "") =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function isNew(j) {
  return Date.now() - new Date(j.first_seen).getTime() < NEW_HOURS * 3600e3;
}

function dday(deadline) {
  if (!deadline) return { text: "상시", days: Infinity };
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const days = Math.round((new Date(deadline + "T00:00:00") - today) / 86400e3);
  if (days < 0) return { text: "마감", days };
  return { text: days === 0 ? "D-Day" : `D-${days}`, days };
}

function setStatus(id, value) {
  status[id] = status[id] === value ? undefined : value;
  if (!status[id]) delete status[id];
  localStorage.setItem(STORE_KEY, JSON.stringify(status));
  render();
}

function filtered() {
  const q = $("#q").value.trim().toLowerCase();
  const src = $("#source").value;
  let list = jobs.filter((j) => {
    const st = status[j.id];
    if (tab === "hidden") { if (st !== "hidden") return false; }
    else if (st === "hidden") return false;
    if (tab === "new" && !isNew(j)) return false;
    if (tab === "star" && st !== "star") return false;
    if (tab === "applied" && st !== "applied") return false;
    if (src && j.source !== src) return false;
    if (cat && !(j.categories || []).includes(cat)) return false;
    if (q && !`${j.title} ${j.company} ${j.location} ${(j.tags || []).join(" ")}`.toLowerCase().includes(q)) return false;
    return true;
  });
  const sort = $("#sort").value;
  if (sort === "deadline") {
    list.sort((a, b) => dday(a.deadline).days - dday(b.deadline).days);
  } else if (sort === "fit") {
    // 걸린 직군 수 → 걸린 키워드 수 → 최신순
    const score = (j) => (j.categories || []).length * 100 + (j.matched || []).length;
    list.sort((a, b) => score(b) - score(a) || b.first_seen.localeCompare(a.first_seen));
  }
  return list;
}

const catName = (id) => (categories.find((c) => c.id === id) || {}).name || id;

function renderCats() {
  const visible = jobs.filter((j) => status[j.id] !== "hidden");
  const btn = (id, name) => {
    const n = id ? visible.filter((j) => (j.categories || []).includes(id)).length : visible.length;
    return `<button data-cat="${id}" class="${cat === id ? "on" : ""}">${esc(name)}<span class="n">${n}</span></button>`;
  };
  $("#cats").innerHTML = btn("", "모든 직군") + categories.map((c) => btn(c.id, c.name)).join("");
}

function renderQuick() {
  $("#quick-body").innerHTML = categories.filter((c) => (c.quick_search || []).length).map((c) => `
    <div class="qcat">${esc(c.name)}</div>
    ${(c.quick_search || []).map((q) => `
      <div class="qrow"><b>${esc(q)}</b>
        ${QUICK_SITES.map(([n, url]) => `<a href="${url(encodeURIComponent(q))}" target="_blank" rel="noopener">${n} ↗</a>`).join("")}
      </div>`).join("")}`).join("");
}

function card(j) {
  const d = dday(j.deadline);
  const st = status[j.id];
  return `
  <article class="card ${st === "applied" ? "applied" : ""}">
    <div class="top">
      <div class="company">${esc(j.company)}</div>
      <div class="badges">
        ${isNew(j) ? '<span class="badge new">NEW</span>' : ""}
        ${(j.categories || []).length >= 2 ? '<span class="badge fit">딱 맞음</span>' : ""}
        ${(j.categories || []).map((c) => `<span class="badge cat">${esc(catName(c))}</span>`).join("")}
        <span class="badge src" title="${j.via === "mail" ? "알림 메일에서 수집" : ""}">${SOURCE_NAME[j.source] || j.source}${j.via === "mail" ? " ✉" : ""}</span>
      </div>
    </div>
    <a class="title" href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a>
    <div class="info">
      <span class="dday ${d.days <= 3 ? "soon" : ""}">${d.text}${j.deadline ? ` (${j.deadline.slice(5)})` : ""}</span>
      ${j.location ? `<span>📍 ${esc(j.location)}</span>` : ""}
      ${j.career ? `<span>${esc(j.career)}</span>` : ""}
      ${j.employment ? `<span>${esc(j.employment)}</span>` : ""}
      ${j.salary ? `<span>💰 ${esc(j.salary)}</span>` : ""}
    </div>
    ${(j.matched || []).length ? `<div class="matched">키워드: ${j.matched.map(esc).join(", ")}</div>` : ""}
    <div class="actions">
      <button data-id="${esc(j.id)}" data-v="star" class="${st === "star" ? "on" : ""}">★ 관심</button>
      <button data-id="${esc(j.id)}" data-v="applied" class="${st === "applied" ? "on" : ""}">✔ 지원함</button>
      <button data-id="${esc(j.id)}" data-v="hidden" class="${st === "hidden" ? "on" : ""}">✕ 숨김</button>
    </div>
  </article>`;
}

function render() {
  renderCats();
  const list = filtered();
  $("#count").textContent = `${list.length}건`;
  $("#list").innerHTML = list.length ? list.map(card).join("") : '<p class="empty">조건에 맞는 공고가 없어요</p>';
}

async function init() {
  try {
    const res = await fetch(`data/jobs.json?t=${Date.now()}`);
    const data = await res.json();
    jobs = data.jobs || [];
    categories = data.categories || [];
    renderQuick();
    const updated = new Date(data.updated_at).toLocaleString("ko-KR", { dateStyle: "medium", timeStyle: "short" });
    const newCount = jobs.filter(isNew).length;
    const failed = (data.failed_sources || []).map((s) => SOURCE_NAME[s] || s);
    $("#meta").innerHTML = `마지막 업데이트 ${updated} · 신규 ${newCount}건` +
      (failed.length ? ` · <span class="err">수집 실패: ${failed.join(", ")}</span>` : "");
  } catch (e) {
    $("#meta").textContent = "데이터를 불러오지 못했어요";
  }
  render();
}

$("#tabs").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  tab = b.dataset.tab;
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
  render();
});
$("#cats").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  cat = b.dataset.cat; render();
});
$("#list").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-id]"); if (b) setStatus(b.dataset.id, b.dataset.v);
});
["#q", "#source", "#sort"].forEach((s) => $(s).addEventListener("input", render));

init();
