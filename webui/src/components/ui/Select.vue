<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from "vue";

// The component has two roots (button + Teleport) → fallthrough class/style does not apply
// automatically. We forward $attrs to the button manually so .ctl/style overrides reach it.
defineOptions({ inheritAttrs: false });

const props = defineProps({
  modelValue: { type: [String, Number], default: "" },
  options: { type: Array, default: () => [] }, // [{ value, label }]
  disabled: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue", "change"]);

const open = ref(false);
const highlight = ref(-1);
const control = ref(null);
const menuStyle = ref({});

const selectedLabel = computed(() => {
  const o = props.options.find((x) => x.value === props.modelValue);
  return o ? o.label : "";
});

function position() {
  const r = control.value.getBoundingClientRect();
  const below = window.innerHeight - r.bottom;
  const openUp = below < 220 && r.top > below;
  menuStyle.value = {
    left: r.left + "px",
    width: r.width + "px",
    maxHeight: Math.min(280, (openUp ? r.top : below) - 12) + "px",
    ...(openUp ? { bottom: window.innerHeight - r.top + 4 + "px" } : { top: r.bottom + 4 + "px" }),
  };
}

async function toggle() {
  if (props.disabled) return;
  open.value = !open.value;
  if (open.value) {
    highlight.value = props.options.findIndex((x) => x.value === props.modelValue);
    await nextTick();
    position();
    document.addEventListener("mousedown", onDocDown, true);
    document.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
  } else {
    detach();
  }
}
function close() {
  open.value = false;
  detach();
}
function detach() {
  document.removeEventListener("mousedown", onDocDown, true);
  document.removeEventListener("scroll", close, true);
  window.removeEventListener("resize", close);
}
function onDocDown(e) {
  if (control.value && control.value.contains(e.target)) return;
  if (e.target.closest && e.target.closest(".select-menu")) return;
  close();
}
function pick(opt) {
  emit("update:modelValue", opt.value);
  emit("change", opt.value);
  close();
}
function onKey(e) {
  if (props.disabled) return;
  if (!open.value && (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    toggle();
    return;
  }
  if (!open.value) return;
  if (e.key === "Escape") close();
  else if (e.key === "ArrowDown") { e.preventDefault(); highlight.value = Math.min(props.options.length - 1, highlight.value + 1); }
  else if (e.key === "ArrowUp") { e.preventDefault(); highlight.value = Math.max(0, highlight.value - 1); }
  else if (e.key === "Enter") { e.preventDefault(); if (props.options[highlight.value]) pick(props.options[highlight.value]); }
}

onBeforeUnmount(detach);
</script>

<template>
  <button
    v-bind="$attrs"
    ref="control"
    type="button"
    class="select-control"
    :class="{ open }"
    :aria-disabled="disabled"
    @click="toggle"
    @keydown="onKey"
  >
    <span class="val">{{ selectedLabel }}</span>
    <span class="chev">▼</span>
  </button>

  <Teleport to="body">
    <div v-if="open" class="select-menu" :style="menuStyle">
      <div
        v-for="(o, i) in options"
        :key="o.value"
        class="opt"
        :class="{ active: i === highlight, selected: o.value === modelValue }"
        @click="pick(o)"
        @mousemove="highlight = i"
      >
        {{ o.label }}
      </div>
    </div>
  </Teleport>
</template>
