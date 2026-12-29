import {test} from "node:test";
import assert from "node:assert/strict";
import {search} from "./search.mjs";
test("keeps page numbers, favors matches and supports Unicode",()=>{
  const hits=search(["Monday is closed.", "Café is open on Monday."], "When is the café open?");
  assert.equal(hits[0].page,2);
  assert.equal(hits[0].text, "Café is open on Monday.");
});
test("returns zero on unrelated questions",()=>{
  assert.deepEqual(search(["Friday."], "Sunday?"), []);
});
test("finds passages beyond the first chunk",()=>{
  assert.ok(search(["data ".repeat(130)+"receipt"],"receipt")[0].passage>1);
});
