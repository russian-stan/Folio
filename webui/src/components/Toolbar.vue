<script setup>
import { computed } from "vue";
import { useStore } from "../store.js";
import Select from "./ui/Select.vue";

const store = useStore();
const themeOptions = computed(() =>
  (store.meta.appearance_modes || []).map((m) => ({ value: m, label: m }))
);
</script>

<template>
  <div class="toolbar">
    <button @click="store.loadImages()">📂 Load</button>
    <button @click="store.clear()">🗑 Clear</button>
    <span class="spacer"></span>
    <label class="lbl" style="color: var(--text-dim)">Theme</label>
    <Select
      style="width: 130px"
      :options="themeOptions"
      :modelValue="store.theme"
      @update:modelValue="store.setTheme"
    />
  </div>
</template>
