const stop = new Set("a an are as at be by do does for from how i in is it of on or that the to was were what when where which who why with".split(" "));
const words = text => (text.normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu) || [])
  .filter(word => !stop.has(word));

export function search(pages, query) {
  const terms = [...new Set(words(query))];
  if (!terms.length) return [];
  const parts = pages.flatMap((page,index) => {
    const text = page.replace(/\s+/g, " ").trim();
    const chunks = [];
    for (let start=0; start<text.length; start+=440) {
      const end = Math.min(start + 520, text.length);
      const passage = text.slice(start, end);
      const counts = new Map();
      for (const word of words(passage)) counts.set(word,(counts.get(word)||0)+1);
      chunks.push({page:index+1, passage:chunks.length+1, counts,
        text:(start ? "…" : "") + passage + (end<text.length ? "…" : "")});
      if (end===text.length) break;
    }
    return chunks;
  });
  const idf = terms.map(word => Math.log(1 + (parts.length+1) /
    (1 + parts.filter(p => p.counts.has(word)).length)));
  for (const part of parts) {
    part.score = terms.reduce((sum,word,i) =>
      sum + idf[i] * Math.log1p(part.counts.get(word) || 0),0);
  }
  return parts.filter(p=>p.score>0).sort((a,b)=>b.score-a.score).slice(0,5);
}
