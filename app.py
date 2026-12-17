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

  const GRID_SIZE = 20;
  const CELL_PX = canvas.width / GRID_SIZE;

  const FRUITS = [
    { name: "Maçã", emoji: "🍎", color: "#ef4444" },
    { name: "Banana", emoji: "🍌", color: "#eab308" },
    { name: "Uva", emoji: "🍇", color: "#a855f7" },
    { name: "Morango", emoji: "🍓", color: "#f43f5e" },
    { name: "Laranja", emoji: "🍊", color: "#f97316" },
    { name: "Melancia", emoji: "🍉", color: "#10b981" }
  ];

  const INITIAL_STEP_MS = 210;
  const MIN_STEP_MS = 68;
  const SPEED_STEP_REDUCTION = 6;

  let snake = [];
  let prevSnake = [];
  let dir = { x: 1, y: 0 };
  let desiredDir = { x: 1, y: 0 };
  let pointerTarget = null;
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
    prevSnake = snake.map(seg => ({ ...seg }));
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

    if (Math.hypot(dx, dy) < CELL_PX * 0.45) return;

    let candidate = null;
    if (Math.abs(dx) > Math.abs(dy)) {
      candidate = { x: dx > 0 ? 1 : -1, y: 0 };
    } else {
      candidate = { x: 0, y: dy > 0 ? 1 : -1 };
    }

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
    prevSnake = snake.map(seg => ({ ...seg }));
    dir = { ...desiredDir };

    const nextX = (snake[0].x + dir.x + GRID_SIZE) % GRID_SIZE;
    const nextY = (snake[0].y + dir.y + GRID_SIZE) % GRID_SIZE;
    const nextHead = { x: nextX, y: nextY };

    const willEat = fruit && nextHead.x === fruit.x && nextHead.y === fruit.y;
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

    // Garante que prevSnake tenha o mesmo comprimento para interpolação suave
    while (prevSnake.length < snake.length) {
      prevSnake.push({ ...prevSnake[prevSnake.length - 1] });
    }
    if (prevSnake.length > snake.length) {
      prevSnake.length = snake.length;
    }
  }

  function getInterpolatedPoints(alpha) {
    return snake.map((curr, i) => {
      const prev = prevSnake[i] || curr;
      let dx = curr.x - prev.x;
      let dy = curr.y - prev.y;

      // Evita risco longo atravessando a tela quando ocorre wrap-around nas bordas
      if (Math.abs(dx) > 1) dx = 0;
      if (Math.abs(dy) > 1) dy = 0;

      return {
        x: (prev.x + dx * alpha + 0.5) * CELL_PX,
        y: (prev.y + dy * alpha + 0.5) * CELL_PX,
        wrapped: Math.abs(curr.x - prev.x) > 1 || Math.abs(curr.y - prev.y) > 1
      };
    });
  }

  function splitIntoContinuousRuns(points) {
    const runs = [];
    let current = [];
    for (let i = 0; i < points.length; i++) {
      const pt = points[i];
      if (i > 0) {
        const prevPt = points[i - 1];
        const dist = Math.hypot(pt.x - prevPt.x, pt.y - prevPt.y);
        if (dist > CELL_PX * 1.8) {
          if (current.length) runs.push(current);
          current = [];
        }
      }
      current.push(pt);
    }
    if (current.length) runs.push(current);
    return runs;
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

  function drawPointerGuide(headPt) {
    if (!pointerTarget || gameOver || !headPt) return;
    ctx.save();
    ctx.strokeStyle = "rgba(74, 222, 128, 0.22)";
    ctx.setLineDash([5, 5]);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(headPt.x, headPt.y);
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

  function drawSmoothSnake(alpha) {
    if (!snake.length) return;
    const points = getInterpolatedPoints(alpha);
    const runs = splitIntoContinuousRuns(points);
    const baseRadius = CELL_PX * 0.42;

    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    // Desenha o corpo suavemente afilado segmento a segmento
    for (const run of runs) {
      if (run.length === 1) {
        const p = run[0];
        ctx.fillStyle = "#22c55e";
        ctx.beginPath();
        ctx.arc(p.x, p.y, baseRadius * 0.85, 0, Math.PI * 2);
        ctx.fill();
        continue;
      }

      for (let i = 0; i < run.length - 1; i++) {
        const p1 = run[i];
        const p2 = run[i + 1];
        const t = i / Math.max(1, snake.length - 1);
        const radius = baseRadius * (1 - t * 0.45);

        ctx.strokeStyle = i === 0 ? "#4ade80" : "#22c55e";
        ctx.lineWidth = radius * 2;
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.stroke();
      }
    }

    // Cabeça arredondada e suave
    const head = points[0];
    const headRadius = baseRadius * 1.06;

    ctx.fillStyle = "#4ade80";
    ctx.beginPath();
    ctx.arc(head.x, head.y, headRadius, 0, Math.PI * 2);
    ctx.fill();

    // Brilho suave na cabeça
    ctx.fillStyle = "rgba(255, 255, 255, 0.16)";
    ctx.beginPath();
    ctx.arc(head.x - dir.x * 2 - dir.y * 2, head.y - dir.y * 2 + dir.x * 2, headRadius * 0.45, 0, Math.PI * 2);
    ctx.fill();

    // Olhos arredondados orientados pela direção
    const angle = Math.atan2(dir.y, dir.x);
    const forwardDist = headRadius * 0.36;
    const sideDist = headRadius * 0.46;

    const ex1 = head.x + Math.cos(angle) * forwardDist - Math.sin(angle) * sideDist;
    const ey1 = head.y + Math.sin(angle) * forwardDist + Math.cos(angle) * sideDist;
    const ex2 = head.x + Math.cos(angle) * forwardDist + Math.sin(angle) * sideDist;
    const ey2 = head.y + Math.sin(angle) * forwardDist - Math.cos(angle) * sideDist;

    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.arc(ex1, ey1, 3.2, 0, Math.PI * 2);
    ctx.arc(ex2, ey2, 3.2, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#052e16";
    ctx.beginPath();
    ctx.arc(ex1 + Math.cos(angle) * 0.9, ey1 + Math.sin(angle) * 0.9, 1.7, 0, Math.PI * 2);
    ctx.arc(ex2 + Math.cos(angle) * 0.9, ey2 + Math.sin(angle) * 0.9, 1.7, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
    return head;
  }

  function render(alpha) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawGrid();
    const headPt = drawSmoothSnake(alpha);
    drawPointerGuide(headPt);
    drawFruit();
  }

  function loop(now) {
    if (!gameOver && now - lastStepTime >= stepIntervalMs) {
      lastStepTime = now;
      step();
    }
    const alpha = gameOver ? 1 : Math.min(1, Math.max(0, (now - lastStepTime) / stepIntervalMs));
    render(alpha);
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
