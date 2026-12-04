var FILTER_NAMES = ["district", "kind", "sale_type"];

function dataAttribute(name) {
  return "data-" + name.split("_").join("-");
}

function listingMatches(fields, filters) {
  return FILTER_NAMES.every(function (name) {
    return !filters[name] || fields[name] === filters[name];
  });
}

function allowedValue(select, value) {
  if (!value) return "";
  for (var i = 0; i < select.options.length; i++) {
    if (select.options[i].value === value) return value;
  }
  return "";
}

function fieldsOf(row) {
  var fields = {};
  FILTER_NAMES.forEach(function (name) {
    fields[name] = row.getAttribute(dataAttribute(name)) || "";
  });
  return fields;
}

function currentFilters(doc) {
  var filters = {};
  FILTER_NAMES.forEach(function (name) {
    var el = doc.getElementById(name);
    filters[name] = el ? el.value : "";
  });
  return filters;
}

function applyFilters(doc) {
  var filters = currentFilters(doc);
  var shown = 0;
  doc.querySelectorAll("tbody tr[data-district]").forEach(function (row) {
    var ok = listingMatches(fieldsOf(row), filters);
    row.hidden = !ok;
    if (ok) shown++;
  });
  var count = doc.getElementById("count");
  if (count) count.textContent = String(shown);
  var empty = doc.getElementById("empty");
  if (empty) empty.hidden = shown !== 0;
  return shown;
}

function initFilters(doc, loc) {
  var params = new URLSearchParams(loc.search);
  FILTER_NAMES.forEach(function (name) {
    var el = doc.getElementById(name);
    if (!el) return;
    el.value = allowedValue(el, params.get(name) || "");
  });
  return applyFilters(doc);
}

function filterUrl(loc, filters) {
  var params = new URLSearchParams();
  FILTER_NAMES.forEach(function (name) {
    if (filters[name]) params.set(name, filters[name]);
  });
  var qs = params.toString();
  return loc.pathname + (qs ? "?" + qs : "");
}

function bindFilters(doc, loc, hist) {
  initFilters(doc, loc);
  var form = doc.querySelector("form");
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      applyFilters(doc);
      var next = filterUrl(loc, currentFilters(doc));
      var current = loc.pathname + (loc.search || "");
      if (next === current || !hist) return;
      try {
        hist.pushState(null, "", next);
      } catch (err) {
        // file:// pages can reject pushState; the rows are already filtered.
      }
    });
  }
  var view = doc.defaultView;
  if (!view) return;
  view.addEventListener("popstate", function () {
    initFilters(doc, loc);
  });
  view.addEventListener("pageshow", function (event) {
    if (event.persisted) initFilters(doc, loc);
  });
}

if (typeof document !== "undefined") {
  var startFilters = function () { bindFilters(document, window.location, history); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", startFilters);
  else startFilters();
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    listingMatches: listingMatches,
    allowedValue: allowedValue,
    applyFilters: applyFilters,
    initFilters: initFilters,
    filterUrl: filterUrl,
    bindFilters: bindFilters,
  };
}
