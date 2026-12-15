/* চলমান দামের লাইন, ক্যাটাগরি অনুযায়ী: পাতার #tkslot-এর data-tk (না থাকলে data-tk2) অনুযায়ী /tk/<key>.json আনে।
   ফাইল না থাকলে (আজ বদল কম) লাইন দেখায় না। ✕ চাপলে লুকায় আর মনে রাখে (সব পাতায়)। */
(function () {
  var slot = document.getElementById("tkslot");
  if (!slot) return;
  var B = window.DT_BASE || "", D = "০১২৩৪৫৬৭৮৯";
  function bn(n) { return String(n).replace(/[0-9]/g, function (d) { return D[d]; }); }
  function taka(n) { return "৳" + bn(Math.round(n).toLocaleString("en-US")); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function load(k) {
    return k ? fetch(B + "/tk/" + k + ".json?v=" + (window.DT_BUILD || "")).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }) : Promise.resolve(null);
  }
  function item(t, dup) {
    var a = dup ? ' aria-hidden="true" tabindex="-1"' : "";
    var cls = t.u ? "up" : "dn", arrow = t.u ? "▲" : "▼";
    var body = t.cat ? "<b>" + esc(t.l) + "</b> " + arrow + " " + bn(t.c) + "%"
      : (t.m ? '<span class="tkm" aria-hidden="true">' + t.m + "</span>" : "") + esc(t.l) + " <b>" + taka(t.p) + "</b> " + arrow + " " + bn(t.c) + "%";
    return '<a class="tki ' + cls + '" href="' + B + "/" + t.h + '"' + a + ">" + body + "</a>";
  }
  function render(rows) {
    if (!rows || rows.length < 4) return;
    var one = rows.map(function (t) { return item(t); }).join(""), two = rows.map(function (t) { return item(t, 1); }).join("");
    slot.innerHTML = '<div class="tkbar" id="tkbar2" role="region" aria-label="আজকের দাম বদল"><div class="col tkin"><span class="tklive"><i></i>আজ</span>' +
      '<div class="tkview"><div class="tktrack">' + one + '<span class="tkgap" aria-hidden="true"></span>' + two + "</div></div>" +
      '<button type="button" class="tkx" aria-label="দাম বদলের লাইন লুকান" title="লুকান">✕</button></div></div>' +
      '<div class="col tkopen-w"><button type="button" class="tkopen" hidden>▼ আজকের দাম বদল দেখুন</button></div>';
    var bar = slot.querySelector(".tkbar"), open = slot.querySelector(".tkopen");
    function set(h) { bar.hidden = h; open.hidden = !h; put("dt_ticker_hidden", h ? "1" : ""); }
    if (get("dt_ticker_hidden") === "1") { bar.hidden = true; open.hidden = false; }
    slot.querySelector(".tkx").onclick = function () { set(true); };
    open.onclick = function () { set(false); };
    var n = rows.length; slot.querySelector(".tktrack").style.animationDuration = Math.max(30, n * 6) + "s";
  }
  load(slot.getAttribute("data-tk")).then(function (r) { return r || load(slot.getAttribute("data-tk2")); }).then(render);
})();
