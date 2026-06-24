<script setup>
import { useStore } from "../store.js";
const store = useStore();
</script>

<template>
  <div class="statusbar">
    <div class="status-col">
      <div class="status-text">{{ store.status }}</div>
      <progress v-if="store.busy" :value="store.progress" max="100"></progress>
    </div>
    <button v-if="store.busy" @click="store.cancel()">Cancel</button>
    <button class="primary" :disabled="!store.items.length || store.busy" @click="store.convert()">
      Export PDF
    </button>
  </div>
</template>
