/* ===================================================================
   QwikPOS "Continue Selling" timing probe
   -------------------------------------------------------------------
   HOW TO USE (on the shop's own POS computer, in Chrome/Edge):
     1. Open the POS the normal way and click "Continue Selling".
     2. Wait until the register screen has fully appeared.
     3. Press F12 -> "Console" tab.
     4. Paste this whole file in and press Enter.
     5. Wait ~1 second. The result is printed and copied to the
        clipboard. Paste it back to us.
   Nothing is changed or sent anywhere - it only reads timings the
   browser already recorded.
   =================================================================== */
(function () {
  var R = function (n) { return Math.round(n); };
  var sum = function (a) { return a.reduce(function (x, y) { return x + y; }, 0); };
  var collect = function (type, ms) {
    return new Promise(function (res) {
      var got = [];
      try {
        var o = new PerformanceObserver(function (l) { got = got.concat(l.getEntries()); });
        o.observe({ type: type, buffered: true });
        setTimeout(function () { try { o.disconnect(); } catch (e) {} res(got); }, ms);
      } catch (e) { res([]); }
    });
  };

  return Promise.all([collect('longtask', 800), collect('largest-contentful-paint', 800)])
    .then(function (r) {
      var tasks = r[0], lcps = r[1];
      var nav = performance.getEntriesByType('navigation')[0] || {};
      var res = performance.getEntriesByType('resource');
      var ld = res.filter(function (x) { return x.name.indexOf('load_data') !== -1; })[0];
      var assets = res.filter(function (x) { return x.name.indexOf('/web/assets/') !== -1; });
      var out = [];

      if (!ld) {
        console.log('!! load_data was not found.\n' +
          '   This tab was probably already open before the POS loaded.\n' +
          '   Reload the POS (F5), wait for the register screen, then paste again.');
        return;
      }

      var rpcEnd = ld.responseEnd;
      var after = tasks.filter(function (t) { return t.startTime >= rpcEnd - 50; });
      var lastEnd = after.length
        ? Math.max.apply(null, after.map(function (t) { return t.startTime + t.duration; }))
        : rpcEnd;
      if (lcps.length) lastEnd = Math.max(lastEnd, lcps[lcps.length - 1].startTime);

      var bootMs = R(ld.startTime);
      var rpcMs = R(ld.duration);
      var browserMs = R(lastEnd - rpcEnd);
      var blockedMs = R(sum(after.map(function (t) { return t.duration; })));
      var totalMs = R(lastEnd);
      var wire = ld.transferSize || 0, dec = ld.decodedBodySize || 0;
      var gz = wire > 0 && dec > 0 && wire < dec * 0.6;

      out.push('===== QwikPOS "Continue Selling" timing =====');
      out.push('when        : ' + new Date().toISOString());
      out.push('site        : ' + location.host);
      out.push('CPU cores   : ' + (navigator.hardwareConcurrency || '?') +
               '   RAM(GB): ' + (navigator.deviceMemory || '?'));
      out.push('browser     : ' + navigator.userAgent.slice(0, 105));
      out.push('');
      out.push('1 page boot + JS   : ' + bootMs + ' ms');
      out.push('2 server + network : ' + rpcMs + ' ms');
      out.push('3 browser building : ' + browserMs + ' ms   (' + blockedMs + ' ms frozen)');
      out.push('---------------------------------------------');
      out.push('TOTAL              : ' + totalMs + ' ms   (' + (totalMs / 1000).toFixed(1) + ' s)');
      out.push('');
      out.push('payload on wire    : ' + (wire / 1048576).toFixed(2) + ' MB');
      out.push('payload decoded    : ' + (dec / 1048576).toFixed(2) + ' MB');
      out.push('gzip active        : ' + (gz ? 'YES (' + (dec / wire).toFixed(1) + 'x smaller)'
                                             : (wire === 0 ? 'unknown' : 'NO - sent uncompressed')));
      out.push('JS/CSS bundles     : ' + (sum(assets.map(function (a) { return a.transferSize || 0; })) / 1048576).toFixed(2) +
               ' MB in ' + assets.length + ' files (0 MB = served from browser cache)');
      out.push('longest freeze     : ' + (after.length ? R(Math.max.apply(null, after.map(function (t) { return t.duration; }))) + ' ms' : 'n/a'));
      try {
        var m = window.posmodel && window.posmodel.models, c = [];
        if (m) Object.keys(m).forEach(function (k) {
          try { var n = m[k].getAll().length; if (n > 100) c.push(k + '=' + n); } catch (e) {}
        });
        if (c.length) out.push('records loaded     : ' + c.sort().join(', '));
      } catch (e) {}
      if (!tasks.length) out.push('note: long-task timing unavailable; line 3 is a lower bound.');
      out.push('=============================================');

      var s = out.join('\n');
      console.log(s);
      try { copy(s); console.log('>> copied to clipboard - please paste it back to us'); } catch (e) {}
      return s;
    });
})();
