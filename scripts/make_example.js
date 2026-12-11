// Example Word file reporters fill in for each hearing. Converted to the site's Markdown by docx_to_hearing.py.
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  HeadingLevel, ExternalHyperlink, ImageRun, LevelFormat, AlignmentType,
} = require('docx');

const FONT = 'Arial';
const GREY = '666666';
const CONTENT = 9638; // A4 width 11906 minus 2 cm margins
const border = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const borders = { top: border, bottom: border, left: border, right: border };

const t = (text, o = {}) => new TextRun({ text, font: FONT, ...o });
const p = (children, o = {}) => new Paragraph({ children: Array.isArray(children) ? children : [t(children)], spacing: { after: 160, line: 300 }, ...o });
const link = (text, url) => new ExternalHyperlink({ link: url, children: [new TextRun({ text, style: 'Hyperlink', font: FONT })] });
const note = (text) => p([t(text, { color: GREY, size: 19, italics: true })], { spacing: { after: 120 } });
const bullet = (children) => new Paragraph({ children, numbering: { reference: 'bullets', level: 0 }, spacing: { after: 80, line: 280 } });

function cell(text, width, head = false, label = false) {
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA },
    shading: head ? { fill: '1F1F1F', type: ShadingType.CLEAR, color: 'auto' } : label ? { fill: 'F2F2F2', type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    children: (Array.isArray(text) ? text : [text]).map((x) => new Paragraph({ children: [t(x, head ? { bold: true, color: 'FFFFFF', size: 20 } : label ? { bold: true, size: 20 } : { size: 21 })] })),
  });
}

const fields = [
  ['Αριθμός δικασίμου', '3'],
  ['Βαθμός', 'Εφετείο'],
  ['Ημερομηνία', '29.1.2027'],
  ['Τίτλος', '[ΔΕΙΓΜΑ] «Το λογισμικό δεν αγοράζεται από ιδιώτη»: η κατάθεση του πρώην στελέχους'],
  ['Περίληψη (κάτω από τον τίτλο)', 'Ένα πρώην στέλεχος εταιρείας κυβερνοασφάλειας κατέθεσε για το πώς πωλείται ένα κατασκοπευτικό λογισμικό, ενώ η υπεράσπιση αμφισβήτησε την πραγματογνωμοσύνη.'],
  ['Ρεπορτάζ', 'Θοδωρής Χονδρόγιαννος, Νικόλας Λεοντόπουλος'],
  ['Τόπος (προαιρετικό)', 'Εφετείο Αθηνών, αίθουσα 2'],
  ['Τίτλος για τη Google (προαιρετικό)', 'Εφετείο #3: Πώς πωλείται ένα κατασκοπευτικό λογισμικό'],
  ['Περιγραφή για τη Google (προαιρετικό)', 'Πρώην στέλεχος εταιρείας κυβερνοασφάλειας κατέθεσε στο Εφετείο για τη δίκη των υποκλοπών.'],
  ['Πρώτη ενημέρωση από την αίθουσα (Ναι / Όχι)', 'Όχι'],
  ['Έγγραφα DocumentCloud (προαιρετικό)', 'https://www.documentcloud.org/documents/25895074-dike-predator-to-kleterio-thespisma-eggrapho/'],
];
const fieldTable = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [3200, 6438],
  rows: [new TableRow({ tableHeader: true, children: [cell('Πεδίο', 3200, true), cell('Τιμή', 6438, true)] }),
    ...fields.map(([k, v]) => new TableRow({ children: [cell(k, 3200, false, true), cell(v, 6438)] }))],
});

const peopleCols = [2500, 2300, 3638, 1200];
const people = [
  ['Ανδρέας Κωνσταντίνου', 'Μάρτυρες', 'Πρώην στέλεχος εταιρείας κυβερνοασφάλειας· μάρτυρας κατηγορίας.', 'Ναι'],
  ['Δήμητρα Ρήγα', 'Συνήγοροι υπεράσπισης', 'Συνήγορος υπεράσπισης στο Εφετείο.', 'Όχι'],
];
const peopleTable = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: peopleCols,
  rows: [new TableRow({ tableHeader: true, children: ['Όνομα', 'Ομάδα', 'Ρόλος (μία πρόταση)', 'Κατέθεσε;'].map((h, i) => cell(h, peopleCols[i], true)) }),
    ...people.map((r) => new TableRow({ children: r.map((v, i) => cell(v, peopleCols[i])) }))],
});

const img = fs.readFileSync('aithousa.jpg');

const doc = new Document({
  creator: 'Reporters United',
  title: 'Πρότυπο δικασίμου',
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 40, bold: true }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: 'B0241A' }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
    ],
  },
  numbering: { config: [{ reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    children: [
      new Paragraph({ heading: HeadingLevel.TITLE, children: [t('Πρότυπο δικασίμου')] }),
      note('Παρατηρητήριο υποκλοπών · Reporters United. Αντέγραψε αυτό το αρχείο για κάθε νέα δικάσιμο και άλλαξε τα κείμενα. Το δείγμα είναι φανταστικό.'),
      bullet([t('Συμπλήρωσε τους πίνακες 1 και 2. Ό,τι είναι «προαιρετικό» μπορεί να μείνει κενό.', { size: 20 })]),
      bullet([t('Στο κείμενο, κάθε βασικό σημείο ξεκινά με 1️⃣ 2️⃣ 3️⃣ … (μετά το 🔟: 1️⃣1️⃣, 1️⃣2️⃣). Οι υπόλοιπες παράγραφοι γράφονται χωρίς emoji.', { size: 20 })]),
      bullet([t('Σύνδεσμοι: κανονικοί σύνδεσμοι του Word (Ctrl+K / Cmd+K). Έντονα και πλάγια όπως πάντα.', { size: 20 })]),
      bullet([t('Εικόνα: βάλ’ την μέσα στο κείμενο και ακριβώς από κάτω μια γραμμή που ξεκινά με «Λεζάντα:».', { size: 20 })]),
      bullet([t('Βίντεο YouTube ή ανάρτηση X / Instagram: επικόλλησε τον σύνδεσμο σε δική του γραμμή.', { size: 20 })]),

      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [t('1. Στοιχεία')] }),
      fieldTable,

      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [t('2. Νέα πρόσωπα')] }),
      note('Μόνο όσοι εμφανίζονται για πρώτη φορά στη δίκη. Ομάδα: Μάρτυρες, Δικαστική έδρα, Εισαγγελία, Συνήγοροι θυμάτων, Συνήγοροι υπεράσπισης ή Κατηγορούμενοι. Αν δεν είσαι σίγουρος, άφησε τον πίνακα κενό: ο έλεγχος γίνεται και κατά τη μετατροπή.'),
      peopleTable,

      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [t('3. Κείμενο')] }),
      p([t('1️⃣ Στις 29.1.2027 κατέθεσε ο Ανδρέας Κωνσταντίνου, πρώην στέλεχος εταιρείας κυβερνοασφάλειας. Ο μάρτυρας εργάστηκε στον κλάδο για '), t('12 χρόνια', { bold: true }), t('.')]),
      p('2️⃣ Ο κ. Κωνσταντίνου εξήγησε ότι ένα κατασκοπευτικό λογισμικό σαν το Predator πωλείται με άδεια εξαγωγής, που εκδίδεται για συγκεκριμένο πελάτη.'),
      p('«Το λογισμικό δεν αγοράζεται από ιδιώτη. Χρειάζεται άδεια, και η άδεια γράφει ποιος είναι ο πελάτης», είπε ο μάρτυρας.'),
      p([t('3️⃣ Κατά τον μάρτυρα, μια τέτοια άδεια κοστίζει από '), t('1 έως 8 εκατομμύρια ευρώ', { italics: true }), t(', ανάλογα με τον αριθμό των συσκευών που μπορούν να παρακολουθούνται ταυτόχρονα.')]),
      p('4️⃣ Η συνήγορος υπεράσπισης Δήμητρα Ρήγα αμφισβήτησε την εμπειρία του μάρτυρα. Η κ. Ρήγα ρώτησε αν ο ίδιος είχε δει ποτέ σύμβαση για το Predator.'),
      p('🗣️ «Όχι αυτή τη σύμβαση. Αλλά δεκάδες ίδιες», απάντησε ο κ. Κωνσταντίνου.'),
      p([t('5️⃣ Ο συνήγορος θυμάτων Ζαχαρίας Κεσσές ζήτησε να αναγνωστεί το σημείο του '), link('Κλητήριου Θεσπίσματος', 'https://www.documentcloud.org/documents/25895074-dike-predator-to-kleterio-thespisma-eggrapho/'), t(' που αφορά την Krikel.')]),
      new Paragraph({ spacing: { before: 120, after: 60 }, children: [new ImageRun({ type: 'jpg', data: img, transformation: { width: 600, height: 375 }, altText: { title: 'Η αίθουσα', description: 'Η αίθουσα του Εφετείου πριν από τη δικάσιμο', name: 'aithousa' } })] }),
      p([t('Λεζάντα: Η αίθουσα 2 του Εφετείου Αθηνών. Φωτογραφία: Reporters United', { color: GREY, size: 19 })]),
      p('6️⃣ Η εισαγγελέας ανέφερε τρία στοιχεία που θα εξεταστούν στις επόμενες δικασίμους:'),
      bullet([t('τα τιμολόγια που κατατέθηκαν στη 2η δικάσιμο του Εφετείου,')]),
      bullet([t('τις άδειες εξαγωγής του λογισμικού,')]),
      bullet([t('τις καταθέσεις των θυμάτων στον πρώτο βαθμό.')]),
      p('7️⃣ Ο κατηγορούμενος Γιάννης Λαβράνος ήταν παρών. Δεν έκανε δήλωση.'),
      p([t('8️⃣ Ο Ταλ Ντίλιαν εκπροσωπήθηκε από τους συνηγόρους του. Για τη θέση του στον πρώτο βαθμό, δείτε τη '), link('δικάσιμο #10', 'https://ypoklopes.gr/paratiritirio/dikasimos-10-to-senario-ntilian-gia-tin-polisi-tou-predator-stin-elliniki-kyvernisi/'), t('.')]),
      p([link('https://x.com/reporters_gr/status/1897208002605645975', 'https://x.com/reporters_gr/status/1897208002605645975')]),
      p('9️⃣ Η δικάσιμος διήρκεσε 6 ώρες, από τις 9:00 έως τις 15:00.'),
      p('🔟 Το δικαστήριο απέρριψε αίτημα της υπεράσπισης για αναβολή.'),
      p([t('1️⃣1️⃣ Η έρευνα του Reporters United για τις υποκλοπές βρίσκεται '), link('εδώ', 'https://www.reportersunited.gr/tag/ypoklopes/'), t('.')]),
      p('Επόμενη δικάσιμος: 5.2.2027, ώρα 9:00, Εφετείο Αθηνών.'),
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => fs.writeFileSync('Πρότυπο δικασίμου.docx', buf));
