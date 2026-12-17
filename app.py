import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Jogo da Cobrinha — Mouse & Touch",
    page_icon="🐍",
    layout="centered",
)

st.title("🐍 Jogo da Cobrinha")
st.caption("Mova o mouse ou toque/arraste na tela para guiar a cobra. Coma as frutas para crescer e acelerar.")

GAME_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {
    box-sizing: border-box;
    user-select: none;
    -webkit-user-select: none;
    touch-action: none;
  }
  body {
    margin: 0;
    padding: 8px;
    background: transparent;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    color: #f8fafc;
  }
  .hud {
    width: 100%;
    max-width: 520px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 12px 12px 0 0;
    padding: 10px 16px;
    font-size: 15px;
    font-weight: 600;
  }
  .badge {
    background: #1e293b;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 13px;
    color: #e2e8f0;
  }
  .badge span {
    color: #4ade80;
    font-weight: 700;
  }
  .stage {
    position: relative;
    width: 100%;
    max-width: 520px;
    aspect-ratio: 1 / 1;
    background: #090d16;
    border: 1px solid #1e293b;
    border-top: none;
    border-radius: 0 0 12px 12px;
    overflow: hidden;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
  }
  canvas {
    width: 100%;
    height: 100%;
    display: block;
    cursor: crosshair;
  }
  .overlay {
    position: absolute;
    inset: 0;
    background: rgba(9, 13, 22, 0.84);
    backdrop-filter: blur(4px);
    display: none;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 24px;
    gap: 12px;
  }
  .overlay.visible {
    display: flex;
  }
  .overlay h2 {
    margin: 0;
    font-size: 28px;
    color: #f87171;
  }
  .overlay p {
    margin: 0;
    font-size: 16px;
    color: #e2e8f0;
  }
  .final-score {
    font-size: 20px;
    font-weight: 700;
    color: #4ade80;
  }
  button.restart-btn {
    margin-top: 6px;
    background: #22c55e;
    color: #052e16;
    border: none;
    border-radius: 10px;
    padding: 12px 24px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    transition: transform 0.12s ease, background 0.15s ease;
  }
  button.restart-btn:hover {
    background: #4ade80;
    transform: translateY(-1px);
  }
  button.restart-btn:active {
    transform: scale(0.98);
  }
  .hint {
    margin-top: 8px;
    font-size: 12px;
    color: #64748b;
    text-align: center;
  }
</style>
</head>
<body>
  <div class="hud">
    <div class="badge">Placar: <span id="score">0</span></div>
    <div class="badge">Fruta atual: <span id="fruitName">Maçã</span></div>
    <div class="badge">Velocidade: <span id="speedLabel">1.0x</span></div>
  </div>

  <div class="stage">
    <canvas id="gameCanvas" width="520" height="520"></canvas>

    <div class="overlay" id="gameOverOverlay">
      <h2>Fim de jogo</h2>
      <p>A cobrinha colidiu com o próprio corpo.</p>
      <div class="final-score">Placar final: <span id="finalScore">0</span></div>
      <button class="restart-btn" id="restartBtn" type="button">Reiniciar</button>
    </div>
  </div>

  <div class="hint">Tela aberta sem bordas mortais: ao atravessar um lado, a cobrinha sai pelo lado oposto.</div>

<script>
(() => {
  const canvas = document.getElementById("gameCanvas");
  const ctx = canvas.getContext("2d");

  const scoreEl = document.getElementById("score");
  const fruitNameEl = document.getElementById("fruitName");
  const speedLabelEl = document.getElementById("speedLabel");
  const overlayEl = document.getElementById("gameOverOverlay");
  const finalScoreEl = document.getElementById("finalScore");
  const restartBtn = document.getElementById("restartBtn");

  const GRID_SIZE = 20; // 20x20 células
  const CELL_PX = canvas.width / GRID_SIZE;

  const FRUITS = [
    { name: "Maçã", emoji: "🍎", color: "#ef4444" },
    { name: "Banana", emoji: "🍌", color: "#eab308" },
    { name: "Uva", emoji: "🍇", color: "#a855f7" },
    { name: "Morango", emoji: "🍓", color: "#f43f5e" },
    { name: "Laranja", emoji: "🍊", color: "#f97316" },
    { name: "Melancia", emoji: "🍉", color: "#10b981" }
  ];

  // Intervalo inicial lento (ms por passo) e limite mínimo rápido
  const INITIAL_STEP_MS = 210;
  const MIN_STEP_MS = 68;
  const SPEED_STEP_REDUCTION = 6;

  let snake = [];
  let dir = { x: 1, y: 0 };
  let desiredDir = { x: 1, y: 0 };
  let pointerTarget = null; // { x: px, y: px } em coordenadas do canvas
  let fruit = null;
  let fruitIndex = 0;
  let score = 0;
  let stepIntervalMs = INITIAL_STEP_MS;
  let lastStepTime = 0;
  let gameOver = false;

  function pickNextFruitIndex(prevIndex) {
    if (FRUITS.length <= 1) return 0;
    let next = Math.floor(Math.random() * FRUITS.length);
    if (next === prevIndex) {
      next = (next + 1) % FRUITS.length;
    }
    return next;
  }

  function spawnFruit() {
    const occupied = new Set(snake.map(seg => `${seg.x},${seg.y}`));
    const freeCells = [];
    for (let y = 0; y < GRID_SIZE; y++) {
      for (let x = 0; x < GRID_SIZE; x++) {
        if (!occupied.has(`${x},${y}`)) {
          freeCells.push({ x, y });
        }
      }
    }
    if (freeCells.length === 0) return;
    const cell = freeCells[Math.floor(Math.random() * freeCells.length)];
    fruitIndex = pickNextFruitIndex(fruitIndex);
    fruit = {
      x: cell.x,
      y: cell.y,
      type: FRUITS[fruitIndex]
    };
    fruitNameEl.textContent = fruit.type.name;
  }

  function updateHud() {
    scoreEl.textContent = String(score);
    const mult = (INITIAL_STEP_MS / stepIntervalMs).toFixed(1);
    speedLabelEl.textContent = `${mult}x`;
  }

  function resetGame() {
    const mid = Math.floor(GRID_SIZE / 2);
    snake = [
      { x: mid, y: mid },
      { x: mid - 1, y: mid },
      { x: mid - 2, y: mid }
    ];
    dir = { x: 1, y: 0 };
    desiredDir = { x: 1, y: 0 };
    pointerTarget = null;
    score = 0;
    stepIntervalMs = INITIAL_STEP_MS;
    lastStepTime = performance.now();
    gameOver = false;
    fruitIndex = -1;
    overlayEl.classList.remove("visible");
    spawnFruit();
    updateHud();
  }

  function updatePointer(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const px = (clientX - rect.left) * scaleX;
    const py = (clientY - rect.top) * scaleY;
    pointerTarget = { x: px, y: py };

    if (!snake.length || gameOver) return;
    const headCenterX = (snake[0].x + 0.5) * CELL_PX;
    const headCenterY = (snake[0].y + 0.5) * CELL_PX;
    const dx = px - headCenterX;
    const dy = py - headCenterY;

    // Evita oscilar quando o ponteiro está muito próximo ao centro da cabeça
    if (Math.hypot(dx, dy) < CELL_PX * 0.45) return;

    let candidate = null;
    if (Math.abs(dx) > Math.abs(dy)) {
      candidate = { x: dx > 0 ? 1 : -1, y: 0 };
    } else {
      candidate = { x: 0, y: dy > 0 ? 1 : -1 };
    }

    // Impede inversão direta de 180 graus
    const isOpposite = (candidate.x === -dir.x && candidate.y === -dir.y);
    if (!isOpposite) {
      desiredDir = candidate;
    }
  }

  canvas.addEventListener("pointermove", (e) => {
    updatePointer(e.clientX, e.clientY);
  }, { passive: true });

  canvas.addEventListener("pointerdown", (e) => {
    updatePointer(e.clientX, e.clientY);
  }, { passive: true });

  canvas.addEventListener("touchstart", (e) => {
    if (e.touches.length > 0) {
      updatePointer(e.touches[0].clientX, e.touches[0].clientY);
    }
  }, { passive: true });

  canvas.addEventListener("touchmove", (e) => {
    if (e.touches.length > 0) {
      updatePointer(e.touches[0].clientX, e.touches[0].clientY);
    }
  }, { passive: true });

  restartBtn.addEventListener("click", () => {
    resetGame();
  });

  function step() {
    dir = { ...desiredDir };

    // Tela aberta sem obstáculos: wrap-around nas bordas
    const nextX = (snake[0].x + dir.x + GRID_SIZE) % GRID_SIZE;
    const nextY = (snake[0].y + dir.y + GRID_SIZE) % GRID_SIZE;
    const nextHead = { x: nextX, y: nextY };

    const willEat = fruit && nextHead.x === fruit.x && nextHead.y === fruit.y;

    // Se não vai comer, a cauda avança e libera a última célula; se vai comer, a cauda permanece
    const bodyToCheck = willEat ? snake : snake.slice(0, -1);
    const hitSelf = bodyToCheck.some(seg => seg.x === nextHead.x && seg.y === nextHead.y);

    if (hitSelf) {
      gameOver = true;
      finalScoreEl.textContent = String(score);
      overlayEl.classList.add("visible");
      return;
    }

    snake.unshift(nextHead);

    if (willEat) {
      score += 1;
      stepIntervalMs = Math.max(MIN_STEP_MS, stepIntervalMs - SPEED_STEP_REDUCTION);
      spawnFruit();
      updateHud();
    } else {
      snake.pop();
    }
  }

  function drawGrid() {
    ctx.strokeStyle = "rgba(148, 163, 184, 0.06)";
    ctx.lineWidth = 1;
    for (let i = 1; i < GRID_SIZE; i++) {
      const pos = i * CELL_PX;
      ctx.beginPath();
      ctx.moveTo(pos, 0);
      ctx.lineTo(pos, canvas.height);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(0, pos);
      ctx.lineTo(canvas.width, pos);
      ctx.stroke();
    }
  }

  function drawPointerGuide() {
    if (!pointerTarget || gameOver || !snake.length) return;
    const hx = (snake[0].x + 0.5) * CELL_PX;
    const hy = (snake[0].y + 0.5) * CELL_PX;

    ctx.save();
    ctx.strokeStyle = "rgba(74, 222, 128, 0.22)";
    ctx.setLineDash([5, 5]);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(hx, hy);
    ctx.lineTo(pointerTarget.x, pointerTarget.y);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(74, 222, 128, 0.35)";
    ctx.beginPath();
    ctx.arc(pointerTarget.x, pointerTarget.y, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawFruit() {
    if (!fruit) return;
    const cx = (fruit.x + 0.5) * CELL_PX;
    const cy = (fruit.y + 0.5) * CELL_PX;

    ctx.save();
    ctx.fillStyle = fruit.type.color + "28";
    ctx.beginPath();
    ctx.arc(cx, cy, CELL_PX * 0.44, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = `${Math.floor(CELL_PX * 0.72)}px "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(fruit.type.emoji, cx, cy + 1);
    ctx.restore();
  }

  function drawSnake() {
    snake.forEach((seg, idx) => {
      const x = seg.x * CELL_PX;
      const y = seg.y * CELL_PX;
      const isHead = idx === 0;
      const pad = isHead ? 1.5 : 2.5;
      const radius = isHead ? 7 : 5;

      ctx.fillStyle = isHead ? "#4ade80" : "#22c55e";
      ctx.beginPath();
      ctx.roundRect(x + pad, y + pad, CELL_PX - pad * 2, CELL_PX - pad * 2, radius);
      ctx.fill();

      if (isHead) {
        // Olhos simples indicando direção
        ctx.fillStyle = "#052e16";
        const eyeOffsetX = dir.x * 4;
        const eyeOffsetY = dir.y * 4;
        const perpX = -dir.y * 4.5;
        const perpY = dir.x * 4.5;
        const cx = x + CELL_PX / 2 + eyeOffsetX;
        const cy = y + CELL_PX / 2 + eyeOffsetY;

        ctx.beginPath();
        ctx.arc(cx + perpX, cy + perpY, 2.3, 0, Math.PI * 2);
        ctx.arc(cx - perpX, cy - perpY, 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
    });
  }

  function render() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawGrid();
    drawPointerGuide();
    drawFruit();
    drawSnake();
  }

  function loop(now) {
    if (!gameOver && now - lastStepTime >= stepIntervalMs) {
      lastStepTime = now;
      step();
    }
    render();
    requestAnimationFrame(loop);
  }

  resetGame();
  requestAnimationFrame(loop);
})();
</script>
</body>
</html>
"""

components.html(GAME_HTML, height=640, scrolling=False)
