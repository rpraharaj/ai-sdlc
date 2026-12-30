// Managed offline preview. The gallery builder embeds the suite for file:// access.
(() => {
  const suite = __SUITE__;
  const frame = document.querySelector('.app-frame');
  const main = frame?.querySelector('main');
  const screen = suite.screens.find(s => location.pathname.endsWith('/' + s.file));
  if (!frame || !main || !screen) return;
  const root = document.documentElement;
  const query = new URLSearchParams(location.search);
  const choose = (key, values) => values.includes(query.get(key)) ? query.get(key) : values[0];
  const themes = suite.themes || ['light'];
  const state = screen.states.includes(query.get('state')) ? query.get('state') : 'happy';
  const theme = choose('theme', themes);
  root.dataset.theme = theme;
  main.dataset.state = state;
  for (const item of main.querySelectorAll('[data-scene]')) item.hidden = item.dataset.scene !== state;
  const sync = () => {
    const w = frame.clientWidth;
    root.dataset.vp = w >= 1024 ? 'desktop' : w >= 640 ? 'tablet' : 'mobile';
  };
  new ResizeObserver(sync).observe(frame);
  sync();
  if (query.get('chrome') === '0' || window !== window.top) return;
  const host = document.createElement('aside');
  host.dataset.mockupChrome = '';
  host.setAttribute('aria-label', 'Preview controls');
  document.body.prepend(host);
  const bar = host.attachShadow({mode:'open'});
  const style = document.createElement('style');
  style.textContent = 'div{display:flex;align-items:center;flex-wrap:wrap;gap:8px;background:#162435;color:white;padding:9px 14px;font:14px system-ui}a{color:white;margin-right:auto}select,button{font:inherit;max-width:100%;padding:6px 9px;color:#172130;background:white;border:0;border-radius:5px;cursor:pointer}button:focus-visible,select:focus-visible{outline:3px solid #ffbc60}';
  const controls = document.createElement('div');
  bar.append(style, controls);
  const home = document.createElement('a');
  home.href = '../index.html';
  home.textContent = 'All screens';
  controls.append(home);
  function select(label, entries, current, change) {
    const entry = document.createElement('select');
    entry.setAttribute('aria-label', label);
    for (const [value, text] of entries) entry.add(new Option(text,value,false,value === current));
    entry.onchange = () => change(entry.value);
    controls.append(entry);
  }
  function reload(key, value) {
    query.set(key, value);
    location.search = query.toString();
  }
  select('Screen', suite.screens.map(s => [s.file,s.title]), screen.file, file => {
    query.delete('state');
    location.href = '../' + file + '?' + query.toString();
  });
  select('State', screen.states.map(s => [s,s]), state, s => reload('state',s));
  if (themes.length > 1) select('Theme', themes.map(t => [t,t]), theme, t => reload('theme',t));
  const widths = screen.widths.map(String);
  const modes = ['Full', ...widths];
  if (widths.includes('375') && widths.includes('1440')) modes.push('Split');
  const mode = choose('vp', modes);
  select('Viewport', modes.map(s => [s,s]), mode, value => reload('vp',value));
  if (mode !== 'Full') {
    frame.hidden = true;
    frame.style.display = 'none';
    const panes = document.createElement('div');
    panes.style.cssText = 'display:flex;overflow:auto;gap:16px;background:#e2e8ef;padding:12px';
    for (const w of mode === 'Split' ? ['1440','375'] : [mode]) {
      const pane = document.createElement('iframe');
      pane.title = screen.title + ' ' + w;
      pane.src = '?chrome=0&theme=' + theme + '&state=' + state;
      pane.style.cssText = 'border:0;flex:none;height:88vh;max-width:none;width:' + w + 'px';
      panes.append(pane);
    }
    host.after(panes);
  }
  const hide = document.createElement('button');
  hide.textContent = 'Hide (H)';
  function toggle() {
    const collapsed = controls.hidden;
    controls.hidden = !collapsed;
    controls.style.display = collapsed ? 'flex' : 'none';
    restore.hidden = collapsed;
  }
  const restore = document.createElement('button');
  restore.hidden = true;
  restore.style.cssText = 'position:fixed;top:6px;right:6px;z-index:9999';
  restore.textContent = 'Show preview';
  restore.onclick = toggle;
  bar.append(restore);
  hide.onclick = toggle;
  controls.append(hide);
  document.addEventListener('keydown', e => {
    if (!e.ctrlKey && !e.altKey && !e.metaKey && e.key.toLowerCase() === 'h' &&
        !e.target.closest('input,select,textarea,[contenteditable]')) toggle();
  });
})();
