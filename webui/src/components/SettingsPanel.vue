<script setup>
import { computed } from "vue";
import { useStore } from "../store.js";
import Select from "./ui/Select.vue";
import Switch from "./ui/Switch.vue";

const store = useStore();
const fit = computed(() => store.settings.page_size === store.meta.page_size_fit);
const changed = () => store.onSettingsChange();

const pageOptions = computed(() =>
  (store.meta.page_sizes || []).map((ps) => ({ value: ps, label: store.meta.page_size_labels[ps] }))
);
const scaleOptions = computed(() =>
  Object.entries(store.meta.scaling_modes || {}).map(([value, label]) => ({ value, label }))
);
const orientationOptions = computed(() =>
  (store.meta.orientations || []).map((o) => ({ value: o, label: store.meta.orientation_labels[o] }))
);
</script>

<template>
  <div class="group">
    <h3>Output file</h3>
    <div class="row">
      <label class="lbl">Name</label>
      <input class="ctl field" type="text" v-model="store.settings.output_name" @change="changed" />
    </div>
  </div>

  <div class="group">
    <h3>Page settings</h3>
    <div class="row">
      <label class="lbl">Size</label>
      <Select class="ctl" :options="pageOptions" v-model="store.settings.page_size" @change="changed" />
    </div>
    <div class="row">
      <label class="lbl">Orientation</label>
      <Select class="ctl" :options="orientationOptions"
              v-model="store.settings.orientation" @change="store.applyGlobalOrientation()" />
    </div>
    <div class="row">
      <label class="lbl">Margins, mm</label>
      <input class="ctl field" type="number" min="0" max="100" step="1"
             v-model.number="store.settings.margin_mm" @change="changed" />
    </div>
    <div class="row">
      <label class="lbl">Scale</label>
      <Select class="ctl" :options="scaleOptions" :disabled="fit || store.settings.lossless"
              v-model="store.settings.scaling" @change="changed" />
    </div>
  </div>

  <div class="group">
    <h3>Quality</h3>
    <div class="switch-row">
      <Switch v-model="store.settings.lossless" @change="changed">Lossless</Switch>
    </div>
    <div style="margin: 6px 0 2px; color: var(--text-dim)">Quality: {{ store.settings.quality }}%</div>
    <input type="range" min="1" max="100" v-model.number="store.settings.quality"
           :disabled="store.settings.lossless" @input="changed" />
    <div class="row" style="margin-top: 12px">
      <Switch v-model="store.settings.target_size_enabled" :disabled="store.settings.lossless" @change="changed">
        Target size
      </Switch>
      <input type="number" min="0.1" max="500" step="0.5" class="field" style="width: 84px"
             v-model.number="store.settings.target_size_mb"
             :disabled="store.settings.lossless || !store.settings.target_size_enabled" @change="changed" />
      <span style="color: var(--text-dim)">MB</span>
    </div>
    <div class="switch-row">
      <Switch v-model="store.settings.grayscale" @change="changed">Grayscale (reduces file size)</Switch>
    </div>
  </div>

  <div class="group">
    <h3>Metadata</h3>
    <div class="row"><label class="lbl">Author</label>
      <input class="ctl field" type="text" v-model="store.settings.author" @change="changed" /></div>
    <div class="row"><label class="lbl">Title</label>
      <input class="ctl field" type="text" v-model="store.settings.title" @change="changed" /></div>
    <div class="row"><label class="lbl">Keywords</label>
      <input class="ctl field" type="text" v-model="store.settings.keywords" @change="changed" /></div>
  </div>
</template>
