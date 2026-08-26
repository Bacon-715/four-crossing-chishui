import test from 'node:test'
import assert from 'node:assert/strict'

import { normalizeArchive } from '../src/utils/archive.js'

test('normalizes backend archive metadata for the archive view', () => {
  const archive = normalizeArchive({
    id: 'arc_1',
    title: '测试档案',
    source: '红军电报',
    original_date: '1935-03-20',
    summary: '摘要',
    file_path: '/api/evidence/archive/arc_1/content',
    metadata: {
      grade: 'A',
      category: '红军电报',
      category_value: 'rma'
    }
  })

  assert.equal(archive.grade, 'A')
  assert.equal(archive.categoryValue, 'rma')
  assert.equal(archive.filePath, '/api/evidence/archive/arc_1/content')
})
