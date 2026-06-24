<script setup>
import { useStore } from "../store.js";
const store = useStore();
</script>

<template>
  <div class="group" style="border-bottom: 1px solid var(--border)">
    <strong>Page preview</strong>
  </div>
  <div class="preview-wrap">
    <img v-if="store.previewUrl" :src="store.previewUrl" alt="preview" />
    <div v-else class="preview-empty">Select an image to preview</div>
  </div>
</template>
