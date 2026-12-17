import base64
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Jogo da Cobrinha",
    page_icon="🐍",
    layout="centered",
)

st.title("🐍 Jogo da Cobrinha")
st.caption("Desktop: ↑ ↓ ← → · Mobile: deslize suavemente na tela.")

HTML_DOC = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no" />
<style>
  * { box-sizing: border-box; user-select: none; touch-action: none; }
  body {
    margin: 0; padding: 8px; background: transparent; font-family: sans-serif;
    display: flex; flex-direction: column; align-items: center; color: #f8fafc;
  }
  .hud {
    width: 100%; max-width: 520px; display: flex; justify-content: space-between;
    background: #0f172a; border: 1px solid #1e293b; border-radius: 12px 12px 0 0;
    padding: 10px 16px; font-size: 14px; font-weight: 600;
  }
  .badge { background: #1e293b; padding: 4px 10px; border-radius: 999px; }
  .badge span { color: #4ade80; font-weight: 700; }
  .stage {
    position: relative; width: 100%; max-width: 520px; aspect-ratio: 1 / 1;
    background: #090d16; border: 1px solid #1e293b; border-top: none;
    border-radius: 0 0 12px 12px; overflow: hidden;
  }
  canvas { width: 100%; height: 100%; display: block; }
  .overlay {
    position: absolute; inset: 0; background: rgba(9, 13, 22, 0.85);
    display: none; flex-direction: column; justify-content: center; align-items: center;
    text-align: center; padding: 24px; gap: 12px;
  }
  .overlay.visible { display: flex; }
  .overlay h2 { margin: 0; font-size: 28px; color: #f87171; }
  .final-score { font-size: 20px; font-weight: 700; color: #4ade80; }
  button.restart-btn {
    background: #22c55e; color: #052e16; border: none;
    border-radius: 10px; padding: 12px 24px; font-size: 15px; font-weight: 700; cursor: pointer;
  }
</style>
</head>
<body>
  <div class="hud">
    <div class="badge">Placar: <span id="score">0</span></div>
    <div class="badge">Fruta: <span id="fruitName">Maçã</span></div>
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

  const GRID = 20;
  const CELL = canvas.width / GRID;
  const SWIPE = 22;
  const INIT_MS = 210;
  const MIN_MS = 68;
  const STEP_DEC = 6;

  const FRUITS = [
    { name: "Maçã", emoji: "🍎", color: "#ef4444" },
    { name: "Banana", emoji: "🍌", color: "#eab308" },
    { name: "Uva", emoji: "🍇", color: "#a855f7" },
    { name: "Morango", emoji: "🍓", color: "#f43f5e" },
    { name: "Laranja", emoji: "🍊", color: "#f97316" },
    { name: "Melancia", emoji: "🍉", color: "#10b981" }
  ];

  const KEYS = {
    ArrowUp: { x: 0, y: -1 },
    ArrowDown: { x: 0, y: 1 },
    ArrowLeft: { x: -1, y: 0 },
    ArrowRight: { x: 1, y: 0 }
  };

  let snake = [];
  let prevSnake = [];
  let dir = { x: 1, y: 0 };
  let queue = [];
  let fruit = null;
  let fruitIdx = -1;
  let score = 0;
  let intervalMs = INIT_MS;
  let lastTime = 0;
  let gameOver = false;
  let touchPt = null;

  function nextFruitIdx(prev) {
    let idx = Math.floor(Math.random() * FRUITS.length);
    return idx === prev ? (idx + 1) % FRUITS.length : idx;
  }

  function spawnFruit() {
