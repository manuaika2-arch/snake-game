import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Jogo da Cobrinha — Setinhas do Teclado",
    page_icon="🐍",
    layout="centered",
)

st.title("🐍 Jogo da Cobrinha")
st.caption("Use as setinhas do teclado para guiar a cobra. Coma as frutas para crescer e acelerar.")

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
    <canvas id="gameCanvas" width="520" height="520" tabindex="0"></canvas>

    <div class="overlay" id="gameOverOverlay">
      <h2>Fim de jogo</h2>
      <p>A cobrinha colidiu com o próprio corpo.</p>
      <div class="final-score">Placar final: <span id="finalScore">0</span></div>
      <button class="restart-btn" id="restartBtn" type="button">Reiniciar</button>
    </div>
  </div>

  <div class="hint">Use ↑ ↓ ← → para mudar de direção. Tela aberta sem bordas mortais.</div>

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
  let dirQueue = [];
  let fruit = null;
  let fruitIndex = 0;
  let score = 0;
  let stepIntervalMs = INITIAL_STEP_MS;
  let lastStepTime = 0;
  let gameOver = false;

  const KEY_TO_DIR = {
    ArrowUp: { x: 0, y: -1 },
    ArrowDown: { x: 0, y: 1 },
    ArrowLeft: { x: -1, y: 0 },
    ArrowRight: { x: 1, y: 0 }
  };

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
    const mult = (INITIAL_STEP_MS / stepIntervalMs).
