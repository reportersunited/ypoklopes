import { defineCollection, z } from 'astro:content';
import { glob, file } from 'astro/loaders';

// One Markdown file per hearing (δικάσιμος). New hearings of the appeal
// get round: "Βʹ βαθμός" and their own numbering.
const hearings = defineCollection({
  loader: glob({ pattern: ['*.md', '!_*.md'], base: './src/content/hearings', generateId: ({ entry }) => entry.replace(/^\d+-/, '').replace(/\.md$/, '') }),
  schema: z.object({
    number: z.number(),
    title: z.string(),
    date: z.coerce.date(),
    round: z.enum(['Αʹ βαθμός', 'Βʹ βαθμός']),
    location: z.string().optional().default(''),
    authors: z.array(z.string()).default([]),
    illustrator: z.string().optional().default(''),
    excerpt: z.string().default(''),
    seoTitle: z.string().optional().default(''),
    seoDescription: z.string().optional().default(''),
    documents: z.array(z.string()).default([]),
    wpSlug: z.string().optional().default(''),
    // The live feed of that day, kept under the text as an expandable block: a file name in src/data/live/ without .json
    live: z.string().optional(),
    // The next hearing, shown as its own block under the text
    next: z.object({
      date: z.coerce.date(),
      time: z.string().default(''),
      place: z.string().default(''),
      note: z.string().default(''),
    }).optional(),
    // true = the text is the first highlights from the courtroom; the full analysis follows later.
    // Remove it (or set false) when the analysis replaces the highlights.
    preliminary: z.boolean().default(false),
    // The red "Σε εξέλιξη" label; shown with a first update unless set to false (e.g. once the day's session is over).
    inProgress: z.boolean().optional(),
    // People who appear for the first time in this hearing. They are added to the People page automatically.
    newPeople: z.array(z.object({
      name: z.string(),
      group: z.enum(['defendants', 'bench', 'prosecution', 'victims-lawyers', 'defence-lawyers', 'witnesses']),
      role: z.string(),
      label: z.string().optional(),
      testified: z.boolean().default(false),
      match: z.array(z.string()).optional(),
    })).default([]),
  }),
});

const people = defineCollection({
  loader: file('./src/data/people.json'),
  schema: z.object({
    name: z.string(),
    group: z.enum(['defendants', 'bench', 'prosecution', 'victims-lawyers', 'defence-lawyers', 'witnesses']),
    role: z.string(),
    label: z.string().optional(),
    latin: z.string().optional(),
    // Rounds this person belongs to (bench members). Others are placed by the hearings they appear in.
    rounds: z.array(z.enum(['Αʹ βαθμός', 'Βʹ βαθμός'])).default([]),
    bio: z.string().optional(),       // longer profile; [words](https://…) links allowed
    short: z.string().optional(),
    avatar: z.string().optional(),
    testified: z.array(z.number()).default([]),
    match: z.array(z.string()),
  }),
});

const documents = defineCollection({
  loader: file('./src/data/documents.json'),
  schema: z.object({
    title: z.string(),
    type: z.string(),
    date: z.string(),
    description: z.string().default(''),
    // A DocumentCloud address, or a file of the site itself (e.g. /docs/name.jpg, put in public/docs/)
    url: z.string(),
    // Related hearings: their numbers in the round given (first round unless it says otherwise).
    round: z.enum(['Αʹ βαθμός', 'Βʹ βαθμός']).default('Αʹ βαθμός'),
    hearings: z.array(z.number()).default([]),
  }),
});

// The SLAPP page: one entry per document, shown from DocumentCloud.
// files: one or two documents shown side by side (e.g. the lawsuit and the court's decision).
// documentcloud: the document's address on documentcloud.org (any form: the www page or the embed link).
const slapps = defineCollection({
  loader: file('./src/data/slapps.json'),
  schema: z.object({
    type: z.string().default(''),          // Εξώδικο, Αγωγή, Απόφαση…
    title: z.string(),
    date: z.string().default(''),         // date received
    plaintiff: z.string().default(''),
    defendants: z.string().default(''),
    description: z.string().default(''),
    files: z.array(z.object({ label: z.string(), documentcloud: z.string().default('') })).min(1).max(2),
    links: z.array(z.object({ title: z.string(), url: z.string().url() })).default([]),
  }),
});

export const collections = { hearings, people, documents, slapps };
