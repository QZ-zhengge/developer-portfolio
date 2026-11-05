/* ─────────────────────────────────────────────────────────
   MBTI 测试前端逻辑
───────────────────────────────────────────────────────── */

// ── 状态 ────────────────────────────────────────────────────
let allQuestions = [];
let answers = {};          // { question_id: pole }
let currentIndex = 0;

// ── 工具 ────────────────────────────────────────────────────
const $ = id => document.getElementById(id);

function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  $(id).classList.add('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showLoading(show) {
  $('loading').classList.toggle('hidden', !show);
}

// ── 维度颜色映射 ─────────────────────────────────────────────
const DIM_LABELS = {
  EI: '内外向',
  SN: '感觉/直觉',
  TF: '思考/情感',
  JP: '判断/感知',
};

// ── 加载题目 ─────────────────────────────────────────────────
async function loadQuestions() {
  try {
    const res = await fetch('/api/questions');
    const data = await res.json();
    allQuestions = data.questions;
  } catch (e) {
    alert('题目加载失败，请刷新重试：' + e);
  }
}

// ── 渲染题目 ─────────────────────────────────────────────────
function renderQuestion(idx) {
  const q = allQuestions[idx];
  if (!q) return;

  // 头部信息
  $('q-counter').textContent = `${idx + 1} / ${allQuestions.length}`;
  $('q-number').textContent = `第 ${idx + 1} 题`;
  $('q-text').textContent = q.text;

  // 维度徽章（需要从后端返回的维度信息 —— 我们在后端把 dim 也返回了吗？
  // 为了避免在 /api/questions 里泄露答案，dim 没有返回；
  // 但前端可以做一个简单的映射：每道题的 dim 从原始数组中获取）
  // 目前不暴露 dim 给前端（防止答案提示），所以徽章留空或只显示编号
  const dimBadge = $('q-dim-badge');
  dimBadge.textContent = '';
  dimBadge.className = 'dim-badge';

  // 进度条
  $('progress-bar').style.width = `${((idx + 1) / allQuestions.length) * 100}%`;

  // 选项
  const wrap = $('options-wrap');
  wrap.innerHTML = '';
  q.options.forEach(opt => {
    const btn = document.createElement('button');
    btn.className = 'option-btn';
    if (answers[q.id] === opt.label) btn.classList.add('selected');

    btn.innerHTML = `
      <span class="option-label">${opt.label}</span>
      <span class="option-text">${opt.text}</span>
    `;
    btn.addEventListener('click', () => {
      selectAnswer(q.id, opt.label, opt.pole || opt.label, btn);
    });
    wrap.appendChild(btn);
  });

  // 底部按钮
  $('btn-prev').disabled = idx === 0;
  const isLast = idx === allQuestions.length - 1;
  const nextBtn = $('btn-next');
  nextBtn.textContent = isLast ? '提交结果 ✓' : '下一题 →';

  // 已答题数
  $('answered-info').textContent = `已答 ${Object.keys(answers).length} 题`;
}

// ── 选择答案 ─────────────────────────────────────────────────
function selectAnswer(qid, label, pole, btn) {
  // 记录答案：label 对应 pole，我们直接存 pole（A→极点）
  // 因为后端需要 pole，但 /api/questions 没有返回 pole
  // 解决方案：在前端内置一份 "题号→选项极点" 映射
  // 简化处理：label A 对应第一个 options 的极点，B 对应第二个
  // 前端内置映射 OPTION_POLES，在加载题目时顺便拉取（我们改一下 API）

  // 目前存的是 label，提交时通过 OPTION_POLES 转换
  answers[allQuestions[currentIndex].id] = label;

  // 更新选中样式
  document.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
  btn.classList.add('selected');

  $('answered-info').textContent = `已答 ${Object.keys(answers).length} 题`;

  // 自动前进（短暂延迟，让用户看到选中效果）
  setTimeout(() => {
    if (currentIndex < allQuestions.length - 1) {
      currentIndex++;
      renderQuestion(currentIndex);
    } else {
      // 最后一题，提示可以提交
      $('btn-next').textContent = '提交结果 ✓';
    }
  }, 320);
}

// ── 提交答案 ─────────────────────────────────────────────────
// 我们需要把 label (A/B) 转换为 pole (E/I/S等)
// 由于后端 /api/questions 不返回 pole，我们需要另一个接口
// 或者：直接在提交时附带 label，后端自行匹配

// 修正方案：修改提交格式，把 label 发给后端，后端自己查题库
// 但为了简洁，我们在前端单独存 pole。
// 前端在收到题目后，会从隐藏 API 获取完整信息（或者缓存映射）

let optionPolesMap = {}; // { qid: { A: "E", B: "I" }, ... }

async function loadFullQuestions() {
  // 使用 /api/questions 返回的数据，但该接口故意不暴露 pole
  // 因此改用一个简单的 /api/questions/full（只在本地使用）
  // 实际上，因为我们在后端有完整题库，submit 时直接对照 label 即可
  // 最终：我们让后端的 submit 接口接受 { question_id, selected_label }
  // 这样前端不需要知道 pole

  // 这里的实现：前端只存 label，后端负责映射
  const res = await fetch('/api/questions');
  const data = await res.json();
  allQuestions = data.questions;
}

async function submitAnswers() {
  const unanswered = allQuestions.filter(q => !answers[q.id]);
  if (unanswered.length > 0) {
    const ok = confirm(
      `还有 ${unanswered.length} 题未作答，确定提交吗？\n未作答的题目将不计入结果。`
    );
    if (!ok) return;
  }

  showLoading(true);

  const payload = Object.entries(answers).map(([qid, label]) => ({
    question_id: parseInt(qid),
    selected_label: label,
  }));

  try {
    const res = await fetch('/api/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers: payload }),
    });
    const data = await res.json();
    showLoading(false);
    renderResult(data);
    showPage('page-result');
  } catch (e) {
    showLoading(false);
    alert('提交失败：' + e);
  }
}

// ── 渲染结果 ─────────────────────────────────────────────────
function renderResult(data) {
  const { type, details, type_info } = data;

  // 英雄区
  $('result-type-badge').textContent = type;
  $('result-type-name').textContent = type_info.name ? `${type_info.name}` : type;
  $('result-type-en').textContent  = type_info.en   ? `"${type_info.en}"` : '';

  // 描述
  $('result-desc').textContent = type_info.desc || '暂无描述。';

  // 维度强度条
  const barsWrap = $('dim-bars');
  barsWrap.innerHTML = '';
  const dimOrder = [
    ['EI', details.EI],
    ['SN', details.SN],
    ['TF', details.TF],
    ['JP', details.JP],
  ];
  dimOrder.forEach(([dim, info]) => {
    if (!info) return;
    const row = document.createElement('div');
    row.className = 'dim-row';
    const label = `${info.winner} (${info.winner_count}票) vs ${info.loser} (${info.loser_count}票)`;
    row.innerHTML = `
      <div class="dim-label">${DIM_LABELS[dim] || dim}</div>
      <div class="dim-track">
        <div class="dim-fill ${dim}" style="width: 0%" data-target="${info.pct}"></div>
      </div>
      <div class="dim-pct">${info.winner} · ${info.pct}%</div>
    `;
    barsWrap.appendChild(row);
  });

  // 动画：延迟触发进度条宽度
  setTimeout(() => {
    document.querySelectorAll('.dim-fill[data-target]').forEach(el => {
      el.style.width = el.dataset.target + '%';
    });
  }, 200);

  // 优势
  const strEl = $('result-strengths');
  strEl.innerHTML = '';
  (type_info.strengths || []).forEach(s => {
    const li = document.createElement('li');
    li.textContent = s;
    strEl.appendChild(li);
  });

  // 挑战
  const weakEl = $('result-weaknesses');
  weakEl.innerHTML = '';
  (type_info.weaknesses || []).forEach(w => {
    const li = document.createElement('li');
    li.textContent = w;
    weakEl.appendChild(li);
  });

  // 职业
  renderTags('result-careers', type_info.careers || []);
  renderTags('result-famous',  type_info.famous   || []);
  renderTags('result-compatible', type_info.compatible || []);
}

function renderTags(elId, items) {
  const wrap = $(elId);
  wrap.innerHTML = '';
  items.forEach(item => {
    const tag = document.createElement('span');
    tag.className = 'tag';
    tag.textContent = item;
    wrap.appendChild(tag);
  });
}

// ── 导航 ─────────────────────────────────────────────────────
function initNavigation() {
  $('btn-prev').addEventListener('click', () => {
    if (currentIndex > 0) {
      currentIndex--;
      renderQuestion(currentIndex);
    }
  });

  $('btn-next').addEventListener('click', () => {
    if (currentIndex < allQuestions.length - 1) {
      currentIndex++;
      renderQuestion(currentIndex);
    } else {
      submitAnswers();
    }
  });
}

// ── 开始测试 ─────────────────────────────────────────────────
$('btn-start').addEventListener('click', async () => {
  if (allQuestions.length === 0) {
    showLoading(true);
    await loadFullQuestions();
    showLoading(false);
  }
  currentIndex = 0;
  answers = {};
  renderQuestion(0);
  showPage('page-quiz');
});

// ── 重新测试 ─────────────────────────────────────────────────
$('btn-retry').addEventListener('click', () => {
  currentIndex = 0;
  answers = {};
  renderQuestion(0);
  showPage('page-quiz');
});

// ── 初始化 ───────────────────────────────────────────────────
(async () => {
  initNavigation();
  // 预加载题目，提升点击"开始"后的响应速度
  await loadFullQuestions();
})();
