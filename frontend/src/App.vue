<script setup lang="ts">
import { ref } from "vue";

const roomCode = ref("");
const createdRoomCode = ref("");
const loading = ref(false);
const error = ref("");

async function createRoom() {
  loading.value = true;
  error.value = "";
  createdRoomCode.value = "";
  try {
    const response = await fetch("http://localhost:8000/api/create_room", {
      method: "POST",
    });
    if (!response.ok) {
      throw new Error("Не удалось создать комнату");
    }
    const data = (await response.json()) as { room_code: string };
    createdRoomCode.value = data.room_code;
  } catch {
    error.value = "Сервер недоступен. Проверь backend контейнер.";
  } finally {
    loading.value = false;
  }
}

function joinByCode() {
  if (!roomCode.value.trim()) {
    error.value = "Введите код комнаты";
    return;
  }
  error.value = "";
  alert(`Дальше здесь будет вход в лобби: ${roomCode.value.toUpperCase()}`);
}
</script>

<template>
  <main class="min-h-screen bg-zinc-950 text-zinc-100 font-mono">
    <section class="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-6">
      <p class="mb-2 text-xs uppercase tracking-[0.35em] text-zinc-500">Bunker / Web Edition</p>
      <h1 class="mb-8 text-4xl font-semibold tracking-tight text-zinc-100">УБЕЖИЩЕ 01</h1>

      <div class="space-y-3 rounded-md border border-zinc-800 bg-zinc-900/60 p-5">
        <button
          class="w-full rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-left text-sm uppercase tracking-wider transition hover:bg-zinc-700 disabled:opacity-60"
          :disabled="loading"
          @click="createRoom"
        >
          {{ loading ? "Создание..." : "Создать игру" }}
        </button>

        <div class="flex gap-2">
          <input
            v-model="roomCode"
            maxlength="5"
            placeholder="КОД КОМНАТЫ"
            class="w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-3 text-sm uppercase tracking-widest outline-none placeholder:text-zinc-600 focus:border-zinc-500"
          />
          <button
            class="rounded border border-zinc-700 bg-zinc-800 px-4 py-3 text-sm uppercase tracking-wider transition hover:bg-zinc-700"
            @click="joinByCode"
          >
            Войти
          </button>
        </div>
      </div>

      <p v-if="createdRoomCode" class="mt-4 text-sm text-emerald-400">
        Комната создана: <span class="font-bold tracking-widest">{{ createdRoomCode }}</span>
      </p>
      <p v-if="error" class="mt-4 text-sm text-red-400">{{ error }}</p>
    </section>
  </main>
</template>
