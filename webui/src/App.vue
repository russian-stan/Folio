<script setup>
import { onMounted, ref } from "vue";
import { useStore } from "./store.js";
import Toolbar from "./components/Toolbar.vue";
import ImageList from "./components/ImageList.vue";
import PreviewPane from "./components/PreviewPane.vue";
import SettingsPanel from "./components/SettingsPanel.vue";
import StatusBar from "./components/StatusBar.vue";

const store = useStore();
const dragOver = ref(false);

onMounted(() => store.init());

function onDragOver(e) {
  if (e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files")) {
    e.preventDefault();
    dragOver.value = true;
  }
}
function onDragLeave(e) {
  if (e.relatedTarget === null) dragOver.value = false;
}
async function onDrop(e) {
  e.preventDefault();
  dragOver.value = false;
  const files = Array.from(e.dataTransfer.files || []);
  if (!files.length) return;
  const payload = await Promise.all(
    files.map(
      (f) =>
        new Promise((resolve) => {
          const r = new FileReader();
          r.onload = () => resolve({ name: f.name, data: r.result });
          r.onerror = () => resolve(null);
          r.readAsDataURL(f);
        })
    )
  );
  store.addDropped(payload.filter(Boolean));
}
</script>

<template>
  <div
    :class="{ 'dropzone-over': dragOver }"
    style="display: flex; flex-direction: column; height: 100%"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
  >
    <Toolbar />
    <div class="main">
      <div class="pane list"><ImageList /></div>
      <div class="pane preview"><PreviewPane /></div>
      <div class="pane settings"><SettingsPanel /></div>
    </div>
    <StatusBar />
  </div>
</template>
