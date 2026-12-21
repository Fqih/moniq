import { test } from "node:test";
import assert from "node:assert/strict";
import { validateAmount } from "./validate.ts";

test("nominal sah", () => {
  for (const v of ["1", "18000", "9007199254740991"]) assert.equal(validateAmount(v), null);
});

test("nominal tidak sah ditolak", () => {
  for (const v of ["", "0", "-5", "1.5", "1,5", "abc", " 100", "0100", "9007199254740993"]) {
    assert.notEqual(validateAmount(v), null, v);
  }
});

import { validateInteger } from "./validate.ts";

test("bilangan bulat bertanda", () => {
  for (const v of ["0", "-5", "250000"]) assert.equal(validateInteger(v), null, v);
  for (const v of ["", "-", "1.5", "abc", "-0", "9007199254740993"]) assert.notEqual(validateInteger(v), null, v);
});
