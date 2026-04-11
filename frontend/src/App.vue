<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { STAT_ORDER, type StatKey } from "./constants/stats";
import { LOCALE_STORAGE_KEY, locales, type LocaleCode } from "./locales";

function readLocale(): LocaleCode {
  const raw = localStorage.getItem(LOCALE_STORAGE_KEY);
  return raw === "en" ? "en" : "ru";
}

const locale = ref<LocaleCode>(readLocale());
watch(locale, (value) => {
  localStorage.setItem(LOCALE_STORAGE_KEY, value);
});

const t = computed(() => locales[locale.value]);

const helpOpen = ref<{ title: string; body: string } | null>(null);

type PlayerStats = Record<StatKey, string | null>;

type PublicPlayer = {
  id: string;
  name: string;
  is_host: boolean;
  revealed_stats: StatKey[];
  stats: PlayerStats | null;
};

type GameRoom = {
  room_code: string;
  status: "lobby" | "in_game" | "finished";
  players: PublicPlayer[];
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

const apiBaseUrl = window.location.origin;
const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const wsUrl = `${wsProtocol}//${window.location.host}/ws`;

function openStatHelp(key: StatKey) {
  const messages = locales[locale.value];
  helpOpen.value = {
    title: messages.stats[key],
    body: messages.statHints[key],
  };
}

function termHintBody(value: string): string | undefined {
  return locales[locale.value].termHints[value];
}

function openTermHelp(value: string) {
  const body = termHintBody(value);
  if (!body) {
    return;
  }
  helpOpen.value = { title: value, body };
}

function closeHelp() {
  helpOpen.value = null;
}

async function createRoom() {
  loading.value = true;
  error.value = "";
  createdRoomCode.value = "";
  try {
    const response = await fetch(`${apiBaseUrl}/api/create_room`, {
      method: "POST",
    });
    if (!response.ok) {
      error.value = t.value.createFail;
      return;
    }
    const data = (await response.json()) as { room_code: string };
    createdRoomCode.value = data.room_code;
    roomCode.value = data.room_code;
  } catch {
    error.value = t.value.serverDown;
  } finally {
    loading.value = false;
  }
}

function joinByCode() {
  const normalizedCode = roomCode.value.trim().toUpperCase();
  if (!normalizedCode) {
    error.value = t.value.enterRoom;
    return;
  }
  if (!playerName.value.trim()) {
    error.value = t.value.enterName;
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
    error.value = t.value.wsFail;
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

function revealStat(statName: StatKey) {
  socket.value?.send(
    JSON.stringify({
      action: "reveal_stat",
      stat_name: statName,
    }),
  );
}

function getMe() {
  return currentRoom.value?.players.find((player) => player.id === selfPlayerId.value) ?? null;
}

function statLabel(key: StatKey): string {
  return t.value.stats[key] ?? key;
}

function rawStat(player: PublicPlayer, key: StatKey): string | null {
  const stats = player.stats;
  if (!stats) {
    return null;
  }
  const value = stats[key];
  if (value === null || value === undefined) {
    return null;
  }
  return value;
}

function cellValue(player: PublicPlayer, key: StatKey): string {
  const raw = rawStat(player, key);
  if (raw === null) {
    return t.value.hidden;
  }
  return raw;
}

function isRevealed(player: PublicPlayer, key: StatKey): boolean {
  return player.revealed_stats.includes(key);
}

function canRevealSelf(key: StatKey): boolean {
  const me = getMe();
  if (!me?.stats || currentRoom.value?.status !== "in_game") {
    return false;
  }
  return !isRevealed(me, key);
}

function showRevealedBadge(key: StatKey): boolean {
  const me = getMe();
  return me !== null && isRevealed(me, key);
}
</script>

<template>
  <div>
    <div
      class="fixed right-3 top-3 z-40 flex items-center gap-2 rounded border border-zinc-700 bg-zinc-900/90 px-2 py-1.5 text-xs font-mono text-zinc-200 backdrop-blur sm:right-4 sm:top-4"
      role="group"
      :aria-label="t.langLabel"
    >
      <span class="hidden text-zinc-500 sm:inline">{{ t.langLabel }}</span>
      <button
        type="button"
        class="rounded border px-2 py-0.5 transition"
        :class="locale === 'ru' ? 'border-emerald-600 bg-emerald-900/40' : 'border-zinc-600 hover:bg-zinc-800'"
        @click="locale = 'ru'"
      >
        {{ t.langRu }}
      </button>
      <button
        type="button"
        class="rounded border px-2 py-0.5 transition"
        :class="locale === 'en' ? 'border-emerald-600 bg-emerald-900/40' : 'border-zinc-600 hover:bg-zinc-800'"
        @click="locale = 'en'"
      >
        {{ t.langEn }}
      </button>
    </div>

    <div
      v-if="helpOpen"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 font-mono"
      role="dialog"
      aria-modal="true"
      @click.self="closeHelp"
    >
      <div
        class="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded border border-zinc-600 bg-zinc-900 p-5 text-sm text-zinc-100 shadow-xl"
      >
        <p class="mb-1 text-xs uppercase tracking-widest text-zinc-500">{{ t.helpModalTitle }}</p>
        <h3 class="mb-3 text-lg font-semibold text-zinc-50">{{ helpOpen.title }}</h3>
        <p class="whitespace-pre-wrap text-zinc-300">{{ helpOpen.body }}</p>
        <button
          type="button"
          class="mt-5 w-full rounded border border-zinc-600 bg-zinc-800 py-2 text-sm uppercase tracking-wider hover:bg-zinc-700"
          @click="closeHelp"
        >
          {{ t.closeHelp }}
        </button>
      </div>
    </div>

    <main class="min-h-screen bg-zinc-950 text-zinc-100 font-mono">
      <section class="mx-auto flex min-h-screen w-full max-w-6xl flex-col justify-center px-4 py-8 pt-16 sm:px-6 sm:pt-8">
        <template v-if="!connected">
          <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">{{ t.tagline }}</p>
          <h1 class="mb-8 text-4xl font-semibold tracking-tight text-zinc-100">{{ t.title }}</h1>

          <div class="max-w-xl space-y-3 rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
            <button
              class="w-full rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-left text-sm uppercase tracking-wider transition hover:bg-zinc-700 disabled:opacity-60"
              :disabled="loading"
              @click="createRoom"
            >
              {{ loading ? t.creating : t.createGame }}
            </button>

            <input
              v-model="playerName"
              maxlength="32"
              :placeholder="t.yourName"
              class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm tracking-wide outline-none placeholder:text-zinc-600 focus:border-zinc-500"
            />

            <div class="flex gap-2">
              <input
                v-model="roomCode"
                maxlength="5"
                :placeholder="t.roomCode"
                class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm uppercase tracking-widest outline-none placeholder:text-zinc-600 focus:border-zinc-500"
              />
              <button
                class="rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
                @click="joinByCode"
              >
                {{ t.join }}
              </button>
            </div>
          </div>

          <p v-if="createdRoomCode" class="mt-4 max-w-xl text-sm text-emerald-400">
            {{ t.roomCreated }} <span class="font-bold tracking-widest">{{ createdRoomCode }}</span>
          </p>
          <p v-if="error" class="mt-4 max-w-xl text-sm text-red-400">{{ error }}</p>
        </template>

        <template v-else>
          <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">{{ t.lobby }}</p>
          <h2 class="mb-6 text-3xl font-semibold">
            {{ t.room }} <span class="tracking-widest">{{ currentRoom?.room_code }}</span>
          </h2>

          <div class="rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
            <p class="mb-4 text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.players }}</p>
            <ul class="space-y-2">
              <li
                v-for="player in currentRoom?.players ?? []"
                :key="player.id"
                class="flex items-center justify-between rounded border border-zinc-800 bg-zinc-950/40 px-3 py-2"
              >
                <span>{{ player.name }}</span>
                <span
                  v-if="player.is_host"
                  class="rounded border border-emerald-700 bg-emerald-900/40 px-2 py-0.5 text-xs uppercase tracking-wide text-emerald-300"
                >
                  {{ t.host }}
                </span>
              </li>
            </ul>
          </div>

          <button
            v-if="currentRoom?.status === 'lobby' && getMe()?.is_host"
            class="mt-4 max-w-xl rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
            @click="startGame"
          >
            {{ t.startGame }}
          </button>

          <div v-if="currentRoom?.status === 'in_game'" class="mt-6 space-y-6">
            <div v-if="getMe()?.stats" class="max-w-xl space-y-2">
              <p class="text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.myCards }}</p>
              <div
                v-for="key in STAT_ORDER"
                :key="key"
                class="flex items-start gap-2 rounded border border-zinc-700 bg-zinc-900 px-3 py-3 text-left text-sm"
              >
                <button
                  type="button"
                  class="mt-0.5 shrink-0 rounded border border-zinc-600 px-1.5 text-xs text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
                  :aria-label="t.hintButtonAria"
                  @click="openStatHelp(key)"
                >
                  {{ t.hintButton }}
                </button>
                <button
                  type="button"
                  class="min-w-0 flex-1 text-left transition hover:bg-zinc-800/50 disabled:cursor-default disabled:opacity-70"
                  :disabled="!canRevealSelf(key)"
                  @click="revealStat(key)"
                >
                  <span class="text-zinc-500">{{ statLabel(key) }}:</span>
                  {{ getMe()?.stats?.[key] ?? t.hidden }}
                  <span v-if="showRevealedBadge(key)" class="ml-2 text-xs text-emerald-400">({{ t.revealedToAll }})</span>
                </button>
              </div>
            </div>

            <div class="overflow-x-auto rounded-md border border-zinc-800 bg-zinc-900/40 p-3">
              <p class="mb-3 text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.tableTitle }}</p>
              <table class="w-full min-w-[720px] border-collapse text-left text-xs">
                <thead>
                  <tr class="border-b border-zinc-700 text-zinc-400">
                    <th class="sticky left-0 bg-zinc-900 px-2 py-2">{{ t.tablePlayer }}</th>
                    <th v-for="key in STAT_ORDER" :key="key" class="px-2 py-2">
                      <div class="flex items-center gap-1 whitespace-nowrap">
                        <span>{{ statLabel(key) }}</span>
                        <button
                          type="button"
                          class="rounded border border-zinc-600 px-1 text-[10px] leading-none text-zinc-500 hover:bg-zinc-800 hover:text-zinc-300"
                          :aria-label="t.hintButtonAria"
                          @click="openStatHelp(key)"
                        >
                          {{ t.hintButton }}
                        </button>
                      </div>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="player in currentRoom?.players ?? []"
                    :key="player.id"
                    class="border-b border-zinc-800"
                  >
                    <td class="sticky left-0 bg-zinc-950 px-2 py-2 font-medium text-zinc-200">
                      {{ player.name }}
                    </td>
                    <td v-for="key in STAT_ORDER" :key="key" class="max-w-[11rem] px-2 py-2 align-top text-zinc-300">
                      <div class="flex items-start gap-1">
                        <span class="min-w-0 flex-1 break-words">{{ cellValue(player, key) }}</span>
                        <button
                          v-if="rawStat(player, key) && termHintBody(rawStat(player, key)!)"
                          type="button"
                          class="shrink-0 rounded border border-zinc-600 px-1 text-[10px] text-zinc-500 hover:bg-zinc-800 hover:text-zinc-300"
                          :aria-label="t.hintButtonAria"
                          @click="openTermHelp(rawStat(player, key)!)"
                        >
                          {{ t.hintButton }}
                        </button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <button
            class="mt-4 max-w-xl rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
            @click="disconnectFromRoom"
          >
            {{ t.leave }}
          </button>
        </template>
      </section>
    </main>
  </div>
</template>
