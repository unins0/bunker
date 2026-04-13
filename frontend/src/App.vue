<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { STAT_ORDER, type StatKey } from "./constants/stats";
import { LOCALE_STORAGE_KEY, locales, type LocaleCode } from "./locales";

const BUNKER_SESSION_KEY = "bunker_ws_session";

type StoredSession = {
  roomCode: string;
  playerId: string;
  playerName: string;
};

function readStoredSession(): StoredSession | null {
  try {
    const raw = localStorage.getItem(BUNKER_SESSION_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as StoredSession;
    if (parsed.roomCode && parsed.playerId && parsed.playerName) {
      return parsed;
    }
  } catch {
    /* ignore */
  }
  return null;
}

function writeStoredSession(session: StoredSession) {
  localStorage.setItem(BUNKER_SESSION_KEY, JSON.stringify(session));
}

function clearStoredSession() {
  localStorage.removeItem(BUNKER_SESSION_KEY);
}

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

type Presence = "online" | "disconnected" | "left" | "kicked";

type ActiveVote = {
  candidates: string[];
  current_index: number;
  eligible_voter_ids: string[];
  votes: Record<string, "yes" | "no">;
};

type PublicPlayer = {
  id: string;
  name: string;
  is_host: boolean;
  presence: Presence;
  is_observer: boolean;
  revealed_stats: StatKey[];
  stats: PlayerStats | null;
};

type GameRoom = {
  room_code: string;
  status: "lobby" | "in_game" | "finished";
  players: PublicPlayer[];
  active_vote: ActiveVote | null;
};

const roomCode = ref("");
const playerName = ref("");
const createdRoomCode = ref("");
const loading = ref(false);
const error = ref("");
const connected = ref(false);
const awaitingReconnect = ref(false);
const intentionalLeave = ref(false);
const currentRoom = ref<GameRoom | null>(null);
const socket = ref<WebSocket | null>(null);
const selfPlayerId = ref("");
const inviteCopied = ref(false);

onMounted(() => {
  const params = new URLSearchParams(window.location.search);
  const fromLink = params.get("room");
  if (fromLink) {
    roomCode.value = fromLink.trim().toUpperCase().slice(0, 5);
  }
});

watch([connected, () => currentRoom.value?.room_code], ([c, code]) => {
  if (c && code) {
    const u = new URL(window.location.href);
    u.searchParams.set("room", code);
    window.history.replaceState({}, "", u.toString());
  }
});

const apiBaseUrl = window.location.origin;
const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const wsUrl = `${wsProtocol}//${window.location.host}/ws`;

function phobiaExplainText(value: string | null | undefined): string | undefined {
  if (!value) {
    return undefined;
  }
  return locales[locale.value].termHints[value];
}

function openPhobiaHelp(cardText: string) {
  const body = phobiaExplainText(cardText);
  if (!body) {
    return;
  }
  helpOpen.value = { title: cardText, body };
}

function closeHelp() {
  helpOpen.value = null;
}

function formatPresence(player: PublicPlayer): string {
  const m = t.value;
  const presence = player.presence ?? "online";
  if (presence === "kicked") {
    return m.presenceKicked;
  }
  if (presence === "left") {
    return m.presenceLeft;
  }
  if (presence === "disconnected") {
    return player.is_observer ? `${m.observerRole} · ${m.presenceDisconnected}` : m.presenceDisconnected;
  }
  return player.is_observer ? m.observerRole : m.presenceOnline;
}

async function copyRoomInviteLink(code: string) {
  const trimmed = code.trim().toUpperCase().slice(0, 5);
  if (!trimmed) {
    return;
  }
  const u = new URL(window.location.href);
  u.searchParams.set("room", trimmed);
  const text = u.toString();
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    } catch {
      error.value = t.value.copyFailed;
      return;
    }
  }
  inviteCopied.value = true;
  window.setTimeout(() => {
    inviteCopied.value = false;
  }, 2000);
}

function kickPlayer(targetId: string) {
  socket.value?.send(JSON.stringify({ action: "kick_player", target_id: targetId }));
}

function startVoteSession() {
  socket.value?.send(JSON.stringify({ action: "start_vote" }));
}

function castVote(vote: "yes" | "no") {
  socket.value?.send(JSON.stringify({ action: "cast_vote", vote }));
}

function voteTargetName(): string {
  const vote = currentRoom.value?.active_vote;
  if (!vote || !vote.candidates || vote.candidates.length === 0) {
    return "";
  }
  const targetId = vote.candidates[vote.current_index];
  return currentRoom.value?.players.find((p) => p.id === targetId)?.name ?? "";
}

function isEligibleVoter(): boolean {
  const vote = currentRoom.value?.active_vote;
  if (!vote || !selfPlayerId.value) {
    return false;
  }
  return vote.eligible_voter_ids.includes(selfPlayerId.value);
}

function myVote(): "yes" | "no" | null {
  const vote = currentRoom.value?.active_vote;
  if (!vote || !selfPlayerId.value) {
    return null;
  }
  return vote.votes[selfPlayerId.value] ?? null;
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

function openWebSocket(code: string, name: string, resumePlayerId?: string) {
  const normalizedCode = code.trim().toUpperCase();
  const trimmedName = name.trim();
  if (!normalizedCode || !trimmedName) {
    error.value = resumePlayerId ? t.value.wsFail : t.value.enterRoom;
    return;
  }
  if (socket.value?.readyState === WebSocket.OPEN) {
    return;
  }

  intentionalLeave.value = false;
  error.value = "";

  const ws = new WebSocket(wsUrl);
  socket.value = ws;

  ws.onopen = () => {
    const msg: Record<string, unknown> = {
      action: "join_room",
      room_code: normalizedCode,
      name: trimmedName,
    };
    if (resumePlayerId) {
      msg.player_id = resumePlayerId;
    }
    ws.send(JSON.stringify(msg));
  };

  ws.onmessage = (event: MessageEvent<string>) => {
    const data = JSON.parse(event.data) as
      | { event: "error"; message: string }
      | { event: "joined"; payload: { player_id: string; room_code: string } }
      | { event: "room_state_update"; payload: GameRoom };

    if (data.event === "error") {
      error.value = data.message;
      if (resumePlayerId) {
        clearStoredSession();
        awaitingReconnect.value = false;
      }
      ws.close();
      return;
    }

    if (data.event === "joined") {
      connected.value = true;
      awaitingReconnect.value = false;
      selfPlayerId.value = data.payload.player_id;
      roomCode.value = normalizedCode;
      playerName.value = trimmedName;
      writeStoredSession({
        roomCode: normalizedCode,
        playerId: data.payload.player_id,
        playerName: trimmedName,
      });
      return;
    }

    if (data.event === "room_state_update") {
      const raw = data.payload;
      currentRoom.value = {
        ...raw,
        active_vote: raw.active_vote ?? null,
        players: raw.players.map(
          (pl): PublicPlayer => ({
            id: pl.id,
            name: pl.name,
            is_host: pl.is_host,
            presence: (pl as { presence?: Presence }).presence ?? "online",
            is_observer: Boolean((pl as { is_observer?: boolean }).is_observer),
            revealed_stats: pl.revealed_stats,
            stats: pl.stats,
          }),
        ),
      };
    }
  };

  ws.onerror = () => {
    error.value = t.value.wsFail;
  };

  ws.onclose = () => {
    const hadSession = selfPlayerId.value !== "";
    socket.value = null;
    connected.value = false;
    selfPlayerId.value = "";
    if (!intentionalLeave.value && hadSession) {
      awaitingReconnect.value = true;
    }
  };
}

function joinByCode() {
  if (!roomCode.value.trim()) {
    error.value = t.value.enterRoom;
    return;
  }
  if (!playerName.value.trim()) {
    error.value = t.value.enterName;
    return;
  }
  openWebSocket(roomCode.value, playerName.value);
}

function reconnectNow() {
  const session = readStoredSession();
  if (session) {
    openWebSocket(session.roomCode, session.playerName, session.playerId);
    return;
  }
  if (roomCode.value.trim() && playerName.value.trim()) {
    openWebSocket(roomCode.value, playerName.value);
    return;
  }
  awaitingReconnect.value = false;
}

function cancelReconnect() {
  intentionalLeave.value = true;
  awaitingReconnect.value = false;
  clearStoredSession();
  currentRoom.value = null;
  error.value = "";
}

function disconnectFromRoom() {
  intentionalLeave.value = true;
  awaitingReconnect.value = false;
  if (socket.value?.readyState === WebSocket.OPEN) {
    socket.value.send(JSON.stringify({ action: "leave_room" }));
    socket.value.close();
  }
  socket.value = null;
  clearStoredSession();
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

function canHostKick(player: PublicPlayer): boolean {
  const me = getMe();
  if (!me?.is_host || player.id === me.id) {
    return false;
  }
  return player.presence === "online";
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
  if (me.is_observer || me.presence !== "online") {
    return false;
  }
  return !isRevealed(me, key);
}

function myStatValue(key: StatKey): string | null {
  const me = getMe();
  if (!me) {
    return null;
  }
  return rawStat(me, key);
}

function showRevealedLabel(key: StatKey): boolean {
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
        <template v-if="awaitingReconnect">
          <p class="mb-2 text-xs uppercase tracking-[0.35em] text-amber-500/90">{{ t.connectionLost }}</p>
          <h2 class="mb-4 text-2xl font-semibold text-zinc-100">{{ t.reconnect }}</h2>
          <p v-if="currentRoom?.room_code" class="mb-4 text-sm text-zinc-400">
            {{ t.room }} <span class="tracking-widest text-zinc-200">{{ currentRoom.room_code }}</span>
          </p>
          <div class="flex max-w-md flex-col gap-2 sm:flex-row">
            <button
              type="button"
              class="rounded border border-emerald-700 bg-emerald-900/30 px-4 py-3 text-sm uppercase tracking-wider text-emerald-200 hover:bg-emerald-900/50"
              @click="reconnectNow"
            >
              {{ t.reconnect }}
            </button>
            <button
              type="button"
              class="rounded border border-zinc-600 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider hover:bg-zinc-700"
              @click="cancelReconnect"
            >
              {{ t.leave }}
            </button>
          </div>
          <p v-if="error" class="mt-4 text-sm text-red-400">{{ error }}</p>
        </template>

        <template v-else-if="!connected">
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

            <div class="flex flex-col gap-2 sm:flex-row sm:items-stretch">
              <input
                v-model="roomCode"
                maxlength="5"
                :placeholder="t.roomCode"
                class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm uppercase tracking-widest outline-none placeholder:text-zinc-600 focus:border-zinc-500"
              />
              <div class="flex gap-2">
                <button
                  type="button"
                  class="rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
                  @click="joinByCode"
                >
                  {{ t.join }}
                </button>
                <button
                  v-if="roomCode.trim()"
                  type="button"
                  class="rounded border border-emerald-800 bg-emerald-950/40 px-4 py-3 text-sm uppercase tracking-wider text-emerald-200/90 transition hover:bg-emerald-950/60"
                  @click="copyRoomInviteLink(roomCode)"
                >
                  {{ inviteCopied ? t.inviteCopied : t.invite }}
                </button>
              </div>
            </div>
          </div>

          <p v-if="createdRoomCode" class="mt-4 max-w-xl text-sm text-emerald-400">
            {{ t.roomCreated }} <span class="font-bold tracking-widest">{{ createdRoomCode }}</span>
          </p>
          <p v-if="error" class="mt-4 max-w-xl text-sm text-red-400">{{ error }}</p>
        </template>

        <template v-else>
          <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">{{ t.lobby }}</p>
          <h2 class="mb-3 text-3xl font-semibold">
            {{ t.room }} <span class="tracking-widest">{{ currentRoom?.room_code }}</span>
          </h2>
          <div class="mb-6 flex max-w-xl flex-wrap items-center gap-2">
            <button
              type="button"
              class="rounded border border-emerald-800 bg-emerald-950/40 px-3 py-2 text-xs uppercase tracking-wider text-emerald-200/90 transition hover:bg-emerald-950/60"
              @click="copyRoomInviteLink(currentRoom?.room_code ?? '')"
            >
              {{ inviteCopied ? t.inviteCopied : t.invite }}
            </button>
            <span class="text-xs text-zinc-500">{{ t.inviteHint }}</span>
          </div>

          <div class="rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
            <p class="mb-4 text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.players }}</p>
            <ul class="space-y-2">
              <li
                v-for="player in currentRoom?.players ?? []"
                :key="player.id"
                class="flex flex-wrap items-center justify-between gap-2 rounded border border-zinc-800 bg-zinc-950/40 px-3 py-2"
              >
                <div class="min-w-0">
                  <span class="block" :class="player.presence === 'kicked' ? 'text-red-500' : 'text-emerald-500'">{{ player.name }}</span>
                  <span class="text-[11px] text-zinc-500">{{ formatPresence(player) }}</span>
                </div>
                <div class="flex flex-wrap items-center gap-2">
                  <button
                    v-if="canHostKick(player)"
                    type="button"
                    class="rounded border border-red-900/70 bg-red-950/30 px-2 py-0.5 text-[11px] uppercase tracking-wide text-red-300/90 hover:bg-red-950/50"
                    @click="kickPlayer(player.id)"
                  >
                    {{ t.kickPlayer }}
                  </button>
                  <span
                    v-if="player.is_host"
                    class="rounded border border-emerald-700 bg-emerald-900/40 px-2 py-0.5 text-xs uppercase tracking-wide text-emerald-300"
                  >
                    {{ t.host }}
                  </span>
                </div>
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
          
          <button
            v-if="currentRoom?.status === 'in_game' && getMe()?.is_host && !currentRoom?.active_vote"
            class="mt-4 max-w-xl rounded border border-amber-800/80 bg-amber-950/40 text-amber-200/90 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-amber-950/60"
            @click="startVoteSession"
          >
            {{ t.startVote }}
          </button>

          <div v-if="currentRoom?.status === 'in_game'" class="mt-6 space-y-6">
            <div v-if="getMe()?.stats" class="max-w-xl space-y-3">
              <p class="text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.myCards }}</p>
              <div
                v-for="key in STAT_ORDER"
                :key="key"
                class="rounded border border-zinc-700 bg-zinc-900 px-3 py-3 text-sm"
              >
                <div class="flex items-start justify-between gap-2">
                  <div class="min-w-0 flex-1">
                    <span class="text-zinc-500">{{ statLabel(key) }}:</span>
                    <span class="ml-1 text-zinc-100">{{ getMe()?.stats?.[key] ?? t.hidden }}</span>
                    <span v-if="showRevealedLabel(key)" class="ml-2 text-xs text-emerald-400">
                      ({{ t.revealedLabel }})
                    </span>
                  </div>
                  <button
                    v-if="key === 'phobia' && phobiaExplainText(myStatValue('phobia'))"
                    type="button"
                    class="shrink-0 rounded border border-zinc-600 px-1.5 text-xs text-zinc-400 hover:bg-zinc-800"
                    :aria-label="t.phobiaHintAria"
                    @click="openPhobiaHelp(myStatValue('phobia')!)"
                  >
                    {{ t.phobiaHintMark }}
                  </button>
                </div>
                <button
                  v-if="canRevealSelf(key)"
                  type="button"
                  class="mt-3 w-full rounded border border-amber-700/80 bg-amber-950/40 px-3 py-2 text-center text-xs font-medium uppercase tracking-wider text-amber-200/95 hover:bg-amber-950/70"
                  @click="revealStat(key)"
                >
                  {{ t.revealToAll }}
                </button>
              </div>
            </div>

            <div
              v-if="currentRoom?.active_vote"
              class="max-w-xl rounded border border-amber-800/80 bg-amber-950/25 p-4 text-sm text-amber-100/95"
            >
              <p class="text-xs uppercase tracking-[0.25em] text-amber-500/90">{{ t.votingBanner }}</p>
              <p class="mt-2 font-medium text-zinc-100">
                {{ t.votingTarget }}: {{ voteTargetName() }}
              </p>
              <div v-if="isEligibleVoter() && !myVote()" class="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  class="rounded border border-emerald-800 bg-emerald-950/50 px-4 py-2 text-xs uppercase tracking-wider text-emerald-200 hover:bg-emerald-950/70"
                  @click="castVote('yes')"
                >
                  {{ t.voteYes }}
                </button>
                <button
                  type="button"
                  class="rounded border border-zinc-600 bg-zinc-800 px-4 py-2 text-xs uppercase tracking-wider hover:bg-zinc-700"
                  @click="castVote('no')"
                >
                  {{ t.voteNo }}
                </button>
              </div>
              <p v-else-if="isEligibleVoter() && myVote()" class="mt-3 text-xs text-zinc-400">
                {{ t.votingYouAreVoter }}: {{ myVote() === "yes" ? t.voteYes : t.voteNo }}
              </p>
              <p v-else class="mt-3 text-xs text-zinc-500">{{ t.votingWait }}</p>
            </div>

            <div class="overflow-x-auto rounded-md border border-zinc-800 bg-zinc-900/40 p-3">
              <p class="mb-3 text-xs uppercase tracking-[0.3em] text-zinc-500">{{ t.tableTitle }}</p>
              <table class="w-full min-w-[720px] border-collapse text-left text-xs">
                <thead>
                  <tr class="border-b border-zinc-700 text-zinc-400">
                    <th class="sticky left-0 bg-zinc-900 px-2 py-2">{{ t.tablePlayer }}</th>
                    <th v-for="key in STAT_ORDER" :key="key" class="whitespace-nowrap px-2 py-2">
                      {{ statLabel(key) }}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="player in currentRoom?.players ?? []"
                    :key="player.id"
                    class="border-b border-zinc-800"
                  >
                    <td class="sticky left-0 max-w-[10rem] bg-zinc-950 px-2 py-2 align-top text-zinc-200">
                      <div class="font-medium leading-snug" :class="player.presence === 'kicked' ? 'text-red-500' : 'text-emerald-500'">{{ player.name }}</div>
                      <div class="mt-0.5 text-[10px] font-normal leading-tight text-zinc-500">
                        {{ formatPresence(player) }}
                      </div>
                      <div v-if="getMe()?.is_host" class="mt-1 flex flex-col gap-1">

                        <button
                          v-if="canHostKick(player)"
                          type="button"
                          class="w-full rounded border border-red-900/60 bg-red-950/25 px-1 py-0.5 text-[10px] uppercase tracking-wide text-red-300/90 hover:bg-red-950/45"
                          @click="kickPlayer(player.id)"
                        >
                          {{ t.kickPlayer }}
                        </button>
                      </div>
                      <div
                      v-if=""
                      >

                      </div>
                    </td>
                    <td v-for="key in STAT_ORDER" :key="key" class="max-w-[11rem] px-2 py-2 align-top text-zinc-300">
                      <div class="flex{
                        flex-direction: column;
                      } items-start gap-1">
                        <span class="min-w-0 flex-1 break-words">{{ cellValue(player, key) }}</span>
                        <button
                          v-if="
                            canRevealSelf(key) &&
                            getMe() == player
                          "

                          type="button"
                          class="shrink-0 rounded border border-amber-600 px-1 text-[10px] text-amber-500 hover:bg-amber-800 hover:text-amber-300"
                          @click="revealStat(key)">
                        {{ t.revealToAll }}
                        </button>

                        <button
                          v-if="
                            key === 'phobia' &&
                            rawStat(player, key) &&
                            phobiaExplainText(rawStat(player, key)!)
                          "
                          type="button"
                          class="shrink-0 rounded border border-zinc-600 px-1 text-[10px] text-zinc-500 hover:bg-zinc-800 hover:text-zinc-300"
                          :aria-label="t.phobiaHintAria"
                          @click="openPhobiaHelp(rawStat(player, key)!)"
                        >
                          {{ t.phobiaHintMark }}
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
