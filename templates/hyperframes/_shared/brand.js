/* Reads the brand and the template's text, and turns them into CSS variables.
   Everything creator-specific arrives from brand.json through the render helper.
   Empty brand fields fall back to neutral defaults, so a template always renders. */
(function () {
  var DEFAULTS = {
    colors: { primary: "#475569", secondary: "#64748b", background: "#111827", text: "#f9fafb", accent: "#94a3b8" },
    fonts: { heading: "Inter", body: "Inter" }
  };
  var vars = {};
  try {
    if (window.__hyperframes && window.__hyperframes.getVariables) vars = window.__hyperframes.getVariables() || {};
  } catch (e) { /* use the page's own copy below */ }
  var own = window.__hfVariables || {};
  Object.keys(own).forEach(function (k) { vars[k] = own[k]; });

  function pick(a, b) { return a && String(a).trim() ? String(a).trim() : b; }
  var brand = vars.brand || {};
  var colors = brand.colors || {}, fonts = brand.fonts || {};
  var root = document.documentElement;
  function set(n, v) { root.style.setProperty(n, v); }
  set("--c-primary", pick(colors.primary, DEFAULTS.colors.primary));
  set("--c-secondary", pick(colors.secondary, DEFAULTS.colors.secondary));
  set("--c-bg", pick(colors.background, DEFAULTS.colors.background));
  set("--c-text", pick(colors.text, DEFAULTS.colors.text));
  set("--c-accent", pick(colors.accent, DEFAULTS.colors.accent));
  var tail = ', "Inter", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif';
  set("--f-heading", '"' + pick(fonts.heading, DEFAULTS.fonts.heading) + '"' + tail);
  set("--f-body", '"' + pick(fonts.body, DEFAULTS.fonts.body) + '"' + tail);

  window.SL = {
    vars: vars,
    text: function (name, fallback) { return pick(vars[name], fallback || ""); },
    /* put text into every element with data-text="name" and hide it when empty */
    fill: function (defaults) {
      Array.prototype.forEach.call(document.querySelectorAll("[data-text]"), function (el) {
        var n = el.getAttribute("data-text");
        var v = pick(vars[n], (defaults || {})[n] || "");
        el.textContent = v;
        if (!v) el.style.display = "none";
      });
      Array.prototype.forEach.call(document.querySelectorAll("img.logo"), function (el) {
        if (vars.logo) el.src = vars.logo; else el.style.display = "none";
        var c = (brand.logo && brand.logo.corner) || "bottom-right";
        var m = "calc(var(--u) * 3)";
        el.style[c.indexOf("top") === 0 ? "top" : "bottom"] = m;
        el.style[c.indexOf("left") > 0 ? "left" : "right"] = m;
        if (brand.logo && brand.logo.opacity) el.style.opacity = brand.logo.opacity;
      });
    }
  };
})();
