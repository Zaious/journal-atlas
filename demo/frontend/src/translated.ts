/**
 * Keeps React and the browser's page translation out of each other's way.
 *
 * Chrome's translation takes each text node out of the page and puts
 * <font><font>translated text</font></font> in its place, while React goes on
 * using the node that is gone. Removing it, or inserting something before it,
 * throws NotFoundError and takes the page down; changing its text changes
 * nothing on the screen. Turning translation off (translate="no") would be the
 * easy way out and the wrong one: readers need it.
 *
 * So this remembers which <font> stands in for which text node, and
 * - when React removes or inserts before the node that is gone, the <font> is
 *   used instead;
 * - when React changes its text, the node goes back into the page in place of
 *   the <font>, and the translation picks it up again like any new text.
 *
 * Calls that would have worked anyway are untouched. scripts/translate-check.mjs
 * runs the built site under a translation.
 */
export function keepUpWithTranslation(root: Node): void {
  const standIn = new WeakMap<Node, ChildNode>();
  const taken = new WeakSet<Node>();

  const read = (records: MutationRecord[]) => {
    for (const r of records) {
      if (r.type === "characterData") {
        const font = standIn.get(r.target);
        if (font?.parentNode && !r.target.parentNode) font.replaceWith(r.target);
        continue;
      }
      for (const gone of r.removedNodes) {
        if (gone.nodeType !== Node.TEXT_NODE || gone.parentNode) continue;
        const font = [...r.addedNodes, r.previousSibling, r.nextSibling].find((n) => n?.nodeName === "FONT" && !taken.has(n));
        if (!font) continue;
        taken.add(font);
        standIn.set(gone, font as ChildNode);
        changes.observe(gone, { characterData: true });
      }
    }
  };
  const changes = new MutationObserver(read);
  changes.observe(root, { childList: true, subtree: true });

  /** What is in `parent` for `node`: the node itself, or what a translation put there. */
  const present = (parent: Node, node: Node): Node | null => {
    if (node.parentNode === parent) return node;
    read(changes.takeRecords());
    if (node.parentNode === parent) return node;
    const font = standIn.get(node);
    return font?.parentNode === parent ? font : null;
  };

  const { removeChild, insertBefore } = Node.prototype;
  Node.prototype.removeChild = function <T extends Node>(this: Node, child: T): T {
    const there = present(this, child);
    if (there) removeChild.call(this, there);
    // Moved elsewhere by the translation, or gone already: either way it must not stay.
    else if (child.parentNode) removeChild.call(child.parentNode, child);
    return child;
  };
  Node.prototype.insertBefore = function <T extends Node>(this: Node, node: T, before: Node | null): T {
    insertBefore.call(this, node, before && present(this, before));
    return node;
  };
}
