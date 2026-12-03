// JobBoard Lite 화면 로직 (프레임워크 없이 순수 JS)
const $ = (sel) => document.querySelector(sel);
const FIXED = window.APP_FIXED === true; // true면 BUG-002~004를 고친 버전
let currentJob = null;
const appliedJobs = new Set();
const favorites = new Set();

if (FIXED) $("#apply-close").setAttribute("aria-label", "닫기"); // BUG-002 수정

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await res.json();
  return { status: res.status, body };
}

// 로그인
$("#login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = $("#login-email").value.trim();
  const password = $("#login-password").value;
  const error = $("#login-error");
  if (!email || !password) {
    error.textContent = "이메일과 비밀번호를 모두 입력해 주세요.";
    return;
  }
  const { status, body } = await api("/api/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  if (status !== 200) {
    error.textContent = "이메일 또는 비밀번호가 올바르지 않습니다.";
    return;
  }
  error.textContent = "";
  $("#login-section").hidden = true;
  const welcome = $("#welcome");
  welcome.textContent = `${body.name}님, 환영합니다`;
  welcome.hidden = false;
});

// 검색
async function loadJobs() {
  const q = $("#search-input").value;
  const category = $("#category-select").value;
  const params = new URLSearchParams({ q, category });
  const { body } = await api(`/api/jobs?${params}`);
  const list = $("#job-list");
  list.innerHTML = "";
  $("#result-count").textContent =
    body.count === 0 ? "검색 결과가 없습니다." : `검색 결과 ${body.count}건`;
  for (const job of body.items) {
    const li = document.createElement("li");
    li.className = "job-card";
    li.dataset.jobId = job.id;
    const applied = appliedJobs.has(job.id);
    li.innerHTML = `
      <div class="card-head"><h3 class="job-title"></h3></div>
      <p class="job-meta"></p>
      <button type="button" class="apply-btn"></button>`;
    li.querySelector(".job-title").textContent = job.title;
    li.querySelector(".job-meta").textContent = `${job.company}, ${job.location}, ${job.career}`;
    li.querySelector(".card-head").appendChild(favoriteToggle(job));
    const btn = li.querySelector(".apply-btn");
    btn.textContent = applied ? "지원 완료" : "지원하기";
    btn.disabled = applied;
    btn.setAttribute("aria-label", `${job.title} ${applied ? "지원 완료" : "지원하기"}`);
    btn.addEventListener("click", () => openApply(job));
    list.appendChild(li);
  }
}

// 관심 공고 토글
function favoriteToggle(job) {
  const on = favorites.has(job.id);
  if (FIXED) {
    // BUG-004 수정: 진짜 버튼 + 이름 + 상태(aria-pressed)
    const b = document.createElement("button");
    b.type = "button";
    b.className = "fav";
    b.textContent = on ? "★" : "☆";
    b.setAttribute("aria-label", `${job.title} 관심 공고`);
    b.setAttribute("aria-pressed", String(on));
    b.addEventListener("click", () => toggleFavorite(job, b));
    return b;
  }
  // BUG-004: 눈에는 별 아이콘 버튼이지만 span이라 스크린리더는 "흰 별" 글자로만 읽고 누를 수 없다
  const span = document.createElement("span");
  span.className = "fav";
  span.textContent = on ? "★" : "☆";
  span.addEventListener("click", () => toggleFavorite(job, span));
  return span;
}

function toggleFavorite(job, el) {
  const on = !favorites.has(job.id);
  on ? favorites.add(job.id) : favorites.delete(job.id);
  el.textContent = on ? "★" : "☆";
  if (FIXED) el.setAttribute("aria-pressed", String(on));
}

$("#search-form").addEventListener("submit", (e) => {
  e.preventDefault();
  loadJobs();
});

// 지원 다이얼로그
function openApply(job) {
  currentJob = job;
  $("#apply-form").reset();
  $("#apply-errors").innerHTML = "";
  $("#apply-job").textContent = `${job.company} | ${job.title}`;
  $("#apply-dialog").showModal();
  $("#apply-name").focus();
}

$("#apply-close").addEventListener("click", () => $("#apply-dialog").close());

$("#apply-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    job_id: currentJob.id,
    name: $("#apply-name").value,
    email: $("#apply-email").value.trim(),
    phone: $("#apply-phone").value.trim(),
    consent: $("#apply-consent").checked,
  };
  const { status, body } = await api("/api/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  const errors = $("#apply-errors");
  errors.innerHTML = "";
  if (status === 201) {
    const jobId = currentJob.id;
    appliedJobs.add(jobId);
    $("#apply-dialog").close();
    showToast(`지원이 완료되었습니다 (지원번호 ${body.id})`);
    // 목록을 다시 그려 "지원 완료" 표시를 반영한다.
    // BUG-003: 다시 그리면서 포커스가 있던 버튼이 사라져 포커스가 문서 맨 처음으로 돌아간다.
    await loadJobs();
    if (FIXED) {
      const card = document.querySelector(`.job-card[data-job-id="${jobId}"] .job-title`);
      card.setAttribute("tabindex", "-1");
      card.focus(); // 수정: 방금 지원한 공고 제목으로 포커스를 돌려준다
    }
    return;
  }
  const messages =
    status === 409 ? ["이미 지원한 공고입니다."] : Object.values(body.fields || { e: "다시 시도해 주세요." });
  for (const msg of messages) {
    const li = document.createElement("li");
    li.textContent = msg;
    errors.appendChild(li);
  }
});

function showToast(message) {
  const toast = $("#toast");
  toast.hidden = false;
  toast.textContent = message;
}

loadJobs();
