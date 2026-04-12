<script setup lang="ts">
import { ref } from "vue";

type PublicPlayer = {
  id: string;
  name: string;
  is_host: boolean;
  is_kicked: boolean;
  revealed_stats: Array<"profession" | "phobia" | "item" | "health">;
  stats: {
    profession: string | null;
    phobia: string | null;
    item: string | null;
    health: string | null;
  } | null;
};

type GameRoom = {
  room_code: string;
  status: "lobby" | "in_game" | "finished";
  players: PublicPlayer[];
  votes: Record<string, Record<string, string>>;
};

const roomCode = ref("");
const playerName = ref("");
const createdRoomCode = ref("");
const loading = ref(false);
const error = ref("");
const connected = ref(false);
const currentRoom = ref<GameRoom | null>(null);
const socket = ref<WebSocket | null>(null);
const selfPlayerId = ref("");

const pageProtocol = window.location.protocol;
const pageHostname = window.location.hostname;
const apiBaseUrl = `${pageProtocol}//${pageHostname}`;
const wsProtocol = pageProtocol === "https:" ? "wss:" : "ws:";
const wsUrl = `${wsProtocol}//${pageHostname}/ws`;

async function createRoom() {
  loading.value = true;
  error.value = "";
  createdRoomCode.value = "";
  try {
    const response = await fetch(`${apiBaseUrl}/api/create_room`, {
      method: "POST",
    });
    if (!response.ok) {
      throw new Error("Failed to create room");
    }
    const data = (await response.json()) as { room_code: string };
    createdRoomCode.value = data.room_code;
    roomCode.value = data.room_code;
  } catch {
    error.value = "Server is unavailable. Check the backend container.";
  } finally {
    loading.value = false;
  }
}

function joinByCode() {
  const normalizedCode = roomCode.value.trim().toUpperCase();
  if (!normalizedCode) {
    error.value = "Enter room code";
    return;
  }
  if (!playerName.value.trim()) {
    error.value = "Enter player name";
    return;
  }
  if (socket.value?.readyState === WebSocket.OPEN) {
    return;
  }

  roomCode.value = normalizedCode;
  error.value = "";

  const ws = new WebSocket(wsUrl);
  socket.value = ws;

  ws.onopen = () => {
    ws.send(
      JSON.stringify({
        action: "join_room",
        room_code: normalizedCode,
        name: playerName.value.trim(),
      }),
    );
  };

  ws.onmessage = (event: MessageEvent<string>) => {
    const data = JSON.parse(event.data) as
      | { event: "error"; message: string }
      | { event: "joined"; payload: { player_id: string; room_code: string } }
      | { event: "room_state_update"; payload: GameRoom };

    if (data.event === "error") {
      error.value = data.message;
      ws.close();
      return;
    }

    if (data.event === "joined") {
      connected.value = true;
      selfPlayerId.value = data.payload.player_id;
      return;
    }

    if (data.event === "room_state_update") {
      currentRoom.value = data.payload;
    }
  };

  ws.onerror = () => {
    error.value = "Failed to connect to WebSocket";
  };

  ws.onclose = () => {
    connected.value = false;
    socket.value = null;
  };
}

function disconnectFromRoom() {
  socket.value?.close();
  currentRoom.value = null;
  connected.value = false;
  selfPlayerId.value = "";
}

function startGame() {
  socket.value?.send(JSON.stringify({ action: "start_game" }));
}

function revealStat(statName: "profession" | "phobia" | "item" | "health") {
  socket.value?.send(
    JSON.stringify({
      action: "reveal_stat",
      stat_name: statName,
    }),
  );
}

function voteOpponent(targetId: string, vote: "for" | "against") {
  socket.value?.send(
    JSON.stringify({
      action: "vote",
      target_id: targetId,
      vote: vote,
    })
  );
}

function getMe() {
  return currentRoom.value?.players.find((player) => player.id === selfPlayerId.value) ?? null;
}
</script>

<template>
  <main class="min-h-screen bg-zinc-950 text-zinc-100 font-mono">
    <section class="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-6">
      <template v-if="!connected">
        <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">Bunker / Web Edition</p>
        <h1 class="mb-8 text-4xl font-semibold tracking-tight text-zinc-100">SHELTER 01</h1>

        <div class="space-y-3 rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
          <button
            class="w-full rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-left text-sm uppercase tracking-wider transition hover:bg-zinc-700 disabled:opacity-60"
            :disabled="loading"
            @click="createRoom"
          >
            {{ loading ? "Creating..." : "Create Game" }}
          </button>

          <input
            v-model="playerName"
            maxlength="32"
            placeholder="YOUR NAME"
            class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm tracking-wide outline-none placeholder:text-zinc-600 focus:border-zinc-500"
          />

          <div class="flex gap-2">
            <input
              v-model="roomCode"
              maxlength="5"
              placeholder="ROOM CODE"
              class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm uppercase tracking-widest outline-none placeholder:text-zinc-600 focus:border-zinc-500"
            />
            <button
              class="rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
              @click="joinByCode"
            >
              Join
            </button>
          </div>
        </div>

        <p v-if="createdRoomCode" class="mt-4 text-sm text-emerald-400">
          Room created: <span class="font-bold tracking-widest">{{ createdRoomCode }}</span>
        </p>
        <p v-if="error" class="mt-4 text-sm text-red-400">{{ error }}</p>
      </template>

      <template v-else>
        <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">Lobby</p>
        <h2 class="mb-6 text-3xl font-semibold">
          Room <span class="tracking-widest">{{ currentRoom?.room_code }}</span>
        </h2>

        <div class="rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
          <p class="mb-4 text-xs uppercase tracking-[0.3em] text-zinc-500">Players</p>
          <ul class="space-y-2">
            <li
              v-for="player in currentRoom?.players ?? []"
              :key="player.id"
              class="flex items-center justify-between rounded border border-zinc-800 bg-zinc-950/40 px-3 py-2"
            >
              <span>
                <span v-if="player.is_kicked" class="text-red-500 line-through mr-2">Eliminated</span>
                {{ player.name }}
              </span>
              <span
                v-if="player.is_host"
                class="rounded border border-emerald-700 bg-emerald-900/40 px-2 py-0.5 text-xs uppercase tracking-wide text-emerald-300"
              >
                Host
              </span>
            </li>
          </ul>
        </div>

        <button
          v-if="currentRoom?.status === 'lobby' && getMe()?.is_host"
          class="mt-4 w-full rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
          @click="startGame"
        >
          Start Game
        </button>

        <div v-if="currentRoom?.status === 'in_game'" class="mt-4">
          <!-- Reveal Table -->
          <div class="mb-4 overflow-x-auto rounded-md border border-zinc-800 bg-zinc-900/60 p-4">
            <h3 class="mb-4 text-xs uppercase tracking-[0.3em] text-zinc-500">Reveal Table</h3>
            <table class="w-full text-left text-sm">
              <thead>
                <tr class="border-b border-zinc-800/50 text-zinc-400">
                  <th class="pb-2 font-normal">Player</th>
                  <th class="pb-2 font-normal">Profession</th>
                  <th class="pb-2 font-normal">Phobia</th>
                  <th class="pb-2 font-normal">Item</th>
                  <th class="pb-2 font-normal">Health</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-zinc-800/50">
                <tr v-for="player in currentRoom?.players" :key="player.id" :class="{ 'opacity-50 line-through text-red-400': player.is_kicked }">
                  <td class="py-2">{{ player.name }}</td>
                  <td class="py-2">{{ player.stats?.profession ?? "-" }}</td>
                  <td class="py-2">{{ player.stats?.phobia ?? "-" }}</td>
                  <td class="py-2">{{ player.stats?.item ?? "-" }}</td>
                  <td class="py-2">{{ player.stats?.health ?? "-" }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- My Stats Controls -->
          <div v-if="getMe()?.stats && !getMe()?.is_kicked" class="grid grid-cols-1 gap-2 mb-4">
            <button
              class="rounded border border-zinc-700 bg-zinc-900 px-4 py-3 text-left text-sm transition hover:bg-zinc-800"
              @click="revealStat('profession')"
            >
              Profession: {{ getMe()?.stats?.profession ?? "-" }}
            </button>
            <button
              class="rounded border border-zinc-700 bg-zinc-900 px-4 py-3 text-left text-sm transition hover:bg-zinc-800"
              @click="revealStat('phobia')"
            >
              Phobia: {{ getMe()?.stats?.phobia ?? "-" }}
            </button>
            <button
              class="rounded border border-zinc-700 bg-zinc-900 px-4 py-3 text-left text-sm transition hover:bg-zinc-800"
              @click="revealStat('item')"
            >
              Item: {{ getMe()?.stats?.item ?? "-" }}
            </button>
            <button
              class="rounded border border-zinc-700 bg-zinc-900 px-4 py-3 text-left text-sm transition hover:bg-zinc-800"
              @click="revealStat('health')"
            >
              Health: {{ getMe()?.stats?.health ?? "-" }}
            </button>
          </div>

          <!-- Voting Area -->
          <div v-if="getMe() && !getMe()?.is_kicked" class="rounded-md border border-zinc-800 bg-zinc-900/60 p-4 mt-4">
            <h3 class="mb-4 text-xs uppercase tracking-[0.3em] text-zinc-500">Voting</h3>
            <div
              v-for="opponent in currentRoom?.players.filter(p => !p.is_kicked && p.id !== selfPlayerId)"
              :key="opponent.id"
              class="flex items-center justify-between border-b border-zinc-800/50 py-2 last:border-0"
            >
              <span class="text-sm">{{ opponent.name }}</span>
              <div class="flex gap-2">
                <button
                  :class="currentRoom?.votes?.[selfPlayerId]?.[opponent.id] === 'for' ? 'bg-emerald-900/50 border-emerald-700 text-emerald-400' : 'bg-zinc-950/40 border-zinc-800 text-zinc-400'"
                  class="rounded border px-3 py-1 text-xs uppercase tracking-wider transition hover:bg-zinc-800"
                  @click="voteOpponent(opponent.id, 'for')"
                >
                  За
                </button>
                <button
                  :class="currentRoom?.votes?.[selfPlayerId]?.[opponent.id] === 'against' ? 'bg-red-900/50 border-red-700 text-red-400' : 'bg-zinc-950/40 border-zinc-800 text-zinc-400'"
                  class="rounded border px-3 py-1 text-xs uppercase tracking-wider transition hover:bg-zinc-800"
                  @click="voteOpponent(opponent.id, 'against')"
                >
                  Против
                </button>
              </div>
            </div>
          </div>
        </div>

        <button
          class="mt-4 rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
          @click="disconnectFromRoom"
        >
          Leave
        </button>
      </template>
    </section>
  </main>
</template>
