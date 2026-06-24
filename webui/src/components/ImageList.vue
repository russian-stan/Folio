<script setup>
import { onMounted, ref, watch, nextTick } from "vue";
import Sortable from "sortablejs";
import { useStore } from "../store.js";

const store = useStore();
const scroll = ref(null);
let sortable = null;

onMounted(() => {
  sortable = Sortable.create(scroll.value, {
    animation: 150,
    onEnd: () => {
      const ids = Array.from(scroll.value.querySelectorAll("[data-id]")).map(
        (el) => el.dataset.id
      );
      store.reorder(ids);
    },
  });
});

function move(delta) {
  const ids = store.items.map((i) => i.id);
  const idx = ids.indexOf(store.selectedId);
  const ni = idx + delta;
  if (idx < 0 || ni < 0 || ni >= ids.length) return;
  [ids[idx], ids[ni]] = [ids[ni], ids[idx]];
  store.reorder(ids);
}
</script>

<template>
  <div class="list-head">
    <span class="title">Images ({{ store.items.length }})</span>
    <button class="btn-sm" @click="store.sort('name')">By name</button>
    <button class="btn-sm" @click="store.sort('date')">By date</button>
  </div>

  <div class="list-scroll" ref="scroll">
    <div
      v-for="(it, idx) in store.items"
      :key="it.id"
      :data-id="it.id"
      class="item"
      :class="{ sel: it.id === store.selectedId }"
      @click="store.select(it.id)"
    >
      <img :src="it.thumb" alt="" />
      <div class="name">
        {{ idx + 1 }}. {{ it.name }}
      </div>
    </div>
    <div v-if="!store.items.length" class="preview-empty" style="padding: 30px; text-align: center">
      Drop images here<br />or click «Load»
    </div>
  </div>

  <div class="list-actions">
    <button class="icon" title="Rotate CCW" :disabled="!store.items.length" @click="store.rotate(store.selectedId, false)">↺</button>
    <button class="icon" title="Rotate CW" :disabled="!store.items.length" @click="store.rotate(store.selectedId, true)">↻</button>
    <button class="icon" title="Toggle orientation" :disabled="!store.items.length" @click="store.toggleOrientation(store.selectedId)">⇆</button>
    <button class="icon" title="Move up" :disabled="!store.items.length" @click="move(-1)">↑</button>
    <button class="icon" title="Move down" :disabled="!store.items.length" @click="move(1)">↓</button>
    <button class="icon" title="Remove" :disabled="!store.items.length" @click="store.removeSelected()">✕</button>
  </div>
</template>
