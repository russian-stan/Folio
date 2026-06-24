<script setup>
const props = defineProps({
  modelValue: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue", "change"]);

function toggle() {
  if (props.disabled) return;
  const v = !props.modelValue;
  emit("update:modelValue", v);
  emit("change", v);
}
function onKey(e) {
  if (e.key === " " || e.key === "Enter") {
    e.preventDefault();
    toggle();
  }
}
</script>

<template>
  <div
    class="switch"
    :class="{ on: modelValue, disabled }"
    role="switch"
    :aria-checked="modelValue"
    tabindex="0"
    @click="toggle"
    @keydown="onKey"
  >
    <span class="track"><span class="thumb"></span></span>
    <span class="lbl-text"><slot /></span>
  </div>
</template>
