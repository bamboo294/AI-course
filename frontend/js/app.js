/**
 * ============================================================================
 * ANIME 8-PUZZLE AI SOLVER — FRONTEND CONTROLLER
 * Communicates with the Python Backend API (/api/code, /api/shuffle,
 * /api/validate, /api/move, /api/solve) and animates every Python DLS step.
 * ============================================================================
 */

const GOAL_STATE = [1, 2, 3, 4, 5, 6, 7, 8, 0];
const DEFAULT_IMAGE_URL = '/assets/default_anime.jpg';

const state = {
  board: [...GOAL_STATE],
  inversions: 0,
  solvable: true,
  steps: 0,
  currentDepth: 0,
  depthLimit: 15,
  isRunning: false,
  isPaused: false,
  isSolved: false,
  isBusyApi: false,
  showNumbers: true,
  soundEnabled: true,
  audioCtx: null,
  timerId: null,
  delayMs: 320,
  // Data returned by Python /api/solve
  solutionLength: null,
  dlsStatus: 'IDLE',
  nodesExplored: 0,
  cutoffCount: 0,
  microSteps: [],
  microIndex: 0,
  // Temporary visual highlights
  candidateTiles: new Set(),
  selectedTile: null,
  swappedIndices: new Set(),
};

const dom = {
  boardWrapper: document.getElementById('board-wrapper'),
  boardStage: document.getElementById('board-stage'),
  arrayCells: document.getElementById('array-cells'),
  arrayRawText: document.getElementById('array-raw-text'),
  solvableBadge: document.getElementById('solvable-badge'),
  codePanel: document.getElementById('code-panel'),
  stepExplanation: document.getElementById('step-explanation'),
  execPhaseBadge: document.getElementById('exec-phase-badge'),
  statusDot: document.getElementById('status-dot'),
  statusText: document.getElementById('status-text'),
  statSteps: document.getElementById('stat-steps'),
  statTotalSteps: document.getElementById('stat-total-steps'),
  statDepth: document.getElementById('stat-depth'),
  statLimitPill: document.getElementById('stat-limit-pill'),
  statNodes: document.getElementById('stat-nodes'),
  statCutoffs: document.getElementById('stat-cutoffs'),
  statOptLen: document.getElementById('stat-opt-len'),
  varEmpty: document.getElementById('var-empty'),
  varTarget: document.getElementById('var-target'),
  varTile: document.getElementById('var-tile'),
  varLevel: document.getElementById('var-level'),
  victoryBanner: document.getElementById('victory-banner'),
  victorySubtext: document.getElementById('victory-subtext'),
  cutoffBanner: document.getElementById('cutoff-banner'),
  cutoffSubtext: document.getElementById('cutoff-subtext'),
  btnShuffle: document.getElementById('btn-shuffle'),
  btnRun: document.getElementById('btn-run'),
  btnRunLabel: document.getElementById('btn-run-label'),
  btnPause: document.getElementById('btn-pause'),
  btnStep: document.getElementById('btn-step'),
  btnSound: document.getElementById('btn-sound'),
  soundIcon: document.getElementById('sound-icon'),
  soundLabel: document.getElementById('sound-label'),
  btnToggleNums: document.getElementById('btn-toggle-nums'),
  numsLabel: document.getElementById('nums-label'),
  limitSlider: document.getElementById('limit-slider'),
  limitLabel: document.getElementById('limit-label'),
  speedSlider: document.getElementById('speed-slider'),
  speedLabel: document.getElementById('speed-label'),
  customBoardForm: document.getElementById('custom-board-form'),
  customBoardInput: document.getElementById('custom-board-input'),
  customImgForm: document.getElementById('custom-img-form'),
  customImgInput: document.getElementById('custom-img-input'),
  btnResetImg: document.getElementById('btn-reset-img'),
};

const tileElements = new Map();
const codeLineElements = [];

/* ==========================================================================
   1. PYTHON BACKEND API CLIENT
   ========================================================================== */
async function apiGet(path) {
  const res = await fetch(path, { headers: { Accept: 'application/json' } });
  return res.json();
}

async function apiPost(path, payload = {}) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(payload),
  });
  return res.json();
}

/* ==========================================================================
   2. ANIME IMAGE MANAGEMENT
   ========================================================================== */
function applyPuzzleImage(url) {
  document.documentElement.style.setProperty('--puzzle-image', `url("${url}")`);
}

function handleCustomImageSubmit(e) {
  e.preventDefault();
  const rawUrl = dom.customImgInput.value.trim();
  if (!rawUrl) return;

  const tester = new Image();
  tester.onload = () => {
    applyPuzzleImage(rawUrl);
    updateStatus('Đã áp dụng hình ảnh anime mới cho bàn cờ và nền!', 'idle');
  };
  tester.onerror = () => {
    updateStatus('Không tải được ảnh từ URL này (có thể bị chặn CORS/hotlink). Giữ nguyên ảnh hiện tại.', 'paused');
  };
  tester.src = rawUrl;
}

function handleResetImage() {
  dom.customImgInput.value = '';
  applyPuzzleImage(DEFAULT_IMAGE_URL);
  updateStatus('Đã khôi phục ảnh anime mặc định!', 'idle');
}

/* ==========================================================================
   3. WEB AUDIO API SOUND EFFECTS
   ========================================================================== */
function ensureAudioContext() {
  if (!state.soundEnabled) return null;
  if (!state.audioCtx) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) {
      state.audioCtx = new AudioCtx();
    }
  }
  if (state.audioCtx && state.audioCtx.state === 'suspended') {
    state.audioCtx.resume().catch(() => {});
  }
  return state.audioCtx;
}

function playSlideSound(isCorrectPlacement) {
  const ctx = ensureAudioContext();
  if (!ctx) return;
  try {
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = isCorrectPlacement ? 'triangle' : 'sine';
    osc.frequency.setValueAtTime(isCorrectPlacement ? 520 : 320, now);
    osc.frequency.exponentialRampToValueAtTime(isCorrectPlacement ? 780 : 210, now + 0.085);
    gain.gain.setValueAtTime(0.08, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.095);
  } catch (_) {}
}

function playVictorySound() {
  const ctx = ensureAudioContext();
  if (!ctx) return;
  try {
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((freq, idx) => {
      const now = ctx.currentTime + idx * 0.09;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(0.09, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.36);
    });
  } catch (_) {}
}

/* ==========================================================================
   4. UI HELPERS (BOARD GEOMETRY, DOM INIT & RENDERING)
   ========================================================================== */
function isGoalLocal(arr) {
  for (let i = 0; i < 9; i++) {
    if (arr[i] !== GOAL_STATE[i]) return false;
  }
  return true;
}

function getAdjacentIndicesLocal(idx) {
  const row = Math.floor(idx / 3);
  const col = idx % 3;
  const neighbors = [];
  if (row > 0) neighbors.push(idx - 3);
  if (row < 2) neighbors.push(idx + 3);
  if (col > 0) neighbors.push(idx - 1);
  if (col < 2) neighbors.push(idx + 1);
  return neighbors;
}

function countInversionsLocal(arr) {
  let inv = 0;
  for (let i = 0; i < arr.length; i++) {
    if (arr[i] === 0) continue;
    for (let j = i + 1; j < arr.length; j++) {
      if (arr[j] !== 0 && arr[i] > arr[j]) inv++;
    }
  }
  return inv;
}

async function initCodePanel() {
  dom.codePanel.innerHTML = '';
  codeLineElements.length = 0;
  const data = await apiGet('/api/code');
  const lines = data.lines || [];
  lines.forEach((html, idx) => {
    const lineEl = document.createElement('div');
    lineEl.className = 'code-line';
    lineEl.dataset.line = String(idx + 1);
    lineEl.innerHTML = `<span class="code-line-num">${idx + 1}</span><span>${html}</span>`;
    dom.codePanel.appendChild(lineEl);
    codeLineElements.push(lineEl);
  });
}

function initTiles() {
  for (let num = 1; num <= 8; num++) {
    const goalIdx = num - 1;
    const goalRow = Math.floor(goalIdx / 3);
    const goalCol = goalIdx % 3;

    const tile = document.createElement('div');
    tile.className = 'puzzle-tile';
    tile.id = `tile-${num}`;
    tile.setAttribute('role', 'button');
    tile.setAttribute('tabindex', '0');
    tile.setAttribute('aria-label', `Mảnh anime số ${num}`);

    tile.style.setProperty('--goal-row', String(goalRow));
    tile.style.setProperty('--goal-col', String(goalCol));

    tile.innerHTML = `
      <span class="tile-number-pill">${num}</span>
      <span class="tile-badge" aria-hidden="true"></span>
    `;

    tile.addEventListener('click', () => handleTileClick(num));
    tile.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        handleTileClick(num);
      }
    });
    dom.boardStage.appendChild(tile);
    tileElements.set(num, tile);
  }
}

function highlightCodeLine(lineNumber, phase) {
  codeLineElements.forEach((el) => {
    el.classList.remove('active-line', 'active-swap', 'active-solved', 'active-cutoff');
  });
  if (!lineNumber) {
    dom.execPhaseBadge.textContent = 'IDLE';
    return;
  }
  const target = codeLineElements[lineNumber - 1];
  if (!target) return;
  if (phase === 'SWAP') {
    target.classList.add('active-swap');
  } else if (phase === 'SOLVED') {
    target.classList.add('active-solved');
  } else if (phase === 'CUTOFF') {
    target.classList.add('active-cutoff');
  } else {
    target.classList.add('active-line');
  }
  dom.execPhaseBadge.textContent = phase || 'DLS';
}

function updateVarInspector(emptyIdx, targetIdx, tileText, depthText) {
  dom.varEmpty.textContent = emptyIdx;
  dom.varTarget.textContent = targetIdx;
  dom.varTile.textContent = tileText;
  dom.varLevel.textContent = depthText;
}

function renderBoard() {
  const emptyIdx = state.board.indexOf(0);
  const movableIndices = new Set(getAdjacentIndicesLocal(emptyIdx));
  const canUserClick = !state.isRunning && !state.isBusyApi;

  for (let idx = 0; idx < 9; idx++) {
    const val = state.board[idx];
    if (val === 0) continue;

    const tileEl = tileElements.get(val);
    const row = Math.floor(idx / 3);
    const col = idx % 3;

    tileEl.style.setProperty('--row', String(row));
    tileEl.style.setProperty('--col', String(col));

    const isCorrect = val - 1 === idx;
    tileEl.classList.toggle('is-correct', isCorrect);
    tileEl.classList.toggle('is-movable', canUserClick && movableIndices.has(idx));
    tileEl.classList.toggle('is-candidate', state.candidateTiles.has(val));
    tileEl.classList.toggle('is-selected-move', state.selectedTile === val);
  }

  dom.boardWrapper.classList.toggle('is-solved', state.isSolved);
  dom.boardWrapper.classList.toggle('hide-numbers', !state.showNumbers);

  dom.statSteps.textContent = String(state.steps);
  dom.statDepth.textContent = String(state.currentDepth);
  dom.statLimitPill.textContent = String(state.depthLimit);

  if (state.solutionLength && state.solutionLength > 0) {
    dom.statTotalSteps.textContent = ` / ${state.solutionLength}`;
  } else {
    dom.statTotalSteps.textContent = '';
  }

  renderArrayBar();
  updateControls();
}

function renderArrayBar() {
  dom.arrayCells.innerHTML = '';
  state.board.forEach((val, idx) => {
    const cell = document.createElement('div');
    cell.className = 'array-cell';
    if (val === 0) cell.classList.add('is-empty-cell');
    if (val !== 0 && val - 1 === idx) cell.classList.add('is-correct-cell');
    if (state.swappedIndices.has(idx)) cell.classList.add('is-swapped-cell');

    cell.innerHTML = `
      <span class="text-[10px] text-purple-300/65 leading-none mb-1">[${idx}]</span>
      <span class="text-sm font-bold ${val === 0 ? 'text-pink-300' : 'text-white'} leading-none">${val}</span>
    `;
    dom.arrayCells.appendChild(cell);
  });

  dom.arrayRawText.textContent = `[${state.board.join(', ')}]`;
  const inv = countInversionsLocal(state.board);
  const ok = inv % 2 === 0;
  dom.solvableBadge.textContent = `Nghịch thế: ${inv} (${ok ? 'Giải được ✓' : 'Không giải được'})`;
}

function updateStatus(text, tone = 'idle') {
  dom.statusText.textContent = text;
  dom.statusDot.className = 'w-2 h-2 rounded-full';
  if (tone === 'running') {
    dom.statusDot.classList.add('bg-pink-400', 'animate-ping');
  } else if (tone === 'paused') {
    dom.statusDot.classList.add('bg-amber-400');
  } else if (tone === 'solved') {
    dom.statusDot.classList.add('bg-emerald-400');
  } else {
    dom.statusDot.classList.add('bg-purple-400');
  }
}

function updateControls() {
  const solved = isGoalLocal(state.board);
  dom.btnRun.disabled = state.isRunning || state.isBusyApi || solved;
  dom.btnPause.disabled = !state.isRunning;
  dom.btnStep.disabled = state.isRunning || state.isBusyApi || solved;
  dom.btnShuffle.disabled = state.isBusyApi;
  dom.btnRunLabel.textContent = state.isPaused ? 'Tiếp tục' : 'Chạy AI';
}

/* ==========================================================================
   5. EXECUTION ENGINE (POWERED BY PYTHON /api/solve MICRO-STEPS)
   ========================================================================== */
function clearTimer() {
  if (state.timerId !== null) {
    clearTimeout(state.timerId);
    state.timerId = null;
  }
}

function resetExecutionState() {
  clearTimer();
  state.isRunning = false;
  state.isPaused = false;
  state.currentDepth = 0;
  state.solutionLength = null;
  state.dlsStatus = 'IDLE';
  state.nodesExplored = 0;
  state.cutoffCount = 0;
  state.microSteps = [];
  state.microIndex = 0;
  state.candidateTiles.clear();
  state.selectedTile = null;
  state.swappedIndices.clear();
  dom.statNodes.textContent = '—';
  dom.statCutoffs.textContent = '—';
  dom.statOptLen.textContent = '—';
  dom.victoryBanner.classList.add('hidden');
  dom.cutoffBanner.classList.add('hidden');
  highlightCodeLine(null);
  updateVarInspector('—', '—', '—', '—');
}

async function prepareDLSPlanIfNeeded() {
  if (state.microSteps.length > 0 && state.microIndex < state.microSteps.length) {
    return true;
  }
  if (isGoalLocal(state.board)) return false;

  dom.cutoffBanner.classList.add('hidden');
  state.isBusyApi = true;
  updateStatus(`Đang gọi Python Backend tính DLS (L = ${state.depthLimit})...`, 'running');
  updateControls();

  try {
    const result = await apiPost('/api/solve', {
      board: state.board,
      limit: state.depthLimit,
      base_step_count: 0,
    });

    if (!result.ok) {
      updateStatus(result.error || 'Lỗi từ Python Backend.', 'paused');
      return false;
    }

    state.steps = 0;
    state.currentDepth = 0;
    state.dlsStatus = result.status;
    state.solutionLength = result.solution_length;
    state.nodesExplored = result.nodes_explored;
    state.cutoffCount = result.cutoff_count;
    state.microSteps = result.micro_steps || [];
    state.microIndex = 0;

    dom.statNodes.textContent = result.nodes_explored.toLocaleString('vi-VN');
    dom.statCutoffs.textContent = result.cutoff_count.toLocaleString('vi-VN');
    dom.statOptLen.textContent =
      result.status === 'SOLVED' && result.solution_length !== null
        ? `${result.solution_length} bước`
        : result.status;
    return true;
  } catch (err) {
    updateStatus('Không kết nối được tới Python Server! Hãy chạy `python main.py`.', 'paused');
    return false;
  } finally {
    state.isBusyApi = false;
    updateControls();
  }
}

function executeNextMicroStep() {
  if (state.microIndex >= state.microSteps.length) {
    state.isRunning = false;
    clearTimer();
    renderBoard();
    return false;
  }

  const micro = state.microSteps[state.microIndex];
  state.microIndex++;

  highlightCodeLine(micro.line, micro.phase);
  dom.stepExplanation.textContent = micro.explanation;

  state.board = [...micro.board];
  state.steps = micro.step_num;
  state.currentDepth = micro.current_depth;
  state.candidateTiles = new Set(micro.candidate_tiles || []);
  state.selectedTile = micro.selected_tile;
  state.swappedIndices = new Set(micro.swapped_indices || []);

  updateVarInspector(micro.var_empty, micro.var_target, micro.var_tile, micro.var_level);

  if (micro.phase === 'SWAP') {
    playSlideSound(Boolean(micro.placed_correctly));
  }

  if (micro.is_final_solved) {
    state.isSolved = true;
    state.isRunning = false;
    state.isPaused = false;
    clearTimer();
    triggerCelebration(
      `Python DLS hoàn tất ở độ sâu ${state.solutionLength}/${micro.limit} (đã duyệt ${state.nodesExplored.toLocaleString('vi-VN')} trạng thái, ${state.cutoffCount.toLocaleString('vi-VN')} lần cutoff).`
    );
  } else if (micro.is_final_cutoff) {
    state.isRunning = false;
    state.isPaused = false;
    clearTimer();
    showCutoffNotice(
      `Không tìm thấy nghiệm ở độ sâu ≤ ${state.depthLimit} (Python đã duyệt ${state.nodesExplored.toLocaleString('vi-VN')} trạng thái, ${state.cutoffCount.toLocaleString('vi-VN')} lần cutoff). Hãy kéo thanh Limit cao hơn và thử lại.`
    );
  }

  renderBoard();
  return state.microIndex < state.microSteps.length;
}

function scheduleNextTick() {
  clearTimer();
  if (!state.isRunning) return;

  const hasMore = executeNextMicroStep();
  if (hasMore && state.isRunning) {
    const currentPhase = state.microSteps[state.microIndex - 1]?.phase;
    const extraWait = currentPhase === 'SWAP' ? Math.min(180, Math.round(state.delayMs * 0.45)) : 0;
    state.timerId = setTimeout(scheduleNextTick, state.delayMs + extraWait);
  } else {
    state.isRunning = false;
    clearTimer();
    updateControls();
  }
}

async function handleRunAI() {
  ensureAudioContext();
  if (isGoalLocal(state.board)) return;
  const ready = await prepareDLSPlanIfNeeded();
  if (!ready) return;

  state.isRunning = true;
  state.isPaused = false;
  updateStatus(`AI đang chạy Python DLS (giới hạn độ sâu L = ${state.depthLimit})...`, 'running');
  updateControls();
  scheduleNextTick();
}

function handlePauseAI() {
  if (!state.isRunning) return;
  clearTimer();
  state.isRunning = false;
  state.isPaused = true;
  updateStatus('Đã tạm dừng — Bấm Tiếp tục hoặc Từng bước', 'paused');
  dom.execPhaseBadge.textContent = 'PAUSED';
  renderBoard();
}

async function handleNextStep() {
  ensureAudioContext();
  if (state.isRunning || isGoalLocal(state.board)) return;
  const ready = await prepareDLSPlanIfNeeded();
  if (!ready) return;

  state.isPaused = true;
  updateStatus(`Chế độ đi từng bước Python DLS (Limit = ${state.depthLimit})`, 'paused');
  executeNextMicroStep();
}

async function handleShuffle() {
  ensureAudioContext();
  resetExecutionState();
  state.isBusyApi = true;
  updateControls();

  try {
    const data = await apiPost('/api/shuffle', { min_steps: 8, max_steps: 12 });
    state.board = data.board;
    state.inversions = data.inversions;
    state.solvable = data.solvable;
    state.steps = 0;
    state.isSolved = Boolean(data.is_goal);

    dom.stepExplanation.innerHTML =
      `Python Backend đã trộn một bàn cờ <strong>100% giải được</strong> (${data.inversions} nghịch thế chẵn). Bấm <strong>Chạy AI</strong> để giải bằng <strong>DLS</strong> với giới hạn <code>L = ${state.depthLimit}</code>.`;
    updateStatus('Đã trộn bàn cờ mới từ Python — Sẵn sàng!', 'idle');
  } catch (err) {
    updateStatus('Không gọi được /api/shuffle từ Python Backend.', 'paused');
  } finally {
    state.isBusyApi = false;
    renderBoard();
  }
}

async function handleCustomBoardSubmit(e) {
  e.preventDefault();
  if (state.isRunning) return;
  const raw = dom.customBoardInput.value.trim();
  if (!raw) return;

  resetExecutionState();
  try {
    const data = await apiPost('/api/validate', { input: raw });
    if (!data.ok) {
      updateStatus(data.message || 'Trạng thái bàn cờ không hợp lệ!', 'paused');
      dom.stepExplanation.textContent = `Lỗi đầu vào từ Python input_handler.py: ${data.message}`;
      return;
    }
    state.board = data.board;
    state.steps = 0;
    state.isSolved = Boolean(data.is_goal);
    updateStatus(`Đã áp dụng bàn cờ tùy chỉnh (${data.inversions} nghịch thế)`, 'idle');
    dom.stepExplanation.textContent = `Đã xác thực bàn cờ [${data.board.join(', ')}] qua Python input_handler.py. Bấm "Chạy AI" để giải bằng DLS!`;
    renderBoard();
  } catch (err) {
    updateStatus('Không thể xác thực bàn cờ qua Python Backend.', 'paused');
  }
}

function handleLimitChange() {
  const newLimit = Number(dom.limitSlider.value);
  state.depthLimit = newLimit;
  dom.limitLabel.textContent = `L = ${newLimit}`;
  dom.statLimitPill.textContent = String(newLimit);

  if (!state.isRunning && (state.solutionLength !== null || state.dlsStatus === 'CUTOFF')) {
    resetExecutionState();
    updateStatus(`Đã cập nhật giới hạn DLS thành L = ${newLimit} — Bấm Chạy AI để thử lại`, 'idle');
  }
  renderBoard();
}

async function handleTileClick(tileNumber) {
  if (state.isRunning || state.isBusyApi) return;
  ensureAudioContext();

  try {
    const res = await apiPost('/api/move', { board: state.board, tile: tileNumber });
    if (!res.ok || !res.moved) return;

    if (state.solutionLength !== null || state.dlsStatus === 'CUTOFF') {
      resetExecutionState();
    }

    state.board = res.board;
    state.steps++;
    state.swappedIndices = new Set([res.empty_index, res.tile_index]);
    playSlideSound(Boolean(res.placed_correctly));

    if (res.is_goal) {
      state.isSolved = true;
      triggerCelebration(`Bạn đã tự ghép hoàn chỉnh bức tranh anime trong ${state.steps} bước!`);
    } else {
      state.isSolved = false;
      dom.victoryBanner.classList.add('hidden');
      dom.cutoffBanner.classList.add('hidden');
      updateStatus(`Bạn vừa trượt mảnh #${tileNumber} (Bước ${state.steps})`, 'idle');
      dom.stepExplanation.textContent = `Thao tác thủ công (Python /api/move): swap(board, ${res.empty_index}, ${res.tile_index}). Bấm "Chạy AI" để DLS giải tiếp trong giới hạn L = ${state.depthLimit}.`;
    }

    renderBoard();
  } catch (err) {
    updateStatus('Lỗi khi gửi thao tác trượt về Python Backend.', 'paused');
  }
}

function showCutoffNotice(subtext) {
  dom.cutoffSubtext.textContent = subtext;
  dom.cutoffBanner.classList.remove('hidden');
  updateStatus(`Python DLS chạm giới hạn độ sâu L = ${state.depthLimit} (CUTOFF)`, 'paused');
}

function triggerCelebration(subtext) {
  dom.cutoffBanner.classList.add('hidden');
  dom.victorySubtext.textContent = subtext;
  dom.victoryBanner.classList.remove('hidden');
  updateStatus('Hoàn thành! Bức tranh anime đã được ghép trọn vẹn.', 'solved');
  playVictorySound();

  if (typeof window.confetti === 'function') {
    try {
      window.confetti({
        particleCount: 75,
        spread: 72,
        origin: { y: 0.62 },
        colors: ['#6B21A8', '#9333EA', '#EC4899', '#F472B6', '#FDE047'],
      });
    } catch (_) {}
  }
}

function handleSpeedChange() {
  const val = Number(dom.speedSlider.value);
  const ratio = (val - 1) / 99;
  const delay = Math.round(900 - Math.pow(ratio, 0.72) * 845);
  state.delayMs = Math.max(55, delay);

  let tier = 'Trung bình';
  if (state.delayMs >= 600) tier = 'Chậm';
  else if (state.delayMs <= 160) tier = 'Rất nhanh';
  else if (state.delayMs <= 280) tier = 'Nhanh';

  dom.speedLabel.textContent = `${tier} (${state.delayMs}ms)`;

  const tileDur = Math.max(0.14, Math.min(0.38, state.delayMs / 950));
  document.documentElement.style.setProperty('--tile-duration', `${tileDur.toFixed(2)}s`);
}

function handleToggleSound() {
  state.soundEnabled = !state.soundEnabled;
  dom.soundIcon.textContent = state.soundEnabled ? '🔊' : '🔇';
  dom.soundLabel.textContent = state.soundEnabled ? 'Âm thanh: Bật' : 'Âm thanh: Tắt';
}

function handleToggleNumbers() {
  state.showNumbers = !state.showNumbers;
  dom.numsLabel.textContent = state.showNumbers ? 'Số mảnh: Hiện' : 'Số mảnh: Ẩn';
  renderBoard();
}

/* ==========================================================================
   6. BOOTSTRAP
   ========================================================================== */
async function initApp() {
  applyPuzzleImage(DEFAULT_IMAGE_URL);
  initTiles();

  dom.btnShuffle.addEventListener('click', handleShuffle);
  dom.btnRun.addEventListener('click', handleRunAI);
  dom.btnPause.addEventListener('click', handlePauseAI);
  dom.btnStep.addEventListener('click', handleNextStep);
  dom.btnSound.addEventListener('click', handleToggleSound);
  dom.btnToggleNums.addEventListener('click', handleToggleNumbers);
  dom.limitSlider.addEventListener('input', handleLimitChange);
  dom.speedSlider.addEventListener('input', handleSpeedChange);
  dom.customBoardForm.addEventListener('submit', handleCustomBoardSubmit);
  dom.customImgForm.addEventListener('submit', handleCustomImageSubmit);
  dom.btnResetImg.addEventListener('click', handleResetImage);

  handleSpeedChange();
  handleLimitChange();

  try {
    await initCodePanel();
    await handleShuffle();
  } catch (err) {
    updateStatus('Không kết nối được Python Backend! Hãy chạy `python main.py`.', 'paused');
  }
}

window.addEventListener('DOMContentLoaded', initApp);
