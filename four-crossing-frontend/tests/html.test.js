import test from 'node:test'
import assert from 'node:assert/strict'

import { escapeHtml } from '../src/utils/html.js'


test('escapes untrusted HTML before v-html rendering', () => {
  const value = escapeHtml('<img src=x onerror="alert(1)"> & text')

  assert.equal(
    value,
    '&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; text'
  )
})
