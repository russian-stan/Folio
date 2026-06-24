import { defineStore } from "pinia";
import { api } from "./api.js";

let previewTimer = null;
let persistTimer = null;
let pollTimer = null;

// Defaults are set synchronously so the UI never shows empty values before init() completes.
const DEFAULT_SETTINGS = {
  output_name: "output.pdf",
  output_dir: "",
  lossless: false,
  quality: 90,
  page_size: "fit",
  orientation: "portrait",
  margin_mm: 0,
  scaling: "contain",
  grayscale: false,
  dpi: 300,
  target_size_enabled: false,
  target_size_mb: 5.0,
  author: "",
  title: "",
  keywords: "",
};

export const useStore = defineStore("main", {
  state: () => ({
    meta: { page_sizes: [], page_size_labels: {}, scaling_modes: {}, appearance_modes: [] },
    items: [],
    selectedId: null,
    settings: { ...DEFAULT_SETTINGS },
    theme: "Dark",
    status: "",
    progress: 0,
    busy: false,
    previewUrl: "",
  }),

  getters: {
    selected: (s) => s.items.find((i) => i.id === s.selectedId) || null,
  },

  actions: {
    async init() {
      this.meta = await api.meta();
      this.settings = { ...DEFAULT_SETTINGS, ...(this.meta.defaults || {}) };
      this.theme = this.meta.default_appearance || "Dark";

      const st = await api.startup();
      if (st.settings) this.settings = { ...this.settings, ...st.settings };
      if (st.theme) this.theme = st.theme;
      this.items = st.items || [];
      this.applyTheme();
      this.refreshPreview();
    },

    _setItems(list) {
      this.items = list;
      if (!this.items.find((i) => i.id === this.selectedId)) {
        this.selectedId = this.items.length ? this.items[0].id : null;
      }
      this.refreshPreview();
      this.persist();
    },

    async loadImages() {
      this._setItems(await api.pickImages(this.settings.orientation));
    },
    async addDropped(files) {
      this._setItems(await api.addDropped(files, this.settings.orientation));
    },
    async applyGlobalOrientation() {
      this._setItems(await api.setOrientationAll(this.settings.orientation));
    },
    async clear() {
      this.selectedId = null;
      this._setItems(await api.clear());
      this.status = "";
    },
    async removeSelected() {
      if (this.selectedId) this._setItems(await api.remove([this.selectedId]));
    },
    async sort(by) {
      this._setItems(await api.sort(by));
    },
    async reorder(ids) {
      this._setItems(await api.reorder(ids));
    },
    async rotate(id, cw) {
      if (!id) return;
      const dto = await api.rotate(id, cw);
      if (dto) this._replace(dto);
    },
    async toggleOrientation(id) {
      if (!id) return;
      const dto = await api.toggleOrientation(id);
      if (dto) this._replace(dto);
    },
    _replace(dto) {
      const i = this.items.findIndex((x) => x.id === dto.id);
      if (i >= 0) this.items[i] = dto;
      if (this.selectedId === dto.id) this.refreshPreview();
      this.persist();
    },

    select(id) {
      this.selectedId = id;
      this.refreshPreview();
    },

    refreshPreview() {
      clearTimeout(previewTimer);
      previewTimer = setTimeout(async () => {
        if (!this.selectedId) {
          this.previewUrl = "";
          return;
        }
        this.previewUrl = await api.preview(this.selectedId, this.settings);
      }, 150);
    },

    onSettingsChange() {
      this.refreshPreview();
      this.persist();
    },

    setTheme(mode) {
      this.theme = mode;
      this.applyTheme();
      this.persist();
    },
    applyTheme() {
      let mode = this.theme;
      if (mode === "System") {
        mode = window.matchMedia("(prefers-color-scheme: dark)").matches ? "Dark" : "Light";
      }
      document.documentElement.setAttribute("data-theme", mode.toLowerCase());
    },

    persist() {
      clearTimeout(persistTimer);
      persistTimer = setTimeout(() => api.persist(this.settings, this.theme), 300);
    },

    async convert() {
      if (!this.items.length) return;
      this.busy = true;
      this.progress = 0;
      this.status = "Preparing…";
      const res = await api.convert(this.settings);
      if (res.status === "started") {
        this.status = "Processing… 0%";
        this._startPolling();
      } else {
        this.busy = false;
        // "Done" is shown only after a real export (the "done" poll branch),
        // so when the save dialog is cancelled we just clear the status.
        this.status = res.status === "empty" ? "No images" : "";
      }
    },
    _startPolling() {
      clearInterval(pollTimer);
      pollTimer = setInterval(async () => {
        const j = await api.poll();
        if (j.state === "running") {
          this.progress = j.pct || 0;
          this.status = `Processing… ${j.pct || 0}%`;
          return;
        }
        clearInterval(pollTimer);
        this.busy = false;
        if (j.state === "done") {
          this.progress = 100;
          this.status = `Done: ${j.name} (${j.size_mb} MB)`;
        } else if (j.state === "cancelled") {
          this.progress = 0;
          this.status = "Cancelled";
        } else if (j.state === "error") {
          this.progress = 0;
          this.status = "Error: " + j.message;
        }
      }, 200);
    },
    async cancel() {
      await api.cancel();
      this.status = "Cancelling…";
    },
  },
});
