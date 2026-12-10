import { getCollection, type CollectionEntry } from 'astro:content';
import site from '../data/site.json';

export type Hearing = CollectionEntry<'hearings'>;
export type Person = CollectionEntry<'people'>;

const ROUND_ORDER = { 'Αʹ βαθμός': 0, 'Βʹ βαθμός': 1 } as const;

/** All hearings, oldest first (round, then number). */
export async function hearings(): Promise<Hearing[]> {
  const all = await getCollection('hearings');
  return all.sort((a, b) => ROUND_ORDER[a.data.round] - ROUND_ORDER[b.data.round] || a.data.number - b.data.number);
}

export type PersonData = Person['data'] & { testifiedIn: string[] };
export type PersonItem = { id: string; data: PersonData };

const LATIN: Record<string, string> = { α: 'a', β: 'v', γ: 'g', δ: 'd', ε: 'e', ζ: 'z', η: 'i', θ: 'th', ι: 'i', κ: 'k', λ: 'l', μ: 'm', ν: 'n', ξ: 'x', ο: 'o', π: 'p', ρ: 'r', σ: 's', ς: 's', τ: 't', υ: 'y', φ: 'f', χ: 'ch', ψ: 'ps', ω: 'o' };
/** "Μαρία Παπαδοπούλου" → "maria-papadopoulou" (used for the #anchor on the People page). */
export const slugify = (name: string) =>
  name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
    .replace(/ου/g, 'ou').replace(/αυ/g, 'av').replace(/ευ/g, 'ev').replace(/(^|\s)μπ/g, '$1b').replace(/(^|\s)ντ/g, '$1d').replace(/(^|\s)γκ/g, '$1g')
    .split('').map((c) => LATIN[c] ?? c).join('')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/** The part of a surname that stays the same in Greek cases: Λαβράνος → Λαβράν (matches Λαβράνου, Λαβράνο). */
export function surnameStem(name: string) {
  const last = name.trim().split(/\s+/).pop() ?? name;
  const two = /(ος|ός|ης|ής|ας|άς|ές|ες)$/.exec(last);
  const stem = two ? last.slice(0, -2) : last.endsWith('ς') ? last.slice(0, -1) : last;
  return stem.length >= 4 ? stem : last;
}

/** Everyone on the People page: the list in people.json plus the newPeople of each hearing. */
export async function allPeople(): Promise<PersonItem[]> {
  const hs = await hearings();
  const r1 = (n: number) => hs.find((h) => h.data.number === n && h.data.round === 'Αʹ βαθμός');
  const list: PersonItem[] = (await getCollection('people')).map((p) => ({
    id: p.id,
    data: { ...p.data, testifiedIn: p.data.testified.map((n) => r1(n)?.id).filter((x): x is string => !!x) },
  }));
  for (const h of hs) {
    for (const np of h.data.newPeople) {
      const id = slugify(np.name);
      const known = list.find((p) => p.id === id || p.data.name === np.name);
      if (known) {
        if (np.testified && !known.data.testifiedIn.includes(h.id)) known.data.testifiedIn.push(h.id);
        if (known.data.group === 'bench' && !known.data.rounds.includes(h.data.round)) known.data.rounds.push(h.data.round);
        continue;
      }
      list.push({
        id,
        data: {
          name: np.name, group: np.group, role: np.role, label: np.label, testified: [],
          rounds: np.group === 'bench' ? [h.data.round] : [],
          testifiedIn: np.testified ? [h.id] : [], match: np.match ?? [surnameStem(np.name)],
        },
      });
    }
  }
  return list;
}

/** People named in a hearing's text, or who testified in it. */
export function peopleIn(h: Hearing, people: PersonItem[]): PersonItem[] {
  const body = h.body ?? '';
  return people.filter((p) => p.data.match.some((m) => body.includes(m)) || p.data.testifiedIn.includes(h.id));
}

export const GROUPS: Record<Person['data']['group'], string> = {
  defendants: 'Κατηγορούμενοι',
  bench: 'Δικαστική έδρα',
  prosecution: 'Εισαγγελία Αρείου Πάγου',
  'victims-lawyers': 'Συνήγοροι θυμάτων παρακολούθησης',
  'defence-lawyers': 'Συνήγοροι υπεράσπισης',
  witnesses: 'Μάρτυρες',
};

const fmt = new Intl.DateTimeFormat('el-GR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Europe/Athens' });
const fmtShort = new Intl.DateTimeFormat('el-GR', { day: 'numeric', month: 'short', timeZone: 'Europe/Athens' });
export const dateLong = (d: Date) => fmt.format(d);
const fmtDay = new Intl.DateTimeFormat('el-GR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Europe/Athens' });
/** "Δευτέρα 16 Φεβρουαρίου 2026" */
export const dateDay = (d: Date) => fmtDay.format(d).replace(',', '');
export const dateShort = (d: Date) => fmtShort.format(d).replace('.', '');
export const iso = (d: Date) => d.toISOString().slice(0, 10);

export const hearingUrl = (h: Hearing) => `/paratiritirio/${h.id}/`;
export const initials = (name: string) => name.split(/\s+/).filter(Boolean).map((w) => w[0]).slice(0, 2).join('');

const escHtml = (t: string) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
/** Plain text with [words](https://…) links → safe HTML. */
export const linkify = (t: string) =>
  escHtml(t).replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, w, u) => `<a href="${u.replace(/"/g, '&quot;')}" rel="noopener">${w}</a>`);

export type Upcoming = { date: string; time: string; place: string; note: string };
/**
 * The next hearing shown in the floating badge and on the homepage:
 * the "next" entry in site.json if its date is filled in, otherwise the "next" field of the latest hearing.
 * null when no date is known (the badge then shows site.nextHearingNote).
 */
export async function upcoming(): Promise<Upcoming | null> {
  const manual = (site as any).next;
  if (manual?.date) return { date: manual.date, time: manual.time || '', place: manual.place || '', note: manual.note || '' };
  const all = await hearings();
  const latest = all[all.length - 1];
  const n = latest?.data.next;
  return n ? { date: iso(n.date), time: n.time, place: n.place, note: n.note } : null;
}

/** The two rounds, appeal first. `key` is used in tab ids and URL hashes (#vathmos-b). */
export const ROUNDS = [
  { round: 'Βʹ βαθμός', key: 'b', court: 'Τριμελές Εφετείο Πλημμελημάτων Αθηνών' },
  { round: 'Αʹ βαθμός', key: 'a', court: 'Μονομελές Πλημμελειοδικείο Αθηνών' },
] as const;
export type Round = (typeof ROUNDS)[number]['round'];

/** Defendants are in both rounds; bench members in the rounds they sat in. */
export const keyFaces = (people: PersonItem[], round: Round) => ({
  defendants: people.filter((p) => p.data.group === 'defendants'),
  bench: people.filter((p) => p.data.group === 'bench' && p.data.rounds.includes(round)),
});

/** Attributes for a round's tab panel inside <RoundTabs>. */
export const panel = (key: 'a' | 'b') => ({ role: 'tabpanel', id: `panel-${key}`, 'aria-labelledby': `vathmos-${key}`, tabindex: '-1' });

/** People groups not shown on the People page yet (site.json → hiddenGroups). Remove a group there to show it. */
export const isShown = (p: PersonItem) => !(site.hiddenGroups ?? []).includes(p.data.group);
