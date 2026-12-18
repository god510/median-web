// 共用工具：批量拉取腾讯行情并解析
// 腾讯 qt.gtimg.cn 返回 Access-Control-Allow-Origin: *，浏览器可直连，单次最多 500 只
(function () {
  const BATCH_SIZE = 500;
  const QUOTE_URL = 'https://qt.gtimg.cn/q=';
  const decoder = new TextDecoder('gbk');

  async function fetchBatch(symbols) {
    const res = await fetch(QUOTE_URL + symbols.join(','), { cache: 'no-store' });
    if (!res.ok) throw new Error('行情接口返回 ' + res.status);
    return decoder.decode(await res.arrayBuffer());
  }

  // 腾讯行情字段：1=名称 3=现价 6=成交量(手) 32=涨跌幅(%)
  function parseQuotes(text) {
    const rows = [];
    const re = /v_([a-z]{2}\d{6})="([^"]*)"/g;
    let m;
    while ((m = re.exec(text)) !== null) {
      const f = m[2].split('~');
      if (f.length < 33) continue;
      const price = parseFloat(f[3]);
      const volume = parseFloat(f[6]);
      const pct = parseFloat(f[32]);
      if (!Number.isFinite(pct)) continue;
      rows.push({
        symbol: m[1],
        code: m[1].slice(2),
        name: f[1],
        price: Number.isFinite(price) ? price : 0,
        volume: Number.isFinite(volume) ? volume : 0,
        pct
      });
    }
    return rows;
  }

  async function fetchQuotes(symbols, onProgress) {
    const batches = [];
    for (let i = 0; i < symbols.length; i += BATCH_SIZE) {
      batches.push(symbols.slice(i, i + BATCH_SIZE));
    }
    let done = 0;
    const results = await Promise.all(batches.map(async batch => {
      const rows = parseQuotes(await fetchBatch(batch));
      done += 1;
      if (onProgress) onProgress(done, batches.length);
      return rows;
    }));
    return results.flat();
  }

  function median(sorted) {
    const n = sorted.length;
    if (!n) return NaN;
    const mid = Math.floor(n / 2);
    return n % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
  }

  function fmtPct(v) {
    return (v > 0 ? '+' : '') + v.toFixed(2) + '%';
  }

  // 带时间戳地读取同目录 JSON，避免浏览器缓存
  async function loadJSON(path) {
    const res = await fetch(path + '?t=' + Date.now(), { cache: 'no-store' });
    if (!res.ok) throw new Error(path + ' 加载失败：' + res.status);
    return res.json();
  }

  window.AStock = { fetchQuotes, median, fmtPct, loadJSON };
})();
