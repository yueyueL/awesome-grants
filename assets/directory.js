'use strict';

const $ = selector => document.querySelector(selector);
const directory = $('#directory');
const query = $('#query');
const sort = $('#sort');
const filters = $('#filters');
const detail = $('#detail');
const list = $('#list');
const more = $('#more');
const pageSize = 15;
const facets = {
  audience: 'Who can apply',
  support: 'Support',
  type: 'Opportunity type',
  region: 'Region',
  domains: 'Field',
  timing: 'Deadline',
  source: 'Source',
};
const labels = {
  'Students / PhD': 'Students & PhD candidates',
  'Postdocs / ECRs': 'Postdocs & early career',
  'Faculty / PI': 'Faculty & investigators',
  'OSS maintainers': 'Open-source maintainers',
  'Indie builders / microgrants': 'Independent builders',
  'OSS Grants': 'Open source',
  'Travel & Conference Grants': 'Travel & conferences',
  'Research Project Grants': 'Research grants',
  'Startup Program': 'Startup programs',
  'Compute Credits': 'Compute & API access',
  'Fellowships': 'Fellowships',
  'Microgrants': 'Small grants',
  'Prizes & Awards': 'Prizes and awards',
  'Industry PhD Fellowships': 'Industry PhD fellowships',
  'US': 'United States', 'UK': 'United Kingdom', 'EU': 'European Union',
};
const today = new Date().toISOString().slice(0, 10);
const withinMonth = new Date(Date.now() + 30 * 86400000).toISOString().slice(0, 10);
const dateLabel = value => new Date(value + 'T00:00:00').toLocaleDateString('en-GB', {
  year: 'numeric', month: 'short', day: 'numeric',
});
const normalize = value => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const key = url => url.toLowerCase().replace(/^https?:\/\/(www\.)?/, '')
  .replace(/\/+$/, '').replace(/^(fapesp\.br\/\d+)\/.*/, '$1');
let records = [];
let matches = [];
let savedOnly = false;
let message = '';
const compact = matchMedia('(max-width: 800px)');
filters.open = !compact.matches;
compact.onchange = () => { filters.open = !compact.matches; };

function element(tag, css, text) {
  const node = document.createElement(tag);
  if (css) node.className = css;
  if (text) node.textContent = text;
  return node;
}

function icon(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(svg.namespaceURI, 'use');
  use.setAttribute('href', '#' + id);
  svg.setAttribute('aria-hidden', 'true');
  svg.append(use);
  return svg;
}

function link(url, label, css) {
  const a = element('a', css, label);
  a.href = url;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.append(icon('go'));
  return a;
}

function combine(curated, feed) {
  const seen = new Map();
  for (const [data, source] of [[curated, 'Curated'], [feed, 'Funding feeds']]) {
    for (const raw of data) {
      if (!/^https?:\/\//i.test(raw.url)) continue;
      const title = normalize(raw.name).replace(/[^a-z0-9]/g, '');
      const previous = seen.get(key(raw.url)) || (title && seen.get(title));
      if (previous) {
        if (!previous.source.includes(source)) previous.source.push(source);
        continue;
      }
      const g = {...raw, source: [source]};
      seen.set(key(g.url), g);
      if (title) seen.set(title, g);
      for (const url of g.sources || []) {
        if (/^fapesp\.br\/\d+$/.test(key(url))) seen.set(key(url), g);
      }
      if (source === 'Funding feeds') {
        g.closes = raw.deadline;
        g.deadline = raw.deadline_note || (raw.deadline ? dateLabel(raw.deadline) : raw.status === 'apply anytime' ? 'Apply anytime' : 'See notice');
      }
      g.past = g.status === 'closed' || g.closed_months?.includes(Number(today.slice(5,7))) ||
        (g.closes && g.closes < today);
      g.timing = [];
      if (!g.past && g.closes) {
        g.timing.push('Dated cutoff');
        if (g.closes <= withinMonth) g.timing.push('Within 30 days');
      }
      if (!g.past && /rolling|apply anytime/i.test(g.deadline)) g.timing.push('Rolling');
      g.search = normalize([g.name, g.organization, g.description, g.eligibility, g.amount, g.deadline, raw.source,
        ...Object.keys(facets).flatMap(f => (g[f] || []).flatMap(v => [v, labels[v]]))].join(' '));
      records.push(g);
    }
  }
}

function checkbox(field, value, label) {
  const row = element('label');
  const input = element('input');
  input.type = 'checkbox';
  input.name = field;
  input.value = value;
  row.append(input, element('span', '', label));
  return row;
}

function makeFilters() {
  const options = $('#options');
  options.append(checkbox('past', '1', 'Include closed rounds'));
  for (const [field, label] of Object.entries(facets)) {
    const group = element('details');
    group.open = ['audience', 'support', 'type'].includes(field);
    const summary = element('summary', '', label);
    summary.append(icon('down'));
    group.append(summary);
    // Keep a requested facet active even when its entire dataset fails to load.
    const values = [...new Set([...records.flatMap(g => g[field] || []),
      ...new URLSearchParams(location.search || directory.dataset.defaults).getAll(field)])];
    const order = {
      audience: ['Students / PhD', 'Postdocs / ECRs', 'Faculty / PI', 'OSS maintainers', 'Indie builders / microgrants'],
      support: ['Cash', 'Credits', 'In-kind', 'Investment', 'Cryptocurrency'],
    }[field];
    values.sort((a,b) => order ? order.indexOf(a) - order.indexOf(b) : a.localeCompare(b));
    for (const value of values) group.append(checkbox(field, value, labels[value] || value));
    options.append(group);
  }
}

function saveButton(g) {
  const button = element('button', 'bookmark');
  button.append(icon('save'));
  button.setAttribute('aria-pressed', String(bookmarks.has(g.url)));
  button.setAttribute('aria-label', 'Save ' + g.name);
  button.title = bookmarks.has(g.url) ? 'Remove from saved' : 'Save opportunity';
  button.onclick = () => {
    if (bookmarks.has(g.url)) bookmarks.delete(g.url);
    else bookmarks.add(g.url);
    try {
      localStorage.setItem(storageKey, JSON.stringify([...bookmarks]));
    } catch {
      message = 'Storage is disabled. Saved items will last only until you leave this page.';
    }
    updateSavedCount();
    if (savedOnly) render();
    else {
      const replacement = saveButton(g);
      button.replaceWith(replacement);
      replacement.focus({preventScroll: true});
      $('#notice').textContent = message;
    }
  };
  return button;
}

function showRecord(g) {
  const content = $('#record');
  const title = element('h2', '', g.name);
  title.id = 'detail-title';
  content.replaceChildren(element('p', 'org', g.organization), title, element('p', '', g.description));
  const dl = element('dl');
  for (const [term, info] of [
    ['Support', g.support?.join(' + ') || 'See funding notice'],
    ['Amount', g.amount || 'See funder’s terms'],
    ['Timing', g.deadline || 'Check with funder'],
    ['Who can apply', g.eligibility || g.audience?.map(v => labels[v] || v).join(', ')],
    ['Region', g.region?.join(', ')],
    ['Field', g.domains?.join(', ')],
    ['How to apply', g.application],
    ['Source', g.verified ? 'Verified ' + dateLabel(g.verified) :
      g.scraped_at ? 'Collected ' + dateLabel(g.scraped_at.slice(0,10)) + ' · ' + g.source :
      'Curated listing · Check the current call for details'],
  ]) {
    if (info) dl.append(element('dt', '', term), element('dd', '', info));
  }
  content.append(dl, link(g.url, 'Official program page', 'solid'));
  (g.sources || []).forEach((url, i) => content.append(link(url, 'Source ' + (i + 2), 'secondary')));
  detail.showModal();
  detail.scrollTop = 0;
}

function listing(g) {
  const row = element('article', 'listing');
  const tags = element('div', 'tags');
  const type = g.type?.[0];
  const tag = labels[type] || type || 'Funding feed';
  tags.append(element('span', 'tag ' + tag.split(' ')[0].toLowerCase(), tag));
  if (g.past) tags.append(element('span', 'tag closed', 'Closed'));
  tags.append(element('span', 'org', g.organization));
  const heading = element('h3');
  const button = element('button', '', g.name);
  button.onclick = () => showRecord(g);
  heading.append(button);
  const info = element('div', 'meta');
  for (const [id, value] of [
    ['amount', g.amount],
    ['globe', g.region?.join(', ')],
    ['calendar', g.closes ? dateLabel(g.closes) : g.deadline],
  ]) {
    if (!value) continue;
    const item = element('span');
    item.append(icon(id), value);
    info.append(item);
  }
  row.append(tags, saveButton(g), heading, element('p', 'description', g.description), info);
  const actions = element('div', 'actions');
  const details = element('button', '', 'View details');
  details.setAttribute('aria-label', 'View details for ' + g.name);
  details.onclick = button.onclick;
  actions.append(element('span', '', g.support?.join(' + ') || 'Funding notice'), details);
  const official = link(g.url, 'Official site');
  official.setAttribute('aria-label', 'Official site for ' + g.name);
  actions.append(official);
  row.append(actions);
  return row;
}

function addRows() {
  const count = list.children.length;
  list.append(...matches.slice(count, count + pageSize).map(listing));
  more.hidden = list.children.length >= matches.length;
  more.textContent = 'Show more (' + (matches.length - list.children.length) + ' remaining)';
}

function reset() {
  filters.querySelectorAll('input').forEach(input => { input.checked = false; });
  query.value = sort.value = '';
  savedOnly = false;
  render();
}

function chip(text, remove) {
  const button = element('button', '', text);
  button.append(icon('close'));
  button.setAttribute('aria-label', 'Remove ' + text);
  button.onclick = () => { remove(); render(); };
  $('#chips').append(button);
}

function render() {
  const params = new URLSearchParams();
  const selected = {};
  const words = normalize(query.value.trim()).split(/\s+/);
  if (!savedOnly && $('#saved').hasAttribute('aria-current')) {
    $('#saved').removeAttribute('aria-current');
    $('.intro h1').textContent = 'Search opportunities';
  }
  $('#chips').replaceChildren();
  if (query.value) params.set('q', query.value);
  if (sort.value) params.set('sort', sort.value);
  if (savedOnly) {
    params.set('saved', '1');
    chip('Saved only', () => { savedOnly = false; });
  }
  const checked = filters.querySelectorAll('input:checked');
  for (const input of checked) {
    (selected[input.name] ||= []).push(input.value);
    params.append(input.name, input.value);
    chip(input.parentElement.textContent, () => { input.checked = false; });
  }
  if (directory.dataset.defaults && !params.size) params.set('all', '1');
  history.replaceState(null, '', location.pathname + (params.size ? '?' + params : '') + location.hash);
  $('#filter-count').textContent = checked.length ? '(' + checked.length + ')' : '';
  $('.reset').hidden = !checked.length && !query.value && !sort.value && !savedOnly;
  matches = records.filter(g =>
    (!g.past || selected.past || savedOnly) && (!savedOnly || bookmarks.has(g.url)) &&
    words.every(word => g.search.includes(word)) &&
    Object.keys(facets).every(f => !selected[f] || selected[f].some(value => g[f]?.includes(value)))
  );
  const comparators = {
    deadline: (a,b) => (a.closes || '9999').localeCompare(b.closes || '9999'),
    name: (a,b) => a.name.localeCompare(b.name),
    funder: (a,b) => a.organization.localeCompare(b.organization),
    verified: (a,b) => (b.verified || '').localeCompare(a.verified || ''),
  };
  if (comparators[sort.value]) matches.sort(comparators[sort.value]);
  else if (query.value.trim()) matches.sort((a,b) => {
    const score = g => words.filter(w => normalize(g.name).includes(w)).length;
    return score(b) - score(a);
  });
  $('#total').textContent = matches.length + (savedOnly ? ' saved' : '') +
    (matches.length === 1 ? ' opportunity' : ' opportunities');
  $('#notice').textContent = message;
  list.replaceChildren();
  addRows();
  if (!matches.length) {
    const empty = element('div', 'empty');
    const noSaves = savedOnly && !bookmarks.size;
    const clear = element('button', 'solid', noSaves ? 'Explore opportunities' : 'Clear filters');
    clear.onclick = reset;
    empty.append(element('h3', '', noSaves ? 'Your shortlist is empty' : 'No matches found'),
      element('p', '', noSaves ? 'Use the bookmark on any listing to save it in this browser.' :
      'Try fewer keywords or remove a filter. Funding feeds have limited tags.'), clear);
    list.append(empty);
  }
}

async function loadFile(file) {
  const response = await fetch(directory.dataset.base + '/assets/data/' + file + '.json');
  if (!response.ok) throw Error(file);
  const data = await response.json();
  if (!Array.isArray(data.grants)) throw Error(file);
  return data.grants;
}

async function init() {
  const [curated, feed] = await Promise.allSettled([loadFile('grants'), loadFile('grants_live_master')]);
  if (!curated.value && !feed.value) {
    $('#total').textContent = 'Directory unavailable';
    $('#notice').textContent = 'Please reload or ';
    const fallback = element('a', '', 'browse the funder index');
    fallback.href = directory.dataset.base + '/docs/by-organization/';
    $('#notice').append(fallback);
    filters.hidden = true;
    return;
  }
  if (!curated.value || !feed.value) message = (!curated.value ? 'Curated listings' : 'Funding feeds') +
    ' could not load. Showing partial results.';
  combine(curated.value || [], feed.value || []);
  makeFilters();
  const params = new URLSearchParams(location.search || directory.dataset.defaults);
  query.value = params.get('q') || '';
  sort.value = params.get('sort') || '';
  savedOnly = params.get('saved') === '1';
  if (savedOnly) {
    $('#saved').setAttribute('aria-current', 'page');
    $('.intro h1').textContent = 'Saved opportunities';
  }
  filters.querySelectorAll('input').forEach(input => {
    input.checked = params.getAll(input.name).includes(input.value);
    if (input.checked && input.name !== 'past') input.closest('details').open = true;
  });
  more.onclick = () => {
    const first = list.children.length;
    addRows();
    list.children[first]?.querySelector('h3 button').focus({preventScroll: true});
  };
  sort.onchange = filters.onchange = render;
  $('.reset').onclick = reset;
  query.oninput = render;
  $('#search-form').onsubmit = event => {
    event.preventDefault();
    render();
    if (compact.matches) filters.open = false;
    directory.scrollIntoView();
  };
  detail.onclick = event => {
    if (event.target !== detail) return;
    const bounds = detail.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) detail.close();
  };
  render();
}

init();
