export function normalizeArchive(item) {
  return {
    id: item.id,
    title: item.title,
    grade: item.metadata?.grade || 'E',
    category: item.metadata?.category || item.source,
    categoryValue: item.metadata?.category_value || 'research',
    date: item.original_date || '',
    source: item.source,
    description: item.summary || '四渡赤水史料库收录文献',
    content: item.content,
    filePath: item.file_path,
    externalUrl: item.metadata?.external_url,
    relatedEvents: item.metadata?.related_events || [],
    relatedPersons: item.metadata?.related_persons || []
  }
}
