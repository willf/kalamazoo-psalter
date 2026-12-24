// Run with Node 22+ using node --test tests/reading.test.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const vm = require('node:vm');

const scripts = ['reading-plan.js', 'kjv-psalms.js', 'reading.js'].map(filename =>
  new vm.Script(readFileSync(join(__dirname, '../assets', filename), 'utf8'), { filename }));

function beforeMidnight(t, day = '2026-12-31') {
  const now = new Date(day + 'T23:59:59'); // Local time, like the reader's clock.
  t.mock.timers.enable({ apis: ['Date', 'setTimeout'], now: now.getTime() });
  return t.mock.timers;
}

// Run the site's scripts in a fresh tab with just the DOM methods they use.
function openTab(query = '') {
  const elements = new Map();
  function element() {
    return Object.assign(new EventTarget(), {
      parentElement: {}, classList: { add() {} },
      add() {}, append() {}, setAttribute() {}, replaceChildren() {},
    });
  }
  function get(id) {
    if (!elements.has(id)) elements.set(id, element());
    return elements.get(id);
  }
  const location = new URL(query, 'https://example.org/kalamazoo-psalter/');
  const document = Object.assign(new EventTarget(), { getElementById: get, createElement: element });
  const window = new EventTarget();
  let shared;
  const context = vm.createContext({
    Date, setTimeout, clearTimeout, URL, URLSearchParams, location, document, window,
    Option: class {}, navigator: { share(data) { shared = data.url; } },
    history: { replaceState(_state, _title, url) { location.href = url.href; } },
  });
  for (const script of scripts) script.runInContext(context);
  return {
    get, window, document, location,
    share() { get('share-button').dispatchEvent(new Event('click')); return shared; },
    reading() { return [get('date-picker').value, get('reading-title').textContent, location.search]; },
  };
}

test('the shared reading stays fixed while its original Today tab advances', t => {
  const clock = beforeMidnight(t);
  const today = openTab();
  const link = today.share();
  const fixed = openTab(link);
  const expected = ['2026-12-31', 'Psalm 148', '?date=2026-12-31'];
  assert.deepEqual(fixed.reading(), expected);
  clock.tick(1100);
  assert.deepEqual(today.reading(), ['2027-01-01', 'Psalms 149–150', '']);
  assert.deepEqual(fixed.reading(), expected);
  assert.equal(fixed.share(), link);
});

test('a January 1 link keeps the final reading of the 2026 plan over the weekend', t => {
  const clock = beforeMidnight(t, '2027-01-01');
  const fixed = openTab('?date=2027-01-01');
  const today = openTab();
  clock.tick(999);
  assert.deepEqual(today.reading(), ['2027-01-01', 'Psalms 149–150', '']);
  clock.tick(101);
  assert.deepEqual(today.reading(), ['2027-01-02', 'No reading scheduled', '']);
  assert.deepEqual(fixed.reading(), ['2027-01-01', 'Psalms 149–150', '?date=2027-01-01']);
  assert.match(fixed.get('reading-meta').textContent, /^Week 52 of 52 /);
});

for (const event of ['focus', 'pageshow', 'visibilitychange']) {
  test(event + ' after a missed timer respects an explicit date', t => {
    const clock = beforeMidnight(t, '2026-12-24');
    const fixed = openTab('?date=2026-12-24');
    const today = openTab();
    clock.setTime(Date.now() + 2000); // Simulate a suspended tab without running timers.
    for (const tab of [fixed, today]) {
      const target = event === 'visibilitychange' ? tab.document : tab.window;
      target.dispatchEvent(new Event(event));
    }
    assert.deepEqual(today.reading(), ['2026-12-25', 'Psalm 145', '']);
    assert.deepEqual(fixed.reading(), ['2026-12-24', 'Psalm 144', '?date=2026-12-24']);
  });
}

test('Today releases a dated link and follows the calendar into week 1', t => {
  const clock = beforeMidnight(t);
  const tab = openTab('?date=2026-12-31');
  tab.get('today-button').dispatchEvent(new Event('click'));
  assert.equal(tab.location.search, '');
  clock.tick(1100);
  assert.deepEqual(tab.reading(), ['2027-01-01', 'Psalms 149–150', '']);
  assert.match(tab.get('reading-meta').textContent, /^Week 52 of 52 /);
  clock.tick(86400000);
  assert.deepEqual(tab.reading(), ['2027-01-02', 'No reading scheduled', '']);
  clock.tick(2 * 86400000);
  assert.deepEqual(tab.reading(), ['2027-01-04', 'Psalms 1–3', '']);
  assert.match(tab.get('reading-meta').textContent, /^Week 1 of 52 /);
});

test('invalid dates follow Today and individual psalms stay fixed', t => {
  const clock = beforeMidnight(t);
  const invalid = openTab('?date=2026-02-30');
  const psalm = openTab('?psalm=23');
  clock.tick(1100);
  assert.deepEqual(invalid.reading(), ['2027-01-01', 'Psalms 149–150', '']);
  assert.equal(psalm.get('reading-title').textContent, 'Psalm 23');
  assert.equal(psalm.location.search, '?psalm=23');
});
