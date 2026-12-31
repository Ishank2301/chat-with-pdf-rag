class SearchError extends Error {}

async function post(path, values) {
  const res = await fetch('/api/' + path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(values)})
    .catch(() => { throw new SearchError("Search service unavailable. Check your connection and retry."); });
  if (!res.ok) {
    const detail = (await res.json().catch(() => ({}))).detail;
    throw new SearchError(typeof detail === 'string' ? detail : 'Service unavailable. Please retry.');
  }
  return res.json().catch(() => { throw new SearchError("Invalid search response. Retry shortly."); });
}
const el = id => document.getElementById(id);
const file = el("file"), text = el("text"), query = el("query");
const status = el("status"), results = el("results"), form = document.querySelector("form");
const reset = () => { results.textContent = "Search to view results."; status.textContent = ""; };
file.onchange = () => { if (file.files.length) text.value = ""; reset(); };
text.oninput = () => { file.value = ""; reset(); };
query.oninput = reset;


async function readPdf(data) {
  const pdf = await import("./pdf.min.mjs");
  pdf.GlobalWorkerOptions.workerSrc = new URL("./pdf.worker.min.mjs",import.meta.url).href;
  const task = pdf.getDocument({data,isEvalSupported:false,useSystemFonts:false});
  try {
    const document = await task.promise;
    if (document.numPages > 150) throw new RangeError();
    const pages = [];
    let size = 0;
    for (let i=1; i<=document.numPages; i++) {
      status.textContent = "Reading page " + i + " of " + document.numPages;
      const page = await document.getPage(i);
      const content = await page.getTextContent();
      const value = content.items.map(item=>item.str).join(" ");
      if ((size += [...value].length) > 500000) throw new RangeError();
      pages.push(value);
      page.cleanup();
    }
    return pages;
  } finally { await task.destroy(); }
}

form.onsubmit = async event => {
  event.preventDefault();
  reset();
  const source = file.files[0];
  const isPDF = source && /\.pdf$/i.test(source.name);
  const label = source ? source.name : "Pasted text";
  for (const field of form.elements) field.disabled = true;
  try {
    let pages = [text.value];
    if (source) {
      if (source.size > 10*1024*1024) throw new RangeError();
      if (!/\.(pdf|md|txt)$/i.test(source.name)) throw Error();
      const data = await source.arrayBuffer();
      pages = isPDF ? await readPdf(data) : [new TextDecoder("utf-8",{fatal:true}).decode(data)];
    }
    if ([...pages[0]].length > 500000) throw new RangeError();
    if (!pages.some(p=>p.trim())) {
      status.textContent = isPDF ? "No selectable text. Run OCR on scanned pages first." : "Provide readable text.";
      return;
    }
    if (!/[\p{L}\p{N}]/u.test(query.value)) {
      status.textContent = "Enter a keyword containing letters or numbers.";
      return;
    }
    const hits = await post("search",{pages,query:query.value});
    results.replaceChildren();
    for (const hit of hits) {
      const quote = document.createElement("blockquote"), citation = document.createElement("cite");
      citation.textContent = label + (isPDF ? " · page " + hit.page : "") + " · passage " + hit.passage;
      quote.append(citation, document.createTextNode(hit.text));
      results.append(quote);
    }
    status.textContent = hits.length + " matching excerpts shown.";
    if (!hits.length) results.textContent = "No matches. Try keywords from this document.";
    if (innerWidth<761) results.parentElement.scrollIntoView({block:"nearest"});
  } catch (error) {
    status.textContent = error instanceof SearchError ? error.message
      : error instanceof RangeError ? "Use at most 10 MiB, 150 pages and 500,000 characters."
      : "Unreadable file. Choose an unlocked PDF or UTF-8 TXT or Markdown.";
  } finally {
    for (const field of form.elements) field.disabled = false;
  }
};
