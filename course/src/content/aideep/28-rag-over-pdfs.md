---
track: aideep
title: "Deep dive 28: RAG over PDFs: extract page by page, rescue tables and scanned pages, and cite the page"
short: RAG over PDFs
sub: The "chat with your PDFs" project, built carefully. Make real PDFs, see what text extraction gets wrong (repeated headers, flattened tables, scanned pages with no text at all), fix each with the right tool, chunk by page and section, retrieve, and answer with citations that name the file and page.
---

:::goals
- extract text from a PDF page by page and remove repeated headers and footers
- recover tables as rows instead of a jumble of words
- detect scanned pages and read them with OCR
- chunk with metadata (file, page, section) so answers can cite a page
- retrieve, answer with page citations, and measure retrieval with a small test set
:::

:::note How the code here runs
The PDFs are generated in the lab with the real `fpdf2` library, then read back with `pypdf`, `pdfplumber` and the Tesseract OCR engine, exactly as you would with PDFs from anywhere else. Retrieval uses BM25 written in a few lines (from [Deep dive 6](#aideep-6)), and the answer step is scripted so the output is repeatable; section 7 shows the swap to embeddings and a real model.
:::

## 1. Why PDFs are harder than text

[Deep dive 6](#aideep-6) built RAG over clean text. Real company knowledge lives in PDFs: manuals, policies, contracts, invoices, scanned forms. A PDF is a **page layout format**, not a text format. It stores instructions like "draw these characters at these coordinates"; there are no paragraphs, no table cells and, for scanned documents, no text at all, only a picture. Most "my PDF chatbot gives wrong answers" problems are extraction problems, not model problems, so this lesson spends most of its time there.

## 2. Make two realistic PDFs

An admin guide with a header and footer on every page, sections, and a table of limits; and a one-page scanned memo, which is only an image.

```run
mkdir -p ~/lab/pdfrag && cd ~/lab/pdfrag
cat > make_pdfs.py <<'EOF'
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
class Guide(FPDF):
    def header(self):
        self.set_font("Helvetica", "I", 8); self.cell(0, 6, "Acme MailArchive 9.2 - Administrator Guide - CONFIDENTIAL", align="C", new_x="LMARGIN", new_y="NEXT")
    def footer(self):
        self.set_y(-12); self.set_font("Helvetica", "I", 8); self.cell(0, 6, f"Page {self.page_no()}", align="C")
pdf = Guide(); pdf.set_auto_page_break(True, 15)
def section(title, paras):
    pdf.set_font("Helvetica", "B", 13); pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for p in paras: pdf.multi_cell(0, 6, p); pdf.ln(2)
pdf.add_page()
section("1. Retention", ["Archived email is kept for 7 years by default.",
    "Administrators can set a different retention period per mailbox under Policies > Retention. Items on legal hold are never deleted, even after the retention period ends."])
section("2. Search", ["Search covers subject, body, attachments and sender. Results are limited to 10,000 items per query.",
    "Searches on mailboxes larger than 50 GB can take several minutes; schedule them outside business hours."])
pdf.add_page()
section("3. System limits", ["The following limits apply to MailArchive 9.2:"])
pdf.set_font("Helvetica", "", 10)
with pdf.table(col_widths=(70, 40, 60)) as t:
    for row in [("Setting", "Limit", "Notes"), ("Maximum attachment size", "150 MB", "larger files are skipped"),
                ("Mailboxes per server", "5,000", "MA01 to MA03"), ("Export job size", "200 GB", "split larger exports"),
                ("Concurrent searches", "25", "per server")]:
        r = t.row()
        for c in row: r.cell(c)
pdf.ln(4)
section("4. Backups", ["Back up the directory database every night. Keep at least 14 daily backups.",
    "Test a restore every quarter; an untested backup is not a backup."])
pdf.output("admin-guide.pdf")
# a scanned memo: the page is a photo of text, with no text layer
img = Image.new("L", (1240, 700), 255); d = ImageDraw.Draw(img)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
lines = ["MEMO - IT Operations", "", "From 1 December 2026 the retention", "period for the Finance department", "is extended to 10 years.", "", "Approved by the Compliance team."]
for i, line in enumerate(lines): d.text((80, 60 + i * 50), line, font=font, fill=0)
img.save("memo.png")
scan = FPDF(); scan.add_page(); scan.image("memo.png", x=10, y=10, w=190); scan.output("finance-memo.pdf")
print("created admin-guide.pdf and finance-memo.pdf")
EOF
python3 make_pdfs.py
ls -l *.pdf | awk '{print $9, $5, "bytes"}'
```

## 3. Extract page by page, and clean up

Always extract **per page** and keep the page number: it is what makes page citations possible. Then look at what you got before you index anything.

```run
cd ~/lab/pdfrag
cat > extract.py <<'EOF'
import collections, re
from pypdf import PdfReader
def pages_of(path):
    return [(i + 1, page.extract_text() or "") for i, page in enumerate(PdfReader(path).pages)]
def clean(pages):
    """Remove lines that repeat on most pages (headers, footers) and page-number lines."""
    counts = collections.Counter(l.strip() for _, t in pages for l in set(t.splitlines()) if l.strip())
    repeated = {l for l, n in counts.items() if n >= max(2, len(pages) * 0.6)}
    out = []
    for no, text in pages:
        keep = [l for l in text.splitlines() if l.strip() and l.strip() not in repeated and not re.fullmatch(r"Page \d+", l.strip())]
        out.append((no, "\n".join(keep)))
    return out, repeated
if __name__ == "__main__":
    for path in ("admin-guide.pdf", "finance-memo.pdf"):
        raw = pages_of(path)
        print(f"{path}: {len(raw)} pages, characters per page: {[len(t) for _, t in raw]}")
    raw = pages_of("admin-guide.pdf")
    print("--- page 2 as extracted (first lines):"); print("\n".join(raw[1][1].splitlines()[:9]))
    cleaned, removed = clean(raw)
    print("--- removed as header/footer:", sorted(removed))
EOF
python3 extract.py
```

Three problems are visible straight away:

- The **header** ("CONFIDENTIAL") is on every page. Indexed as is, it would appear in every chunk and add noise to every search. The cleaner removed it because it repeats on most pages.
- The **table** on page 2 came out as words in a row, with no clear link between a setting and its limit. Ask "what is the maximum attachment size?" and the retriever may find "150 MB" next to the wrong label.
- The **scanned memo** returned **zero characters**: there is no text layer, only an image. A RAG system built on plain extraction would silently ignore the most recent policy change in the whole collection.

## 4. Tables: extract them as rows

`pdfplumber` reads the drawn lines and character positions to rebuild table cells. Turn each row into a self-contained sentence or a Markdown row with its headers, so every chunk that holds a value also holds its label.

```run
cd ~/lab/pdfrag
cat > tables.py <<'EOF'
import pdfplumber
def table_rows(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                header, *rows = table
                for row in rows:
                    out.append((page.page_number, "; ".join(f"{h}: {c}" for h, c in zip(header, row))))
    return out
if __name__ == "__main__":
    for page, line in table_rows("admin-guide.pdf"):
        print(f"page {page}: {line}")
EOF
python3 tables.py
```

Each row now reads like a fact: "Setting: Maximum attachment size; Limit: 150 MB; ...". Indexed this way, the label and the value can never be separated by chunking.

## 5. Scanned pages: detect, then OCR

A page with almost no extractable text but an image on it is almost certainly a scan. Render it to a picture and run **OCR** (optical character recognition). Tesseract is the standard free engine; cloud document services do the same with better accuracy on poor scans, handwriting and forms.

```run
cd ~/lab/pdfrag
cat > ocr.py <<'EOF'
import pdfplumber, pytesseract
def ocr_if_needed(path, min_chars=30):
    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if len(text.strip()) >= min_chars:
                out.append((page.page_number, text, "text layer"))
            else:
                image = page.to_image(resolution=200).original          # render the page as a picture
                out.append((page.page_number, pytesseract.image_to_string(image), "OCR"))
    return out
if __name__ == "__main__":
    for page, text, how in ocr_if_needed("finance-memo.pdf"):
        print(f"page {page} read by {how}:")
        print("\n".join(l for l in text.splitlines() if l.strip()))
EOF
python3 ocr.py
```

The memo is now searchable text. OCR is slower and can misread characters (a 0 for an O, a missing line on a poor scan), so keep the method ("OCR") as metadata: you can show it in answers and give OCR text extra review for important decisions.

## 6. Chunk with metadata, retrieve, answer with page citations

Each chunk carries where it came from: **file, page and section heading**. Chunking by section (rather than every N characters) keeps a rule and its explanation together. Retrieval then returns chunks with their metadata, and the answer cites "file, page".

```run
cd ~/lab/pdfrag
cat > rag.py <<'EOF'
import math, re, collections
import pdfplumber
from extract import clean
from tables import table_rows
from ocr import ocr_if_needed
def chunks_from(path):
    """Text outside tables, cleaned of headers and footers, split by numbered section; tables added as labelled rows."""
    with pdfplumber.open(path) as pdf:
        pages = []
        for page in pdf.pages:
            rest = page
            for t in page.find_tables():
                rest = rest.outside_bbox(t.bbox)                       # drop the table area: rows are indexed separately
            pages.append((page.page_number, rest.extract_text() or ""))
    chunks = []
    for no, text in clean(pages)[0]:
        section, buf = "", []
        for line in text.splitlines():
            if re.match(r"^\d+\. [A-Z]", line):                       # a numbered heading starts a new section
                if buf: chunks.append({"file": path, "page": no, "section": section, "text": " ".join(buf)})
                section, buf = line.strip(), []
            else:
                buf.append(line.strip())
        if buf: chunks.append({"file": path, "page": no, "section": section, "text": " ".join(buf)})
    for no, row in table_rows(path):
        chunks.append({"file": path, "page": no, "section": "3. System limits (table)", "text": row})
    return chunks
CHUNKS = chunks_from("admin-guide.pdf")
for no, text, how in ocr_if_needed("finance-memo.pdf"):
    CHUNKS.append({"file": "finance-memo.pdf", "page": no, "section": f"memo ({how})", "text": " ".join(text.split())})

tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
docs = [tok(c["section"] + " " + c["text"]) for c in CHUNKS]
avg = sum(map(len, docs)) / len(docs); df = collections.Counter(w for d in docs for w in set(d))
def bm25(query, k1=1.5, b=0.75):
    scores = []
    for i, d in enumerate(docs):
        tf = collections.Counter(d); s = 0.0
        for w in set(tok(query)):
            if w in tf:
                idf = math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(d) / avg))
        scores.append((s, i))
    return [(round(s, 2), CHUNKS[i]) for s, i in sorted(scores, reverse=True)[:3] if s > 0]
MIN_SCORE = 4.0            # chosen from measured scores of answerable and unanswerable questions (see below)
def answer(question):
    hits = bm25(question)
    if not hits or hits[0][0] < MIN_SCORE:
        return f"I could not find this in the documents. (best match scored {hits[0][0] if hits else 0}, below {MIN_SCORE})"
    best = hits[0][1]
    return f"{best['text']}  (source: {best['file']}, page {best['page']}, {best['section']})"
if __name__ == "__main__":
    print(f"{len(CHUNKS)} chunks from 2 PDFs")
    for q in ["What is the maximum attachment size?", "How long is email kept for the Finance department?",
              "How many daily backups should we keep?", "What is the price of MailArchive?"]:
        print("Q:", q); print("A:", answer(q))
EOF
python3 rag.py
```

Every answer names the file and page, so a person can open the PDF and check. The Finance question is answered from the **scanned memo**, which plain extraction would have missed entirely; the attachment limit comes from a table **row**, with its label intact. And the question the documents cannot answer gets "could not find", not a guess.

That last behaviour needs a **threshold**. Any question shares a few words with some chunk ("what", "is", "MailArchive"), so the best match always has some score. The value 4.0 was chosen by measuring: every answerable test question below scored above about 4.4 for its best chunk, while questions the documents cannot answer scored about 2 to 3.5. Calibrate such a threshold on your own test questions, including unanswerable ones, and recalibrate when the documents or the retriever change. (A real system would also notice that the memo **overrides** the general 7-year rule for Finance; [Deep dive 20](#aideep-20) covers answer checks like that.)

### Measure retrieval with a tiny test set

Before tuning anything, write down questions with the page that answers them, and measure how often that page is in the top results. Rerun it after every change to extraction or chunking.

```run
cd ~/lab/pdfrag
cat > evaluate.py <<'EOF'
from rag import bm25
TESTS = [("What is the default retention period?", "admin-guide.pdf", 1),
         ("Can items on legal hold be deleted?", "admin-guide.pdf", 1),
         ("How many concurrent searches per server?", "admin-guide.pdf", 2),
         ("What is the largest export job?", "admin-guide.pdf", 2),
         ("How often should we test a restore?", "admin-guide.pdf", 2),
         ("Finance retention from December 2026", "finance-memo.pdf", 1)]
hits = 0
for q, f, p in TESTS:
    found = [(c["file"], c["page"]) for _, c in bm25(q)]
    ok = (f, p) in found; hits += ok
    print(f"{'hit ' if ok else 'MISS'} top-3 for: {q}")
print(f"recall@3: {hits}/{len(TESTS)}")
from rag import answer
for q in ["What is the price of MailArchive?", "Who is the CEO of Acme?"]:      # questions the documents cannot answer
    print("unanswerable:", q, "->", answer(q))
EOF
python3 evaluate.py
```

## 7. With embeddings and a real model

The structure stays the same; two parts get stronger. Retrieval uses **embeddings** in a vector store (often combined with BM25, as hybrid search, [Deep dive 16](#aideep-16)), and the answer step sends the top chunks to a model with instructions to answer only from them and cite `(file, page)`.

Example (not run here: it needs an embedding model, a model API key and network access):

```
context = "\n\n".join(f"[{c['file']}, page {c['page']}] {c['text']}" for c in hits)
system = ("Answer only from the context. Cite every fact as (file, page). "
          "If the context does not contain the answer, say you could not find it.")
reply = client.messages.create(model=os.environ["MODEL"], max_tokens=400, system=system,
            messages=[{"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}])
```

For harder PDFs (multi-column layouts, forms, complex tables, charts), dedicated document parsers do much of this lesson's work for you: open-source options such as PyMuPDF, Unstructured and Docling, and cloud document-intelligence services. Whatever you choose, keep the habits from this lesson: inspect the extracted text, keep page metadata, treat tables and scans as special cases, and measure retrieval with a test set.

## Common misconceptions

- "The model reads the PDF." Your code extracts text from it; the model only sees what extraction produced.
- "Text extraction is solved." Headers, columns, tables and scans all break it; always look at the output.
- "Bigger chunks are safer." They dilute retrieval and still split tables; chunk by section and keep table rows whole.
- "If the answer is not in the documents, the model will say so." Only if you instruct it, check it, and give it an easy way to say "not found".

## Practice (answers below)

1. Your PDF chatbot answers questions about page 1 well but never finds anything in the appendix. What do you check first?
2. A table gives "Limit" values but retrieved chunks show numbers without labels. How do you fix it?
3. Why store the extraction method ("text layer" or "OCR") with each chunk?

:::recap
- PDFs store layout, not text: extract per page, inspect, and remove repeated headers and footers.
- Rebuild tables as labelled rows; detect scanned pages (almost no text) and OCR them.
- Chunk by section with file, page and section metadata so answers can cite pages.
- Retrieve (BM25, embeddings or both), answer only from retrieved chunks, cite (file, page), and say "not found" when it is not there.
- Measure retrieval with a small question set (recall@k) after every change.
:::

:::note Answers
1. The extraction of those pages: print the text per page. Appendices are often scanned or image-only (OCR needed), or use a layout the extractor scrambles. 2. Extract the table separately (for example with pdfplumber) and index each row with its column headers as one chunk. 3. OCR text can contain misread characters; knowing the source lets you show lower confidence, send important answers for review, or re-OCR with a better engine.
:::

```quiz
? A page returns almost no text from extraction but contains an image. What is it most likely?
+ A scanned page with no text layer; it needs OCR
- An empty page
- A corrupted PDF
- A table
! Scans store a picture of text, so extraction finds nothing.

? Why keep the page number with every chunk?
+ So answers can cite (file, page) and people can check them
- To make the embeddings smaller
- PDFs require it
- To speed up OCR
! Citations are what make a document assistant trustworthy.

? Why remove lines that repeat on most pages?
+ Headers and footers would otherwise appear in every chunk and add noise to retrieval
- They contain secrets
- They break OCR
- They are always wrong
! Repeated boilerplate matches many queries and pushes real content down.

? What does recall@3 measure in this lesson?
- How many answers were correct
+ How often the page that answers a question is among the top 3 retrieved chunks
- How fast retrieval is
- How many chunks there are
! If the right page is not retrieved, no model can answer from it.
```
