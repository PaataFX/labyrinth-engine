const inWebFolder = window.location.pathname.includes("/web/");
const SECTOR_URL = inWebFolder
  ? "../data/generated/sectors.json"
  : "./data/generated/sectors.json";
const VISUAL_URL = inWebFolder
  ? "../data/generated/visuals"
  : "./data/generated/visuals";

const stateKey = "labyrinth-engine-session-v1";

const $ = (selector) => document.querySelector(selector);

let sectorDocument = null;
let sector = null;
let selectedRoomId = null;
let playerView = false;
let revealedRoomId = null;
let session = null;

async function loadSector() {
  const response = await fetch(SECTOR_URL);
  if (!response.ok) throw new Error(`Cannot load ${SECTOR_URL}`);
  sectorDocument = await response.json();
  sector = sectorDocument.sectors[0];
  initializeSession();
  populateControls();
  renderMap();
  selectRoom(sector.rooms[0].id);
}

function initializeSession() {
  const saved = localStorage.getItem(stateKey);
  if (saved) {
    session = JSON.parse(saved);
    if (session.sector_id !== sector.id) session = null;
  }
  if (!session) {
    session = {
      schema: "labyrinth.session_state.v1",
      sector_id: sector.id,
      party_size: 4,
      current_room_id: null,
      rooms: Object.fromEntries(sector.rooms.map((room) => [
        room.id,
        {
          status: "unvisited",
          rear_door_locked: room.door.back_color === "red",
          parallel_doors_locked: false,
          entered_through: null,
          completion_count: 0,
        },
      ])),
    };
  }
  saveSession();
}

function saveSession() {
  localStorage.setItem(stateKey, JSON.stringify(session));
}

function populateControls() {
  $("#sector-name").textContent = `${sector.id} · ${sector.rooms.length} rooms`;
  const roomSelect = $("#room-select");
  roomSelect.innerHTML = sector.rooms.map((room) =>
    `<option value="${room.id}">${room.id} · ${room.main_type}</option>`
  ).join("");
  roomSelect.addEventListener("change", () => selectRoom(roomSelect.value));
}

function roomById(roomId) {
  return sector.rooms.find((room) => room.id === roomId);
}

function neighbors(roomId) {
  const result = new Set();
  for (const edge of sector.edges) {
    if (edge.from === roomId) result.add(edge.to);
    if (edge.bidirectional && edge.to === roomId) result.add(edge.from);
  }
  return [...result];
}

function layoutRooms() {
  const count = sector.rooms.length;
  const positions = new Map();
  const centerX = 500;
  const centerY = 325;
  const ringLimit = 6;
  for (let index = 0; index < count; index++) {
    if (index === 0) {
      positions.set(sector.rooms[index].id, { x: centerX, y: centerY });
      continue;
    }
    const ringIndex = index - 1;
    const ring = 1 + Math.floor(ringIndex / ringLimit);
    const inRing = ringIndex % ringLimit;
    const ringCount = Math.max(ringLimit, ringLimit * ring);
    const angle = (Math.PI * 2 * inRing) / ringCount - Math.PI / 2;
    const radius = ring * 155;
    positions.set(sector.rooms[index].id, {
      x: centerX + Math.cos(angle) * radius,
      y: centerY + Math.sin(angle) * radius,
    });
  }
  return positions;
}

function renderMap() {
  const svgNamespace = "http://www.w3.org/2000/svg";
  const edgesLayer = $("#edges-layer");
  const roomsLayer = $("#rooms-layer");
  edgesLayer.replaceChildren();
  roomsLayer.replaceChildren();
  const positions = layoutRooms();

  for (const edge of sector.edges) {
    const from = positions.get(edge.from);
    const to = positions.get(edge.to);
    if (!from || !to) continue;
    const line = document.createElementNS(svgNamespace, "line");
    line.setAttribute("x1", from.x);
    line.setAttribute("y1", from.y);
    line.setAttribute("x2", to.x);
    line.setAttribute("y2", to.y);
    line.setAttribute("class", "edge");
    edgesLayer.append(line);
  }

  for (const room of sector.rooms) {
    const position = positions.get(room.id);
    const state = session.rooms[room.id];
    const group = document.createElementNS(svgNamespace, "g");
    group.setAttribute("class", [
      "room-node",
      state.status,
      state.rear_door_locked || state.parallel_doors_locked ? "locked" : "",
      session.current_room_id === room.id ? "current" : "",
    ].filter(Boolean).join(" "));
    group.setAttribute("transform", `translate(${position.x} ${position.y})`);
    group.dataset.roomId = room.id;
    group.innerHTML = `
      <circle r="58"></circle>
      <text class="node-label" y="-5">${playerView && state.status === "unvisited" ? "unknown" : room.main_type}</text>
      <text class="node-sublabel" y="20">${state.status}</text>
    `;
    group.addEventListener("click", () => selectRoom(room.id));
    roomsLayer.append(group);
  }
}

function selectRoom(roomId) {
  selectedRoomId = roomId;
  $("#room-select").value = roomId;
  const room = roomById(roomId);
  const state = session.rooms[roomId];
  $("#detail-title").textContent = room.id;
  $("#map-status").textContent =
    `${room.main_type} · ${room.subtypes.join(", ") || "no subtype"} · ${room.size || "no size"}`;

  const preview = $("#room-preview");
  preview.innerHTML = `<img src="${VISUAL_URL}/${room.id}.svg" alt="${room.main_type} room visual">`;

  const exitLinks = neighbors(roomId);
  $("#room-details").innerHTML = `
    <div><strong>State:</strong> ${state.status}</div>
    <div><strong>Main type:</strong> ${room.main_type}</div>
    <div><strong>Subtype:</strong> ${room.subtypes.join(", ") || "none"}</div>
    <div><strong>Modifiers:</strong> ${room.modifiers.join(", ") || "none"}</div>
    <div><strong>Size:</strong> ${room.size || "none"}</div>
    <div><strong>Door:</strong> ${room.door.back_color} / ${room.door.symbol_brightness}</div>
    <div><strong>Exits:</strong> ${room.exit_count}</div>
    <div><strong>Connected rooms:</strong> ${exitLinks.join(", ") || "none"}</div>
    ${room.option ? `<div class="option-text"><strong>Option:</strong><br>${room.option.normalized_text || room.option.source_text}</div>` : ""}
  `;

  const exitTarget = $("#exit-target");
  exitTarget.innerHTML =
    `<option value="">Choose connected room</option>` +
    exitLinks.map((id) => `<option value="${id}">${id}</option>`).join("");

  renderMap();
}

function enterSelected() {
  const room = roomById(selectedRoomId);
  const state = session.rooms[selectedRoomId];
  session.current_room_id = selectedRoomId;
  if (state.status === "unvisited") state.status = "active";
  if (room.door.back_color === "red") state.rear_door_locked = true;
  if (["combat", "puzzle"].includes(room.main_type)) state.parallel_doors_locked = true;
  saveSession();
  selectRoom(selectedRoomId);
}

function completeSelected() {
  const state = session.rooms[selectedRoomId];
  state.status = "cleared";
  state.completion_count += 1;
  state.rear_door_locked = false;
  state.parallel_doors_locked = false;
  saveSession();
  selectRoom(selectedRoomId);
}

function leaveSameDoor() {
  const room = roomById(selectedRoomId);
  const state = session.rooms[selectedRoomId];
  if (room.door.back_color === "blue") {
    state.status = "reset";
    state.completion_count = 0;
  } else if (room.door.back_color === "green") {
    state.status = "fixed";
  }
  saveSession();
  selectRoom(selectedRoomId);
}

function leaveForward() {
  const target = $("#exit-target").value;
  if (!target) return;
  session.current_room_id = target;
  const targetState = session.rooms[target];
  if (targetState.status === "unvisited") targetState.status = "active";
  saveSession();
  selectRoom(target);
}

$("#enter-room").addEventListener("click", enterSelected);
$("#complete-room").addEventListener("click", completeSelected);
$("#leave-same").addEventListener("click", leaveSameDoor);
$("#leave-forward").addEventListener("click", leaveForward);
$("#reveal-room").addEventListener("click", () => {
  revealedRoomId = selectedRoomId;
  document.body.classList.toggle("room-revealed", true);
  const reveal = $("#player-reveal");
  reveal.hidden = false;
  reveal.innerHTML = `<img src="${VISUAL_URL}/${revealedRoomId}.svg" alt="Revealed room visual">`;
  selectRoom(selectedRoomId);
});
$("#hide-details").addEventListener("click", () => {
  revealedRoomId = null;
  document.body.classList.remove("room-revealed");
  const reveal = $("#player-reveal");
  reveal.hidden = true;
  reveal.replaceChildren();
});
$("#player-view-toggle").addEventListener("click", () => {
  playerView = !playerView;
  document.body.classList.toggle("player-view", playerView);
  $("#player-view-toggle").textContent = playerView ? "DM View" : "Player View";
  renderMap();
});
$("#reset-session").addEventListener("click", () => {
  localStorage.removeItem(stateKey);
  initializeSession();
  renderMap();
  selectRoom(sector.rooms[0].id);
});

loadSector().catch((error) => {
  $("#detail-title").textContent = "Unable to load sector";
  $("#room-details").textContent = error.message;
});
