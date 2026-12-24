'use strict';

const DAY = 24 * 60 * 60 * 1000;
const WEEK = 7 * DAY;
const MIN_DATE = '0002-01-01';
const MAX_DATE = '9999-12-31';
const dateFormatter = new Intl.DateTimeFormat('en-US', {
  weekday: 'long', month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC',
});

// Treat dates as calendar days in UTC so daylight-saving transitions cannot
// move the reading into a neighboring day or week. "Today" is local to the reader.
function dateKey(date) {
  return date.toISOString().slice(0, 10);
}

function parseDate(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value < MIN_DATE || value > MAX_DATE) return null;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isNaN(date.getTime()) || dateKey(date) !== value ? null : date;
}

function parsePsalm(value) {
  if (!/^\d{1,3}$/.test(value || '')) return null;
  const psalm = Number(value);
  return psalm >= 1 && psalm <= KJV_PSALMS.length ? psalm : null;
}

function localToday() {
  const now = new Date();
  const year = String(now.getFullYear()).padStart(4, '0');
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return parseDate(`${year}-${month}-${day}`);
}

function addDays(date, days) {
  return new Date(date.getTime() + days * DAY);
}

function firstMonday(year) {
  const first = new Date(`${String(year).padStart(4, '0')}-01-01T00:00:00Z`);
  return addDays(first, (8 - first.getUTCDay()) % 7);
}

function readingForDate(date) {
  const weekday = date.getUTCDay();
  if (weekday === 0 || weekday === 6) return null;

  // A reading week belongs to the year of its Monday, including the days
  // which cross a calendar-year boundary. This matches generate_psalter.py.
  const monday = addDays(date, 1 - weekday);
  const year = monday.getUTCFullYear();
  const start = firstMonday(year);
  const lastDay = new Date(`${String(year).padStart(4, '0')}-12-31T00:00:00Z`);
  const weekCount = Math.floor((lastDay - start) / WEEK) + 1;
  const index = Math.floor((monday - start) / WEEK);
  const secondPass = weekCount === 53 ? PSALTER_PLAN.weeks27 : PSALTER_PLAN.weeks26;
  const groups = index < 26 ? PSALTER_PLAN.weeks26[index] : secondPass[index - 26];

  let reference;
  if (weekday === 3) {
    const stanza = index % 22;
    reference = `119:${stanza * 8 + 1}-${stanza * 8 + 8}`;
  } else {
    const dayIndex = weekday < 3 ? weekday - 1 : weekday - 2;
    reference = groups[dayIndex];
  }
  return { year, week: index + 1, weekCount, reference };
}

function readingTitle(reference) {
  const name = reference.includes('-') && !reference.includes(':') ? 'Psalms' : 'Psalm';
  return `${name} ${reference.replace('-', '–')}`;
}

function readingSections(reference) {
  if (reference.includes(':')) {
    const [chapter, range] = reference.split(':');
    const [start, end] = range.split('-').map(Number);
    return [{ psalm: Number(chapter), start, end }];
  }
  const [start, end = start] = reference.split('-').map(Number);
  return Array.from({ length: end - start + 1 }, (_, index) => {
    const psalm = start + index;
    return { psalm, start: 1, end: KJV_PSALMS[psalm - 1].verses.length };
  });
}

function passageSection({ psalm, start, end }, showHeading) {
  const section = document.createElement('section');
  section.className = 'psalm';
  const chapter = KJV_PSALMS[psalm - 1];
  if (showHeading) {
    const heading = document.createElement('h3');
    heading.textContent = `Psalm ${psalm}`;
    section.append(heading);
  }
  if (start === 1 && chapter.superscription) {
    const superscription = document.createElement('p');
    superscription.className = 'psalm-superscription';
    superscription.innerHTML = chapter.superscription;
    section.append(superscription);
  }

  const verses = document.createElement('ol');
  verses.className = 'verses';
  verses.start = start;
  verses.setAttribute('aria-label', `Psalm ${psalm}, verses ${start} through ${end}`);
  for (let verse = start; verse <= end; verse++) {
    const entry = chapter.verses[verse - 1];
    const item = document.createElement('li');
    item.className = 'verse';
    item.value = verse;
    if (entry.breakBefore) item.classList.add('stanza-break');
    if (entry.heading) {
      const heading = document.createElement('span');
      heading.className = 'stanza-heading';
      heading.innerHTML = entry.heading;
      item.append(heading);
    }
    const number = document.createElement('span');
    number.className = 'verse-number';
    number.setAttribute('aria-hidden', 'true');
    number.textContent = verse;
    const words = document.createElement('p');
    words.className = 'verse-text';
    for (const text of entry.lines) {
      const line = document.createElement('span');
      line.className = text ? 'poetry-line' : 'poetry-break';
      // The importer escapes Scripture text and supplies only formatting markup.
      line.innerHTML = text;
      words.append(line);
    }
    item.append(number, words);
    verses.append(item);
  }
  section.append(verses);
  return section;
}

function adjacentReading(date, direction) {
  let next = addDays(date, direction);
  while (next.getUTCDay() === 0 || next.getUTCDay() === 6) next = addDays(next, direction);
  return parseDate(dateKey(next));
}

const picker = document.getElementById('date-picker');
const psalmPicker = document.getElementById('psalm-picker');
for (let psalm = 1; psalm <= KJV_PSALMS.length; psalm++) {
  psalmPicker.add(new Option(`Psalm ${psalm}`, psalm));
}
const dateHeading = document.getElementById('reading-date');
const readingMeta = document.getElementById('reading-meta');
const title = document.getElementById('reading-title');
const passage = document.getElementById('passage');
const previousButton = document.getElementById('previous-reading');
const nextButton = document.getElementById('next-reading');
const todayButton = document.getElementById('today-button');
const shareButton = document.getElementById('share-button');
const shareFeedback = document.getElementById('share-feedback');
const shareStatus = document.getElementById('share-status');
const shareInput = document.getElementById('share-url');
const shareLabel = document.getElementById('share-url-label');

const parameters = new URLSearchParams(location.search);
const initialDate = parseDate(parameters.get('date') || '');
let selectedDate = initialDate || localToday();
let selectedPsalm = parsePsalm(parameters.get('psalm'));
let followingToday = false;
let midnightTimer;

function scheduleMidnight() {
  clearTimeout(midnightTimer);
  if (!followingToday) return;
  const now = new Date();
  const midnight = new Date(now);
  midnight.setHours(24, 0, 0, 0);
  midnightTimer = setTimeout(refreshToday, midnight - now + 50);
}

function refreshToday() {
  if (!followingToday) return;
  const today = localToday();
  if (dateKey(today) !== dateKey(selectedDate)) render(today, { changeAddress: true });
  else scheduleMidnight();
}

function updateAddress(date, psalm) {
  if (location.protocol !== 'https:' && location.protocol !== 'http:') return;
  const address = new URL(location.href);
  address.searchParams.delete('date');
  address.searchParams.delete('psalm');
  if (psalm) address.searchParams.set('psalm', psalm);
  else if (dateKey(date) !== dateKey(localToday())) address.searchParams.set('date', dateKey(date));
  history.replaceState(null, '', address);
}

function render(date, { psalm = null, changeAddress = false, fixedDate = false } = {}) {
  selectedDate = date;
  selectedPsalm = psalm;
  followingToday = !fixedDate && !psalm && dateKey(date) === dateKey(localToday());
  picker.value = dateKey(date);
  psalmPicker.value = psalm ? String(psalm) : '';
  dateHeading.parentElement.hidden = Boolean(psalm);
  dateHeading.dateTime = dateKey(date);
  dateHeading.textContent = dateFormatter.format(date);
  previousButton.disabled = !adjacentReading(date, -1);
  nextButton.disabled = !adjacentReading(date, 1);
  shareFeedback.hidden = true;
  passage.replaceChildren();

  const reading = psalm ? { reference: String(psalm) } : readingForDate(date);
  if (reading) {
    readingMeta.textContent = psalm ? 'King James Version' : `Week ${reading.week} of ${reading.weekCount} · King James Version`;
    title.textContent = readingTitle(reading.reference);
    const sections = readingSections(reading.reference);
    for (const section of sections) passage.append(passageSection(section, sections.length > 1));
  } else {
    readingMeta.textContent = '';
    title.textContent = 'No reading scheduled';
  }
  if (changeAddress) updateAddress(date, psalm);
  scheduleMidnight();
}

previousButton.addEventListener('click', () => {
  const date = adjacentReading(selectedDate, -1);
  if (date) render(date, { changeAddress: true });
});
nextButton.addEventListener('click', () => {
  const date = adjacentReading(selectedDate, 1);
  if (date) render(date, { changeAddress: true });
});
picker.addEventListener('change', () => {
  const date = parseDate(picker.value);
  if (date) render(date, { changeAddress: true });
  else picker.value = dateKey(selectedDate);
});
todayButton.addEventListener('click', () => render(localToday(), { changeAddress: true }));
psalmPicker.addEventListener('change', () => {
  render(selectedDate, { psalm: parsePsalm(psalmPicker.value), changeAddress: true });
});

// Suspended tabs may miss their timer; catch up as soon as the reader returns.
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) refreshToday();
});
window.addEventListener('focus', refreshToday);
window.addEventListener('pageshow', refreshToday);

shareButton.addEventListener('click', async () => {
  const url = new URL(location.href);
  url.hash = '';
  url.searchParams.delete('date');
  url.searchParams.delete('psalm');
  if (selectedPsalm) url.searchParams.set('psalm', selectedPsalm);
  else url.searchParams.set('date', dateKey(selectedDate));
  const shareData = {
    title: 'Kalamazoo Psalter',
    text: selectedPsalm ? title.textContent : `${title.textContent} — ${dateFormatter.format(selectedDate)}`,
    url: url.href,
  };
  if (navigator.share) {
    try {
      await navigator.share(shareData);
      return;
    } catch (error) {
      if (error.name === 'AbortError') return;
    }
  }
  shareInput.hidden = true;
  shareLabel.hidden = true;
  try {
    await navigator.clipboard.writeText(url.href);
    shareStatus.textContent = 'Link copied.';
    shareFeedback.hidden = false;
  } catch {
    shareStatus.textContent = 'Copy the link to share this reading.';
    shareInput.value = url.href;
    shareFeedback.hidden = false;
    shareInput.hidden = false;
    shareLabel.hidden = false;
    shareInput.focus();
    shareInput.select();
  }
});

// A shared date stays fixed even when opened on that day.
render(selectedDate, { psalm: selectedPsalm, fixedDate: initialDate !== null });
