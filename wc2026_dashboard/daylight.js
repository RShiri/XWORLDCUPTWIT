/* Design D ("Daylight", daylight.css): team colours that stay visible on a white page and on green pitches.
   match.js and app.js write each team's colour into the charts as it is. This adds one <style> with rules for those
   exact colours, all under html[data-site-style="d"], so the C and A designs are not touched and switching the
   design needs no redraw. Hue is kept: a pale colour is darkened for the page, a dark one is lifted for the grass. */
(function () {
  "use strict";
  var GRASS = 0.1145, D = 'html[data-site-style="d"] ', seen = {}, sheet = null;   // GRASS: luminance of #14522d + .05
  function rgb(c) { var m = /^#?([0-9a-f]{6})$/i.exec(String(c || "").trim()); if (!m) return null; var n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
  function hex(v) { return "#" + v.map(function (x) { return ("0" + Math.round(x).toString(16)).slice(-2); }).join(""); }
  function lum(v) { var a = v.map(function (x) { x /= 255; return x > 0.04045 ? Math.pow((x + 0.055) / 1.055, 2.4) : x / 12.92; }); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; }
  function dist(a, b) { return Math.sqrt(Math.pow(a[0] - b[0], 2) + Math.pow(a[1] - b[1], 2) + Math.pow(a[2] - b[2], 2)); }
  // on the page: dark enough for `min`:1 on the light plates (#f3f5ef)
  function onPage(c, min) {
    var v = rgb(c); if (!v) return c;
    if (Math.min(v[0], v[1], v[2]) > 190) return "#3b4137";
    while (0.955 / (lum(v) + 0.05) < min) v = v.map(function (x) { return x * 0.96; });
    return hex(v);
  }
  // on the grass: brighter first, so navy turns blue and not grey, then towards white, until 3:1 (a green kit 4.5:1, it has the grass's own hue)
  function onGrass(c) {
    var v = rgb(c), i = 0; if (!v) return c;
    var min = v[1] > v[0] * 1.2 && v[1] > v[2] * 1.2 ? 4.5 : 3;
    while ((lum(v) + 0.05) / GRASS < min && Math.max(v[0], v[1], v[2]) < 250 && Math.max(v[0], v[1], v[2]) > 20 && i++ < 99) v = v.map(function (x) { return Math.min(255, x * 1.05); });
    while ((lum(v) + 0.05) / GRASS < min) v = v.map(function (x) { return x + (255 - x) * 0.06; });
    return hex(v);
  }
  function add(css) {
    if (!sheet) { sheet = document.createElement("style"); sheet.setAttribute("data-daylight", ""); document.head.appendChild(sheet); }
    sheet.appendChild(document.createTextNode(css));
  }
  // rules for a list of colours as the scripts write them
  function colours(list) {
    var css = "";
    list.forEach(function (c) {
      if (!rgb(c) || seen[c]) return; seen[c] = 1;
      var line = onPage(c, 3.2), text = onPage(c, 4.6), grass = onGrass(c), P = D + "main .pitch-svg ", S = D + "main svg:not(.pitch-svg) ";
      css += S + '[fill="' + c + '"]{fill:' + line + "}" + S + '[stroke="' + c + '"]{stroke:' + line + "}" + S + '[stop-color="' + c + '"]{stop-color:' + line + "}" +
        S + 'text[fill="' + c + '"]{fill:' + text + "}" + D + 'main [style*="background:' + c + '"]{background:' + line + "!important}" +
        P + '[fill="' + c + '"]{fill:' + grass + "}" + P + '[stroke="' + c + '"]{stroke:' + grass + "}";
    });
    if (css) add(css);
  }
  // the match page: the two sides as variables too (scoreboard fields, stat bars, chips and keys)
  function match(home, away) {
    colours([home, away]);
    var h = onPage(home, 3.2), a = onPage(away, 3.2);
    if (rgb(h) && rgb(a) && dist(rgb(h), rgb(a)) < 90) { h = "#7a45d6"; a = "#c8460a"; }   // near-identical kits: the pair the charts fall back to
    function ink(c) { return rgb(c) && lum(rgb(c)) > 0.2 ? "#11140f" : "#fff"; }
    add(D + "{--c-home-p:" + h + ";--c-away-p:" + a + ";--c-home-g:" + onGrass(home) + ";--c-away-g:" + onGrass(away) +
      ";--c-home-f:" + home + ";--c-away-f:" + away + ";--c-home-fi:" + ink(home) + ";--c-away-fi:" + ink(away) + "}");
  }
  window.WC_DAY = { colours: colours, match: match };
})();
