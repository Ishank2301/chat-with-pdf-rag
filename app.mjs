import {search} from "./search.mjs";
const el = id => document.getElementById(id);
const file = el("file"), text = el("text"), query = el("query");
const status = el("status"), results = el("results"), form = document.querySelector("form");
const reset = () => { results.textContent = "Search to view results."; status.textContent = ""; };
file.onchange = () => { if (file.files.length) text.value = ""; reset(); };
text.oninput = () => { file.value = ""; reset(); };
query.oninput = reset;
el("example").onclick = () => {
  file.value = "";
  text.value = "The library opens at 10 am on weekdays. It closes at 8 pm on Friday and 6 pm on all other weekdays. The building is closed on weekends.";
  query.value = "What time on Friday?";
  form.requestSubmit();
};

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
      if ((size += value.length) > 500000) throw new RangeError();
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
    if (pages[0]?.length > 500000) throw new RangeError();
    if (!pages.some(p=>p.trim())) {
      status.textContent = "Provide readable text or a PDF with selectable text.";
      return;
    }
    const hits = search(pages,query.value);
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
    status.textContent = error instanceof RangeError ? "Document exceeds a size limit. Choose a smaller file."
      : "Could not read the file. Use an unlocked text PDF or UTF-8 TXT or Markdown.";
  } finally {
    for (const field of form.elements) field.disabled = false;
  }
};
