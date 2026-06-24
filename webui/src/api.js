// PyWebView bridge wrapper: waits for the bridge to be ready and proxies Python method calls.

let _resolve;
export const ready = new Promise((r) => (_resolve = r));

function markReady() {
  if (window.pywebview && window.pywebview.api) _resolve();
}
window.addEventListener("pywebviewready", markReady);
markReady(); // in case the bridge is already available

async function call(method, ...args) {
  await ready;
  return window.pywebview.api[method](...args);
}

export const api = {
  meta: () => call("meta"),
  list: () => call("list"),
  pickImages: (orientation) => call("pick_images", orientation),
  addDropped: (files, orientation) => call("add_dropped", files, orientation),
  remove: (ids) => call("remove", ids),
  clear: () => call("clear"),
  reorder: (ids) => call("reorder", ids),
  rotate: (id, cw) => call("rotate", id, cw),
  toggleOrientation: (id) => call("toggle_orientation", id),
  setOrientationAll: (orientation) => call("set_orientation_all", orientation),
  sort: (by) => call("sort", by),
  preview: (id, settings) => call("preview", id, settings),
  startup: () => call("startup"),
  persist: (settings, theme) => call("persist", settings, theme),
  convert: (settings) => call("convert", settings),
  poll: () => call("poll"),
  cancel: () => call("cancel"),
};
