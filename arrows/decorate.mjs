// Optional web/Electron adapter. Call once after rendering a report's Markdown.
// No DOM observers, global font overrides or session-time capability checks.
const marks = new Map([/* MARKS */]);

export function decorateArrows(report) {
  const doc = report.ownerDocument;
  const walker = doc.createTreeWalker(report, 4); // SHOW_TEXT
  const nodes = [];
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (node.parentElement?.closest('code,pre,script,style,textarea,.kindgpt-arrow,[contenteditable]')) continue;
    if (Array.from(node.data).some(ch => marks.has(ch))) nodes.push(node);
  }
  for (const node of nodes) {
    const fragment = doc.createDocumentFragment();
    let start = 0, position = 0;
    for (const ch of node.data) {
      if (marks.has(ch)) {
        if (position > start) fragment.append(node.data.slice(start, position));
        const icon = doc.createElement('span');
        icon.className = 'kindgpt-arrow';
        icon.setAttribute('role', 'img');
        icon.setAttribute('aria-label', marks.get(ch));
        icon.textContent = ch;
        fragment.append(icon);
        start = position + ch.length;
      }
      position += ch.length;
    }
    fragment.append(node.data.slice(start));
    node.replaceWith(fragment);
  }
}
