(() => {
  'use strict';
  const $ = id => document.getElementById('ds-' + id);
  const esc = value => CY.esc(String(value));
  const notes = {
    free: '申请条件和免费额度以官网为准。搜索线索需自行核实。',
    ai: '版本日期取自官方发布页，搜索线索标注收录日期。',
    oss: '近 120 天创建、简介不含汉字的 GitHub 项目。可查找中文教程，判断选题是否值得跟进。',
    saved: '收藏保存在当前浏览器，清除网站数据会移除收藏。'
  };
  const icons = {
    '云算力': 'M6 18a4.5 4.5 0 0 1-.4-9A6.5 6.5 0 0 1 18 10a4 4 0 1 1 0 8z',
    '学生福利': 'm2 9 10-5 10 5-10 5z M6 11v6q6 4 12 0v-6 M22 9v7',
    'API 额度': 'm7 7-5 5 5 5m10-10 5 5-5 5m-3-13-4 16',
    ai: 'M3 5h13v14H3z M16 10l6-4v12l-6-4z M7 9l5 3-5 3z',
    oss: 'M6 8v8M6 16c0-7 12 0 12-8M9 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M9 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    saved: 'M6 4h12v17l-6-4-6 4z'
  };
  const icon = name => '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + icons[name] + '"/></svg>';
  const storage = 'cyjy_discovery_v1';
  let loading = true, failed = false;
  const valid = item => item && /^https:\/\//.test(item.url) && ['free','ai','oss'].includes(item.section);
  let items = [], saved = [], section, filter, current;
  try { saved = JSON.parse(localStorage.getItem(storage) || '[]').filter(valid); } catch {}
  const isSaved = row => saved.some(i => i.url === row.url);
  const links = [...document.querySelectorAll('.ds-nav a')];
  function switchSection() {
    section = links.some(a => a.hash === location.hash) ? location.hash.slice(1) : 'free';
    for (const link of links) {
      if (link.hash === '#' + section) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    filter = '';
    $('query').value = '';
    $('about').textContent = notes[section];
    render();
  }
  function card(row, index) {
    const external = 'href="' + esc(row.url) + '" target="_blank" rel="noopener noreferrer"';
    const found = row.meta === '搜索线索';
    let detail = row.meta;
    if (row.date) detail += ' · ' + (found ? '收录 ' : row.section === 'oss' ? '创建 ' : '发布 ') + row.date;
    const action = found ? '查看原文' : {free:'前往官网', ai:'版本说明', oss:'查看项目'}[row.section];
    let source = esc(row.source);
    if (row.section === 'oss') {
      const query = encodeURIComponent('"' + row.title + '" 教程 -site:github.com');
      const label = Number.isInteger(row.zhHits) ? '中文命中 ' + row.zhHits + ' 条' : '查中文教程';
      source = '<a href="https://www.google.com/search?hl=zh-CN&gl=cn&q=' + query + '" target="_blank" rel="noopener noreferrer">' + label + '</a>';
    }
    return `<article class="ds-card" data-type="${row.section}">
      <div class="ds-head">
        <span class="ds-origin"><i>${icon(row.section === 'free' ? row.tag : row.section)}</i>${esc(row.tag)}</span>
        <button type="button" class="ds-save" data-index="${index}" aria-pressed="${isSaved(row)}" aria-label="收藏 ${esc(row.title)}">${icon('saved')}</button>
      </div>
      <h2><a ${external}>${esc(row.title)}</a></h2>
      <p>${esc(row.description)}</p>
      <div class="ds-detail">${esc(detail)}</div>
      <div class="ds-foot"><span>${source}</span><a ${external}>${action} ↗</a></div>
    </article>`;
  }
  function render() {
    const rows = section === 'saved' ? saved : items.filter(i => i.section === section);
    if (section !== 'saved' && (failed || loading)) {
      $('tags').replaceChildren();
      $('count').textContent = '';
      $('grid').innerHTML = failed
        ? '<div class="ds-empty">加载失败，请稍后重试。<button id="ds-retry">重新加载</button></div>' : '';
      if (failed) $('retry').onclick = load;
      return;
    }
    const tags = [...new Set(rows.map(i => i.tag))];
    if (!tags.includes(filter)) filter = '';
    $('tags').innerHTML = ['', ...tags].map(t =>
      `<button type="button" data-tag="${esc(t)}" aria-pressed="${filter === t}">${esc(t || '全部')}</button>`).join('');
    const q = $('query').value.toLowerCase().trim();
    current = rows.filter(i => (!filter || i.tag === filter) &&
      [i.title,i.description,i.source,i.meta,i.tag].join(' ').toLowerCase().includes(q));
    if (section === 'ai') current.sort((a,b) => b.date.localeCompare(a.date));
    if (section === 'oss') current.sort((a,b) => (a.zhHits ?? 99) - (b.zhHits ?? 99));
    $('count').textContent = current.length + ' 条';
    $('grid').innerHTML = current.map(card).join('') || (section === 'saved' && !saved.length
      ? '<p class="ds-empty">还没有收藏。点击卡片右上角的书签即可保存。</p>'
      : '<p class="ds-empty">没有匹配的内容。<button type="button" id="ds-reset">清空筛选</button></p>');
  }
  $('query').addEventListener('input', render);
  $('tags').addEventListener('click', event => {
    const btn = event.target.closest('button');
    if (!btn) return;
    filter = btn.dataset.tag;
    render();
    $('tags').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
  $('grid').addEventListener('click', event => {
    if (event.target.id === 'ds-reset') return switchSection();
    const btn = event.target.closest('.ds-save');
    if (!btn) return;
    const item = current[btn.dataset.index];
    const remove = isSaved(item);
    const next = remove ? saved.filter(i => i.url !== item.url) : [item, ...saved];
    try { localStorage.setItem(storage, JSON.stringify(next)); }
    catch { CY.toast('请允许浏览器保存网站数据后再试', 'err'); return; }
    saved = next;
    if (section === 'saved') render();
    else btn.setAttribute('aria-pressed', String(!remove));
    CY.toast(remove ? '已移除收藏' : '已保存到本机收藏', 'ok');
  });
  window.addEventListener('hashchange', switchSection);
  async function load() {
    loading = true;
    failed = false;
    $('date').textContent = '正在读取本期内容…';
    render();
    try {
      const response = await fetch('/api/v1/discovery');
      if (!response.ok) throw Error();
      const data = await response.json();
      items = data.items.filter(valid);
      $('date').textContent = '更新于 ' + new Date(data.updated).toLocaleString('zh-CN', {hour12:false});
      if (items.some(i => Number.isInteger(i.zhHits))) {
        notes.oss = '近 120 天创建的项目。中文命中按搜索首页前 10 条结果中含汉字的标题计数，较少的排在前面。';
      }
      if (!items.some(i => i.meta === '搜索线索')) {
        notes.free = '学生包包含免费服务和限时优惠。申请条件和可用额度以官网为准。';
        notes.ai = '追踪 AI 工具的正式版本，按发布日期排序。点击版本说明查看具体变化。';
      }
    } catch {
      failed = true;
      $('date').textContent = '暂时无法读取本期内容';
    }
    loading = false;
    $('about').textContent = notes[section];
    render();
  }
  switchSection();
  load();
})();
