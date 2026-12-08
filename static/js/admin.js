// Admin editor. Builds the forms from the site data and saves everything to Flask (/admin/save).
(() => {
  'use strict';
  const $ = (sel, root = document) => root.querySelector(sel);
  const CSRF = document.body.dataset.csrf;
  const STATIC = document.body.dataset.static;
  const src = p => (!p ? '' : /^https?:/.test(p) ? p : STATIC + p);
  let state = JSON.parse($('#site-data').textContent);

  // tiny DOM helper: h('div', {class:'x', onclick: fn}, child, child...)
  function h(tag, props = {}, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === 'class') e.className = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else if (v === true) e.setAttribute(k, '');
      else if (v !== false && v != null) e.setAttribute(k, v);
    }
    for (const kid of kids.flat()) if (kid != null) e.append(kid.nodeType ? kid : document.createTextNode(kid));
    return e;
  }

  // ---------- dirty / save state ----------
  let dirty = false;
  const saveBtn = $('#save'), status = $('#status');
  function setStatus(text, cls = '') { status.textContent = text; status.className = 'status ' + cls; }
  function touch() { dirty = true; saveBtn.disabled = false; setStatus('Unsaved changes', 'warn'); }
  window.addEventListener('beforeunload', e => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

  // ---------- form building blocks ----------
  function field(label, o, key, opts = {}) {
    const id = 'f' + Math.random().toString(36).slice(2);
    const input = opts.multiline ? h('textarea', { id, rows: opts.rows || 3 }) : h('input', { id, type: 'text' });
    input.value = o[key] ?? '';
    if (opts.placeholder) input.placeholder = opts.placeholder;
    input.addEventListener('input', () => { o[key] = input.value; touch(); });
    return h('div', { class: 'field' }, h('label', { for: id }, label), input, opts.hint ? h('small', {}, opts.hint) : null);
  }

  function slider(label, o, key) {
    const out = h('b', {}, o[key] + '%');
    const input = h('input', { type: 'range', min: 0, max: 100, value: o[key] });
    input.addEventListener('input', () => { o[key] = +input.value; out.textContent = input.value + '%'; touch(); });
    return h('div', { class: 'field' }, h('label', {}, label + ': ', out), input);
  }

  function listEditor(arr, blank, renderItem, addLabel, itemLabel) {
    const box = h('div', { class: 'list' });
    const draw = () => {
      box.replaceChildren();
      arr.forEach((item, i) => {
        const swap = j => () => { [arr[j], arr[i]] = [arr[i], arr[j]]; touch(); draw(); };
        box.append(h('div', { class: 'item' },
          h('div', { class: 'item-head' },
            h('strong', {}, `${itemLabel} ${i + 1}`),
            h('span', { class: 'item-tools' },
              i > 0 ? h('button', { type: 'button', class: 'icon', title: 'Move up', onclick: swap(i - 1) }, '↑') : null,
              i < arr.length - 1 ? h('button', { type: 'button', class: 'icon', title: 'Move down', onclick: swap(i + 1) }, '↓') : null,
              h('button', { type: 'button', class: 'icon danger', title: 'Remove', onclick: () => { if (confirm('Remove this item?')) { arr.splice(i, 1); touch(); draw(); } } }, '×'))),
          renderItem(item)));
      });
      box.append(h('button', { type: 'button', class: 'btn-add', onclick: () => { arr.push(blank()); touch(); draw(); } }, '+ ' + addLabel));
    };
    draw();
    return box;
  }

  function chips(arr, addLabel) {
    const box = h('div', { class: 'chips-edit' });
    const draw = () => {
      box.replaceChildren();
      arr.forEach((v, i) => {
        const input = h('input', { type: 'text' });
        input.value = v;
        input.addEventListener('input', () => { arr[i] = input.value; touch(); });
        box.append(h('div', { class: 'chip-row' }, input,
          h('button', { type: 'button', class: 'icon danger', title: 'Remove', onclick: () => { arr.splice(i, 1); touch(); draw(); } }, '×')));
      });
      box.append(h('button', { type: 'button', class: 'btn-add', onclick: () => {
        arr.push(''); touch(); draw();
        const ins = box.querySelectorAll('input'); ins[ins.length - 1]?.focus();
      } }, '+ ' + addLabel));
    };
    draw();
    return box;
  }

  // ---------- image upload ----------
  function shrink(file, max) {
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(file), im = new Image();
      im.onload = () => {
        const k = Math.min(1, max / Math.max(im.width, im.height)), c = document.createElement('canvas');
        c.width = Math.round(im.width * k); c.height = Math.round(im.height * k);
        const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        c.toBlob(b => (b ? resolve(b) : reject(new Error('Could not resize the image'))), 'image/jpeg', 0.85);
      };
      im.onerror = () => reject(new Error('That is not a valid image'));
      im.src = url;
    });
  }

  async function upload(file) {
    let blob = file;
    if (file.size > 2 * 1024 * 1024 && file.type !== 'image/gif') blob = await shrink(file, 1600);
    const fd = new FormData(); fd.append('file', blob, file.name);
    const r = await fetch('/admin/upload', { method: 'POST', headers: { 'X-CSRF-Token': CSRF }, body: fd });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || 'Upload failed');
    return j.path;
  }

  function imageField(label, o, key) {
    const wrap = h('div', { class: 'field imgfield' });
    const draw = () => {
      const file = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/gif,image/webp', hidden: true });
      file.addEventListener('change', async () => {
        if (!file.files[0]) return;
        setStatus('Uploading image…');
        try { o[key] = await upload(file.files[0]); touch(); draw(); }
        catch (err) { setStatus(err.message, 'err'); }
      });
      wrap.replaceChildren(
        h('label', {}, label),
        o[key] ? h('img', { src: src(o[key]), alt: '' }) : h('div', { class: 'noimg' }, 'No image'),
        h('div', { class: 'row' },
          h('button', { type: 'button', class: 'btn-sm', onclick: () => file.click() }, o[key] ? 'Change image' : 'Upload image'),
          o[key] ? h('button', { type: 'button', class: 'btn-sm ghost', onclick: () => { o[key] = ''; touch(); draw(); } }, 'Remove') : null,
          file));
    };
    draw();
    return wrap;
  }

  // ---------- one panel per tab ----------
  const panel = (title, ...nodes) => h('section', { class: 'panel' }, h('h2', {}, title), ...nodes);
  const two = (...n) => h('div', { class: 'two' }, ...n);

  const PANELS = {
    profile: () => panel('Profile & Home',
      imageField('Profile photo', state, 'photo'),
      field('Full name', state, 'name'),
      field('Tagline', state, 'tagline', { multiline: true, rows: 4 }),
      field('Small text above your name', state.home, 'eyebrow'),
      two(field('Logo - first word', state.brand, 'main'), field('Logo - highlighted word', state.brand, 'accent')),
      field('Footer text', state, 'footer')),

    about: () => panel('About',
      two(field('Small heading', state.about, 'eyebrow'), field('Title', state.about, 'title')),
      h('h3', {}, 'Cards'),
      listEditor(state.about.cards, () => ({ title: 'New card', text: '' }), c => [
        field('Title', c, 'title'), field('Text', c, 'text', { multiline: true, rows: 4 })], 'Add card', 'Card')),

    skills: () => panel('Skills',
      two(field('Small heading', state.skills, 'eyebrow'), field('Title', state.skills, 'title')),
      h('h3', {}, 'Technical skills'),
      field('Section name', state.skills, 't1'),
      listEditor(state.skills.technical, () => ({ name: 'New skill', label: 'Beginner', level: 40 }), sk => [
        two(field('Skill', sk, 'name'), field('Level name (e.g. Beginner)', sk, 'label')), slider('Bar', sk, 'level')], 'Add skill', 'Skill'),
      h('h3', {}, 'Software knowledge'),
      field('Section name', state.skills, 't2'),
      chips(state.skills.software, 'Add tool'),
      h('h3', {}, 'Soft skills'),
      field('Section name', state.skills, 't3'),
      chips(state.skills.soft, 'Add skill')),

    projects: () => panel('Projects & achievements',
      two(field('Small heading', state.projects, 'eyebrow'), field('Title', state.projects, 'title')),
      h('h3', {}, 'Projects'),
      listEditor(state.projects.list, () => ({ title: 'New project', desc: '', tags: [], url: '', image: '' }), p => [
        field('Title', p, 'title'),
        field('Description', p, 'desc', { multiline: true, rows: 3 }),
        field('Project link', p, 'url', { placeholder: 'https://github.com/you/project', hint: 'Leave empty to hide the "View project" link.' }),
        imageField('Project picture', p, 'image'),
        h('label', {}, 'Tags'), chips(p.tags, 'Add tag')], 'Add project', 'Project'),
      h('h3', {}, 'Achievements & certificates'),
      field('Section title', state.projects, 'achTitle'),
      listEditor(state.projects.achievements, () => ({ title: 'New achievement', text: '' }), a => [
        field('Title', a, 'title'), field('Text', a, 'text', { multiline: true, rows: 2 })], 'Add achievement', 'Achievement')),

    contact: () => panel('Contact info',
      two(field('Small heading', state.contact, 'eyebrow'), field('Title', state.contact, 'title')),
      field('Intro text', state.contact, 'lead', { multiline: true, rows: 3 }),
      field('Email shown on the site', state.contact, 'email'),
      h('h3', {}, 'Links'),
      listEditor(state.contact.links, () => ({ label: 'New link', url: '' }), l => [
        two(field('Label', l, 'label'), field('Link', l, 'url', { placeholder: 'https://...' }))], 'Add link', 'Link')),
  };

  // ---------- tabs ----------
  const editor = $('#editor');
  const tabs = [...document.querySelectorAll('#tabs button')];
  let current = location.hash.slice(1) || 'profile';

  function build() {
    editor.replaceChildren();
    for (const [name, make] of Object.entries(PANELS)) {
      const p = make(); p.id = 'panel-' + name; p.hidden = name !== current; editor.append(p);
    }
  }
  function show(name) {
    if (!$('#panel-' + name)) name = 'profile';
    current = name;
    document.querySelectorAll('.panel').forEach(p => { p.hidden = p.id !== 'panel-' + name; });
    tabs.forEach(t => t.classList.toggle('active', t.dataset.tab === name));
    history.replaceState(null, '', '#' + name);
  }
  tabs.forEach(t => t.addEventListener('click', () => show(t.dataset.tab)));
  build();
  show(current);

  // ---------- save ----------
  async function save() {
    if (!dirty) return;
    saveBtn.disabled = true; setStatus('Saving…');
    try {
      const r = await fetch('/admin/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': CSRF },
        body: JSON.stringify(state),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.error || 'Save failed');
      state = j.site; dirty = false; build(); show(current);   // show the cleaned version the server stored
      setStatus('Saved ✓ - live on your site', 'ok');
    } catch (err) { saveBtn.disabled = false; setStatus(err.message, 'err'); }
  }
  saveBtn.addEventListener('click', save);
  document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); save(); } });

  // ---------- messages ----------
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-delete]'); if (!b) return;
    if (!confirm('Delete this message?')) return;
    const r = await fetch(`/admin/messages/${b.dataset.delete}/delete`, { method: 'POST', headers: { 'X-CSRF-Token': CSRF } });
    if (!r.ok) return setStatus('Could not delete the message', 'err');
    b.closest('.msg-card').remove();
    const left = document.querySelectorAll('.msg-card').length;
    $('#msglist .empty').hidden = left > 0;
    const badge = $('.tabs .badge'); if (badge) { left ? (badge.textContent = left) : badge.remove(); }
  });
})();
