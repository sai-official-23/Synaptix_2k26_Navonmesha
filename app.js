/* ========================================================
   SkillMatchX – Shared Application Logic
   ======================================================== */

// ─── Navigation ───────────────────────────────────────────
function navigateTo(page) {
  window.location.href = page;
}

// ─── Role Toggle (Login) ──────────────────────────────────
function initRoleToggle() {
  const btns = document.querySelectorAll('.toggle-btn[data-role]');
  btns.forEach(btn => {
    btn.addEventListener('click', () => {
      btns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });
}

// ─── Tag Input ────────────────────────────────────────────
function initTagInput(containerId, inputId) {
  const container = document.getElementById(containerId);
  const input = document.getElementById(inputId);
  if (!container || !input) return;

  input.addEventListener('keydown', (e) => {
    if ((e.key === 'Enter' || e.key === ',') && input.value.trim()) {
      e.preventDefault();
      addTag(container, input, input.value.trim().replace(/,$/, ''));
      input.value = '';
    }
    if (e.key === 'Backspace' && !input.value) {
      const tags = container.querySelectorAll('.tag');
      if (tags.length) tags[tags.length - 1].remove();
    }
  });

  container.addEventListener('click', () => input.focus());
}

function addTag(container, input, text) {
  if (!text || container.querySelector(`.tag[data-val="${text}"]`)) return;
  const tag = document.createElement('div');
  tag.className = 'tag';
  tag.dataset.val = text;
  tag.innerHTML = `${text}<button class="tag-remove" onclick="this.parentElement.remove()">×</button>`;
  container.insertBefore(tag, input);
}

// ─── Progress Bar Animation ───────────────────────────────
function animateProgressBars() {
  const bars = document.querySelectorAll('.progress-bar-fill[data-width]');
  bars.forEach(bar => {
    const w = bar.dataset.width;
    requestAnimationFrame(() => {
      setTimeout(() => { bar.style.width = w; }, 100);
    });
  });
}

// ─── Expandable Rank Cards ────────────────────────────────
function initRankCards() {
  const headers = document.querySelectorAll('.rank-header');
  headers.forEach(header => {
    header.addEventListener('click', () => {
      const card = header.closest('.rank-card');
      const body = card.querySelector('.rank-body');
      const isExp = card.classList.toggle('expanded');
      if (body) body.style.display = isExp ? 'block' : 'none';
    });
  });
}

// ─── Option Buttons (MCQ) ─────────────────────────────────
function initOptionButtons() {
  const groups = document.querySelectorAll('.options-group');
  groups.forEach(group => {
    const btns = group.querySelectorAll('.option-btn');
    btns.forEach(btn => {
      btn.addEventListener('click', () => {
        btns.forEach(b => b.classList.remove('selected'));
        btn.classList.add('selected');
      });
    });
  });
}

// ─── Countdown Timer ─────────────────────────────────────
let timerInterval = null;

function startTimer(totalSeconds, displayId, onEnd) {
  const el = document.getElementById(displayId);
  if (!el) return;
  let remaining = totalSeconds;

  timerInterval = setInterval(() => {
    remaining--;
    if (remaining <= 0) {
      clearInterval(timerInterval);
      el.textContent = '00:00';
      if (onEnd) onEnd();
      return;
    }
    const m = String(Math.floor(remaining / 60)).padStart(2, '0');
    const s = String(remaining % 60).padStart(2, '0');
    el.textContent = `${m}:${s}`;

    const badge = el.closest('.timer-badge');
    if (badge) {
      badge.classList.remove('warning', 'danger');
      if (remaining <= 60) badge.classList.add('danger');
      else if (remaining <= 180) badge.classList.add('warning');
    }
  }, 1000);
}

// ─── Tab-Switch Warning ───────────────────────────────────
let tabViolations = 0;
const MAX_VIOLATIONS = 3;

function initTabWarning(modalId, dismissId, countId) {
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && document.getElementById(modalId)) {
      tabViolations++;
      showModal(modalId);
      const countEl = document.getElementById(countId);
      if (countEl) countEl.textContent = tabViolations;
    }
  });

  const dismissBtn = document.getElementById(dismissId);
  if (dismissBtn) dismissBtn.addEventListener('click', () => hideModal(modalId));
}

function showModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('open');
}
function hideModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove('open');
}

// ─── Question Navigation ──────────────────────────────────
let currentQuestion = 0;
const totalQuestions = 15;

function updateQuestionUI() {
  const qNum = document.getElementById('q-number');
  const qTotal = document.getElementById('q-total');
  const qProg = document.getElementById('q-progress');
  if (qNum)   qNum.textContent = currentQuestion + 1;
  if (qTotal) qTotal.textContent = totalQuestions;
  if (qProg)  qProg.style.width = `${((currentQuestion + 1) / totalQuestions) * 100}%`;
}

function nextQuestion() {
  if (currentQuestion < totalQuestions - 1) {
    currentQuestion++;
    updateQuestionUI();
    loadQuestion(currentQuestion);
  } else {
    navigateTo('results.html');
  }
}

function prevQuestion() {
  if (currentQuestion > 0) {
    currentQuestion--;
    updateQuestionUI();
    loadQuestion(currentQuestion);
  }
}

const questions = [
  {
    q: "In the context of machine learning, which regularization technique adds a penalty proportional to the absolute value of the coefficients?",
    opts: ["Ridge (L2)", "Lasso (L1)", "Elastic Net", "Dropout"]
  },
  {
    q: "What is the time complexity of finding an element in a balanced Binary Search Tree?",
    opts: ["O(n)", "O(log n)", "O(n log n)", "O(1)"]
  },
  {
    q: "Which of the following is NOT a property of a well-designed RESTful API?",
    opts: ["Statelessness", "Client-Server separation", "Maintaining session state on server", "Uniform Interface"]
  },
  {
    q: "In SQL, what does the HAVING clause filter on, as opposed to the WHERE clause?",
    opts: ["Individual rows before grouping", "Aggregated groups after GROUP BY", "Column aliases", "NULL values only"]
  },
  {
    q: "Which data structure provides O(1) average-case lookup, insert, and delete?",
    opts: ["Array", "Linked List", "Hash Table", "Binary Tree"]
  },
  {
    q: "In Python, what is the result of `[x**2 for x in range(5) if x % 2 == 0]`?",
    opts: ["[1, 9, 25]", "[0, 4, 16]", "[0, 2, 4]", "[1, 4, 9, 16, 25]"]
  },
  {
    q: "Which design pattern ensures a class has only one instance and provides a global access point?",
    opts: ["Factory", "Observer", "Singleton", "Strategy"]
  },
  {
    q: "What is the output of `print(type(lambda x: x))` in Python?",
    opts: ["<class 'method'>", "<class 'function'>", "<class 'lambda'>", "<class 'object'>"]
  },
  {
    q: "In Git, what command creates an isolated copy of a repository on your local machine?",
    opts: ["git fork", "git pull", "git clone", "git branch"]
  },
  {
    q: "Which HTTP status code indicates a successful resource creation?",
    opts: ["200 OK", "201 Created", "204 No Content", "301 Redirect"]
  },
  {
    q: "What does 'idempotent' mean in the context of HTTP methods?",
    opts: ["The request has no side effects", "Multiple identical requests have the same effect as one", "The response is cached", "The method requires authentication"]
  },
  {
    q: "In object-oriented programming, which principle states that objects of a subclass should be replaceable with objects of the superclass?",
    opts: ["Open/Closed Principle", "Interface Segregation", "Liskov Substitution Principle", "Dependency Inversion"]
  },
  {
    q: "Which algorithm is best suited for finding the shortest path in an unweighted graph?",
    opts: ["Dijkstra's", "Bellman-Ford", "Breadth-First Search", "Depth-First Search"]
  },
  {
    q: "What is the purpose of database indexing?",
    opts: ["To encrypt data at rest", "To speed up data retrieval operations", "To normalize the schema", "To prevent SQL injection"]
  },
  {
    q: "In async programming, what does `await` do in JavaScript?",
    opts: ["Creates a new Promise", "Pauses execution until the Promise resolves", "Runs code in parallel threads", "Catches errors in the event loop"]
  }
];

function loadQuestion(index) {
  const data = questions[index];
  const qText = document.getElementById('q-text');
  const optBtns = document.querySelectorAll('.option-btn');
  if (!qText || !data) return;
  qText.textContent = data.q;
  optBtns.forEach((btn, i) => {
    if (data.opts[i]) {
      btn.querySelector('.option-text').textContent = data.opts[i];
      btn.classList.remove('selected');
    }
  });
}

// ─── Password visibility toggle ───────────────────────────
function initPasswordToggle(inputId, toggleId) {
  const inp = document.getElementById(inputId);
  const tog = document.getElementById(toggleId);
  if (!inp || !tog) return;
  tog.addEventListener('click', () => {
    const isText = inp.type === 'text';
    inp.type = isText ? 'password' : 'text';
    tog.textContent = isText ? '👁' : '🙈';
  });
}

// ─── Init ─────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  animateProgressBars();
  initRoleToggle();
  initOptionButtons();
  initRankCards();
  initTagInput('skills-container', 'skill-input');
  initPasswordToggle('password-input', 'pwd-toggle');

  // Expand first rank card by default
  const firstCard = document.querySelector('.rank-card');
  if (firstCard) {
    firstCard.classList.add('expanded');
    const body = firstCard.querySelector('.rank-body');
    if (body) body.style.display = 'block';
  }

  // Evaluation page specific
  if (document.getElementById('q-text')) {
    startTimer(30 * 60, 'timer-display');
    initTabWarning('tab-modal', 'modal-dismiss', 'violation-count');
    updateQuestionUI();
    loadQuestion(0);
    document.getElementById('next-btn')?.addEventListener('click', nextQuestion);
    document.getElementById('prev-btn')?.addEventListener('click', prevQuestion);
  }
});
