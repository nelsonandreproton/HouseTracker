const assert = require("assert");
const path = require("path");
const { parsePrice, listingMatches, allowedValue, applyFilters, initFilters, filterUrl, bindFilters } = require(
  path.join(__dirname, "..", "templates", "filter.js")
);

const lisboa = { district: "Lisboa", kind: "apartamento", sale_type: "leilão" };
assert.strictEqual(listingMatches(lisboa, { district: "", kind: "", sale_type: "" }), true);
assert.strictEqual(listingMatches(lisboa, { district: "Lisboa", kind: "apartamento", sale_type: "leilão" }), true);
assert.strictEqual(listingMatches(lisboa, { district: "Setúbal", kind: "", sale_type: "" }), false);
assert.strictEqual(listingMatches(lisboa, { district: "Lisboa", kind: "moradia", sale_type: "" }), false);
assert.strictEqual(listingMatches(lisboa, { district: "", kind: "", sale_type: "venda direta" }), false);
assert.strictEqual(parsePrice("300 000"), 300000);
assert.strictEqual(parsePrice(""), null);
assert.strictEqual(parsePrice("-5"), null);
assert.strictEqual(parsePrice("foo"), null);
assert.strictEqual(listingMatches(
  { district: "Lisboa", kind: "apartamento", sale_type: "leilão", price: "300000" },
  { district: "", kind: "", sale_type: "", min_price: "100000", max_price: "300000" },
), true);
assert.strictEqual(listingMatches(
  { district: "Lisboa", kind: "apartamento", sale_type: "leilão", price: "300001" },
  { district: "Lisboa", kind: "", sale_type: "", min_price: "", max_price: "300000" },
), false);

const districtSelect = { options: [{ value: "" }, { value: "Lisboa" }, { value: "Setúbal" }] };
assert.strictEqual(allowedValue(districtSelect, "Lisboa"), "Lisboa");
assert.strictEqual(allowedValue(districtSelect, "Setúbal"), "Setúbal");
assert.strictEqual(allowedValue(districtSelect, "Porto"), "");
assert.strictEqual(allowedValue(districtSelect, "x'; DROP"), "");
assert.strictEqual(allowedValue(districtSelect, null), "");
assert.strictEqual(allowedValue(districtSelect, ""), "");

function FakeRow(attrs) {
  this.attrs = attrs;
  this.hidden = false;
}
FakeRow.prototype.getAttribute = function (name) {
  return this.attrs[name] || "";
};

function fakeDoc(rows) {
  const elements = {
    district: { value: "", options: [{ value: "" }, { value: "Lisboa" }, { value: "Setúbal" }] },
    kind: { value: "", options: [{ value: "" }, { value: "apartamento" }, { value: "moradia" }] },
    sale_type: {
      value: "",
      options: [{ value: "" }, { value: "leilão" }, { value: "negociação particular" }, { value: "venda direta" }],
    },
    min_price: { value: "" },
    max_price: { value: "" },
    count: { textContent: "" },
    empty: { hidden: true },
  };
  return {
    getElementById: (id) => elements[id],
    querySelectorAll: () => rows,
    elements,
  };
}

const rows = [
  new FakeRow({ "data-district": "Lisboa", "data-kind": "apartamento", "data-sale-type": "leilão" }),
  new FakeRow({ "data-district": "Setúbal", "data-kind": "moradia", "data-sale-type": "venda direta" }),
];

const filtered = fakeDoc(rows);
filtered.elements.district.value = "Lisboa";
assert.strictEqual(applyFilters(filtered), 1);
assert.strictEqual(rows[0].hidden, false);
assert.strictEqual(rows[1].hidden, true);
assert.strictEqual(filtered.elements.count.textContent, "1");
assert.strictEqual(filtered.elements.empty.hidden, true);

filtered.elements.district.value = "";
filtered.elements.kind.value = "moradia";
assert.strictEqual(applyFilters(filtered), 1);
assert.strictEqual(rows[0].hidden, true);
assert.strictEqual(rows[1].hidden, false);

const fromUrl = fakeDoc(rows);
initFilters(fromUrl, { search: "?district=Set%C3%BAbal&kind=castelo&sale_type=x%27%3B%20DROP" });
assert.strictEqual(fromUrl.elements.district.value, "Setúbal");
assert.strictEqual(fromUrl.elements.kind.value, "");
assert.strictEqual(fromUrl.elements.sale_type.value, "");
assert.strictEqual(rows[0].hidden, true);
assert.strictEqual(rows[1].hidden, false);
assert.strictEqual(fromUrl.elements.count.textContent, "1");

const all = fakeDoc(rows);
initFilters(all, { search: "" });
assert.strictEqual(rows[0].hidden, false);
assert.strictEqual(rows[1].hidden, false);
assert.strictEqual(all.elements.count.textContent, "2");
assert.strictEqual(all.elements.empty.hidden, true);

const none = fakeDoc(rows);
none.elements.district.value = "Lisboa";
none.elements.kind.value = "moradia";
applyFilters(none);
assert.strictEqual(none.elements.count.textContent, "0");
assert.strictEqual(none.elements.empty.hidden, false);

assert.strictEqual(filterUrl({ pathname: "/" }, { district: "Setúbal", kind: "", sale_type: "" }), "/?district=Set%C3%BAbal");
assert.strictEqual(filterUrl({ pathname: "/" }, { district: "", kind: "", sale_type: "" }), "/");

const boundRows = [
  new FakeRow({ "data-district": "Lisboa", "data-kind": "apartamento", "data-sale-type": "leilão" }),
  new FakeRow({ "data-district": "Setúbal", "data-kind": "moradia", "data-sale-type": "venda direta" }),
];
const bound = fakeDoc(boundRows);
const formListeners = {};
bound.querySelector = () => ({
  addEventListener: (event, fn) => { formListeners[event] = fn; },
});
const loc = { pathname: "/", search: "" };
const pushed = [];
const hist = {
  pushState: (_state, _title, url) => {
    pushed.push(url);
    loc.search = url.includes("?") ? url.slice(url.indexOf("?")) : "";
  },
};
const viewListeners = {};
bound.defaultView = { addEventListener: (event, fn) => { viewListeners[event] = fn; } };
bindFilters(bound, loc, hist);
bound.elements.district.value = "Setúbal";
let prevented = false;
formListeners.submit({ preventDefault: () => { prevented = true; } });
assert.strictEqual(prevented, true);
assert.strictEqual(boundRows[0].hidden, true);
assert.strictEqual(boundRows[1].hidden, false);
assert.strictEqual(pushed[0], "/?district=Set%C3%BAbal");
assert.strictEqual(bound.elements.count.textContent, "1");

loc.search = "";
viewListeners.popstate();
assert.strictEqual(bound.elements.district.value, "");
assert.strictEqual(boundRows[0].hidden, false);
assert.strictEqual(boundRows[1].hidden, false);
assert.strictEqual(bound.elements.count.textContent, "2");

const priceRows = [
  new FakeRow({ "data-district": "Lisboa", "data-kind": "apartamento", "data-sale-type": "leilão", "data-price": "150000" }),
  new FakeRow({ "data-district": "Lisboa", "data-kind": "apartamento", "data-sale-type": "leilão", "data-price": "450000" }),
  new FakeRow({ "data-district": "Setúbal", "data-kind": "moradia", "data-sale-type": "venda direta", "data-price": "300000" }),
];
const prices = fakeDoc(priceRows);
prices.elements.min_price.value = "200000";
prices.elements.max_price.value = "300000";
assert.strictEqual(applyFilters(prices), 1);
assert.strictEqual(priceRows[0].hidden, true);
assert.strictEqual(priceRows[1].hidden, true);
assert.strictEqual(priceRows[2].hidden, false);

prices.elements.district.value = "Lisboa";
prices.elements.min_price.value = "";
prices.elements.max_price.value = "200000";
assert.strictEqual(applyFilters(prices), 1);
assert.strictEqual(priceRows[0].hidden, false);
assert.strictEqual(priceRows[1].hidden, true);
assert.strictEqual(priceRows[2].hidden, true);

const fromPriceUrl = fakeDoc(priceRows);
initFilters(fromPriceUrl, { search: "?district=Lisboa&min_price=100000&max_price=300000" });
assert.strictEqual(fromPriceUrl.elements.district.value, "Lisboa");
assert.strictEqual(fromPriceUrl.elements.min_price.value, "100000");
assert.strictEqual(fromPriceUrl.elements.max_price.value, "300000");
assert.strictEqual(priceRows[0].hidden, false);
assert.strictEqual(priceRows[1].hidden, true);
assert.strictEqual(priceRows[2].hidden, true);
assert.strictEqual(fromPriceUrl.elements.count.textContent, "1");

initFilters(fromPriceUrl, { search: "?min_price=foo&max_price=-1" });
assert.strictEqual(fromPriceUrl.elements.min_price.value, "");
assert.strictEqual(fromPriceUrl.elements.max_price.value, "");
assert.strictEqual(fromPriceUrl.elements.count.textContent, "3");

assert.strictEqual(
  filterUrl({ pathname: "/" }, { district: "", kind: "", sale_type: "", min_price: "100000", max_price: "300 000" }),
  "/?min_price=100000&max_price=300000",
);
assert.strictEqual(
  filterUrl({ pathname: "/" }, { district: "Lisboa", kind: "", sale_type: "", min_price: "", max_price: "300000" }),
  "/?district=Lisboa&max_price=300000",
);

const priceForm = fakeDoc(priceRows);
const priceListeners = {};
priceForm.querySelector = () => ({
  addEventListener: (event, fn) => { priceListeners[event] = fn; },
});
const priceLoc = { pathname: "/", search: "" };
const pricePushed = [];
const priceHist = {
  pushState: (_state, _title, url) => {
    pricePushed.push(url);
    priceLoc.search = url.includes("?") ? url.slice(url.indexOf("?")) : "";
  },
};
const priceView = {};
priceForm.defaultView = { addEventListener: (event, fn) => { priceView[event] = fn; } };
bindFilters(priceForm, priceLoc, priceHist);
priceForm.elements.max_price.value = "300000";
priceForm.elements.district.value = "Lisboa";
priceListeners.submit({ preventDefault() {} });
assert.strictEqual(pricePushed[0], "/?district=Lisboa&max_price=300000");
assert.strictEqual(priceRows[0].hidden, false);
assert.strictEqual(priceRows[1].hidden, true);

priceLoc.search = "";
priceView.popstate();
assert.strictEqual(priceForm.elements.max_price.value, "");
assert.strictEqual(priceForm.elements.district.value, "");
assert.strictEqual(priceRows[0].hidden, false);
assert.strictEqual(priceRows[1].hidden, false);
assert.strictEqual(priceRows[2].hidden, false);
