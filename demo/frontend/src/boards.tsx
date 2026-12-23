/**
 * The editorial-board data on the site: a section on each entry page whose
 * venue has a board file, and the cross-board page (/boards/, both languages).
 *
 * Server-only, like journals.tsx: entry-server.tsx exports these to
 * prerender.js, which reads data/editorial-boards/ from disk. Nothing here is
 * imported by the browser bundle, so the board data adds nothing to the JS a
 * page loads; the pages it renders ship no script at all.
 *
 * What is shown is what the data records (data/editorial-boards/README.md):
 * name, role as the journal's page writes it, institution, an ORCID where the
 * page linked one, and the page's address and read date. Names are plain text;
 * the structured data names no person (seo.ts).
 *
 * Who is the same person comes from people-index.json, which
 * build_board_index.py generates with the same-person rule. The index records
 * each person's boards but not which listing on a board is theirs, so
 * `boardData` finds that listing again (same role, same normalized name, or the
 * alias that joined a differently written name) and fails the build if any
 * board of a person on two or more boards cannot be matched to exactly one
 * listing, rather than guessing.
 */
import type { ReactNode } from "react";
import { renderToString } from "react-dom/server";
import { Layout } from "./components/Layout";
import { LANG_TAG, LangContext, localePath, type Lang } from "./i18n";
import { BOARDS_TEXT } from "./locales/meta";
import { BOARDS_PATH, type PageMeta } from "./site";

export type RoleClass = "editor-in-chief" | "editor" | "associate-editor" | "board" | "advisory" | "other";

/** In this order on the page, as build_board_index.py ranks them. */
const RANK: RoleClass[] = ["editor-in-chief", "editor", "associate-editor", "board", "advisory", "other"];

export interface BoardMember {
  name: string;
  role: string;
  role_class: RoleClass;
  affiliation?: string | null;
  orcid?: string | null;
}

/** One data/editorial-boards/<venue>.json file. */
export interface BoardFile {
  venue: string;
  title: string;
  board_url: string;
  read: string;
  members: BoardMember[];
}

export interface PeopleIndex {
  index: Record<string, { name: string; boards: { venue: string; role: string; role_class: RoleClass }[] }>;
}

export interface AliasFile {
  aliases: { listings: { venue: string; name: string }[] }[];
}

interface Person {
  name: string;
  boards: { venue: string; role: string; role_class: RoleClass }[];
}

export interface BoardData {
  boards: Map<string, BoardFile>;
  /** People on two or more boards, by number of boards, then name. */
  multi: Person[];
  /** For a listing ("venue\u0000name") of a person on two or more boards: the other venues. */
  others: Map<string, string[]>;
}

/** How a board is shown: more members than this go inside a <details>. */
const LONG_BOARD = 20;

// The same normalization as build_board_index.py's norm_name.
const TRANSLIT: Record<string, string> = {
  ø: "o", Ø: "O", æ: "ae", Æ: "AE", ß: "ss", ł: "l", Ł: "L", đ: "d", Đ: "D", þ: "th", Þ: "Th", ı: "i", œ: "oe", Œ: "OE",
};
const TITLES = /\b(prof|professor|dr|assoc|assist|asst|em|emeritus|mr|mrs|ms|sir|phd|dphil|md|jr|sr)\b\.?/g;
const fold = (s: string) =>
  [...s]
    .map((c) => TRANSLIT[c] ?? c)
    .join("")
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .toLowerCase();
export const normName = (name: string) =>
  fold(name).replace(/ph\.d/g, "phd").replace(TITLES, " ").replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter(Boolean).join(" ");

const listingKey = (venue: string, name: string) => `${venue}\u0000${name}`;

export function boardData(files: BoardFile[], people: PeopleIndex, aliases: AliasFile): BoardData {
  const boards = new Map(files.map((f) => [f.venue, f]));
  const multi = Object.values(people.index)
    .filter((p) => new Set(p.boards.map((b) => b.venue)).size >= 2)
    .sort((a, b) => b.boards.length - a.boards.length || a.name.localeCompare(b.name, "en"));
  const owner = new Map<string, Person>();
  for (const person of multi) {
    const nn = normName(person.name);
    for (const b of person.boards) {
      const board = boards.get(b.venue);
      if (!board) throw new Error(`boards: people-index.json names ${b.venue}, which has no board file`);
      const sameRole = (m: BoardMember) => m.role === b.role && m.role_class === b.role_class;
      let hits = board.members.filter((m) => sameRole(m) && normName(m.name) === nn);
      if (hits.length === 0) {
        // Joined by a hand-reviewed alias whose listing on this board is written differently.
        const names = new Set(
          aliases.aliases
            .filter((a) => a.listings.some((l) => normName(l.name) === nn) && a.listings.some((l) => l.venue === b.venue))
            .flatMap((a) => a.listings.filter((l) => l.venue === b.venue).map((l) => l.name)),
        );
        hits = board.members.filter((m) => sameRole(m) && names.has(m.name));
      }
      if (hits.length !== 1) {
        throw new Error(`boards: ${person.name} on ${b.venue} (${b.role}) matches ${hits.length} listings; rerun build_board_index.py`);
      }
      const key = listingKey(b.venue, hits[0].name);
      if (owner.has(key) && owner.get(key) !== person) throw new Error(`boards: listing ${hits[0].name} on ${b.venue} belongs to two people`);
      owner.set(key, person);
    }
  }
  const others = new Map<string, string[]>();
  for (const [key, person] of owner) {
    const venue = key.split("\u0000")[0];
    others.set(key, [...new Set(person.boards.map((b) => b.venue))].filter((v) => v !== venue));
  }
  return { boards, multi, others };
}

// ---------- words ----------

interface ClassWords {
  heading: string;
  one: string;
  many: string;
}

const CLASS_WORDS: Record<Lang, Record<RoleClass, ClassWords>> = {
  en: {
    "editor-in-chief": { heading: "Editors-in-chief", one: "editor-in-chief", many: "editors-in-chief" },
    editor: { heading: "Editors", one: "editor", many: "editors" },
    "associate-editor": { heading: "Associate editors", one: "associate editor", many: "associate editors" },
    board: { heading: "Board members", one: "board member", many: "board members" },
    advisory: { heading: "Advisory board", one: "advisory board member", many: "advisory board members" },
    other: { heading: "Other roles", one: "other", many: "other" },
  },
  "zh-Hant": {
    "editor-in-chief": { heading: "總編輯", one: "總編輯", many: "總編輯" },
    editor: { heading: "編輯", one: "編輯", many: "編輯" },
    "associate-editor": { heading: "副編輯", one: "副編輯", many: "副編輯" },
    board: { heading: "編委", one: "編委", many: "編委" },
    advisory: { heading: "顧問委員", one: "顧問委員", many: "顧問委員" },
    other: { heading: "其他職務", one: "其他", many: "其他" },
  },
};

const entryHref = (slug: string, lang: Lang) => localePath(lang, `/journals/${slug}/`);

function JournalLink({ venue, data, slugs, lang, hash = "" }: { venue: string; data: BoardData; slugs: Set<string>; lang: Lang; hash?: string }) {
  const title = data.boards.get(venue)?.title ?? venue;
  return slugs.has(venue) ? <a href={`${entryHref(venue, lang)}${hash}`}>{title}</a> : <>{title}</>;
}

function joinNodes(nodes: ReactNode[], sep: string): ReactNode[] {
  return nodes.flatMap((n, i) => (i === 0 ? [n] : [sep, n]));
}

// ---------- the section on an entry page ----------

interface SectionWords {
  heading: string;
  also: string;
  intro: (url: string, read: string) => ReactNode;
  all: (n: number, counts: string) => string;
  sep: string;
  count: (n: number, name: string) => string;
  fix: (venue: string) => ReactNode;
}

const SECTION: Record<Lang, SectionWords> = {
  en: {
    heading: "Editorial board",
    also: "also on:",
    intro: (url, read) => (
      <>
        As listed on the journal&apos;s own{" "}
        <a href={url} target="_blank" rel="noreferrer">
          board page
        </a>
        , read {read}. Current members only.
      </>
    ),
    all: (n, counts) => `All ${n} members: ${counts}`,
    sep: ", ",
    count: (n, name) => `${n} ${name}`,
    fix: (venue) => (
      <>
        Listed and want to be removed or corrected? Use the{" "}
        <a href={`/contribute/?venue=${encodeURIComponent(venue)}`}>contribute form</a> — removal is made without asking
        why. Who sits on more than one board: <a href={BOARDS_PATH}>Editorial boards across journals</a>.
      </>
    ),
  },
  "zh-Hant": {
    heading: "編輯委員會",
    also: "也擔任：",
    intro: (url, read) => (
      <>
        依期刊自己的
        <a href={url} target="_blank" rel="noreferrer">
          編委名單頁
        </a>
        所列，{read} 讀取。只列現任成員；職稱照原文。
      </>
    ),
    all: (n, counts) => `全部 ${n} 人：${counts}`,
    sep: "、",
    count: (n, name) => `${name} ${n} 人`,
    fix: (venue) => (
      <>
        名列其中，想移除或更正？請用<a href={`/zh-hant/contribute/?venue=${encodeURIComponent(venue)}`}>貢獻表單</a>
        ，移除不問原因。同時擔任多本期刊編委的人，見<a href={localePath("zh-Hant", BOARDS_PATH)}>跨刊編委</a>。
      </>
    ),
  },
};

function MemberLine({ m, venue, data, slugs, lang }: { m: BoardMember; venue: string; data: BoardData; slugs: Set<string>; lang: Lang }) {
  const also = data.others.get(listingKey(venue, m.name)) ?? [];
  return (
    <li>
      {m.name} — {m.role}
      {m.affiliation ? `, ${m.affiliation}` : ""}
      {m.orcid && (
        <>
          {" "}
          · <a href={`https://orcid.org/${m.orcid}`} target="_blank" rel="noreferrer">
            ORCID
          </a>
        </>
      )}
      {also.length > 0 && (
        <span className="board-also">
          {" "}
          <span lang={lang === "en" ? undefined : LANG_TAG[lang]}>{SECTION[lang].also}</span>{" "}
          {joinNodes(
            also.map((v) => <JournalLink key={v} venue={v} data={data} slugs={slugs} lang={lang} />),
            ", ",
          )}
        </span>
      )}
    </li>
  );
}

/** The "Editorial board" section of an entry page, or null if the venue has no board file. */
export function boardSection(data: BoardData, venue: string, slugs: Set<string>, lang: Lang = "en"): ReactNode {
  const board = data.boards.get(venue);
  if (!board || board.members.length === 0) return null;
  const words = CLASS_WORDS[lang];
  const t = SECTION[lang];
  const groups = RANK.map((rc) => [rc, board.members.filter((m) => m.role_class === rc)] as const).filter(([, ms]) => ms.length > 0);
  const list = groups.map(([rc, ms]) => (
    <div key={rc} className="board-group">
      <h3>{words[rc].heading}</h3>
      <ul className="board-list" lang={lang === "en" ? undefined : "en"}>
        {ms.map((m) => (
          <MemberLine key={m.name} m={m} venue={venue} data={data} slugs={slugs} lang={lang} />
        ))}
      </ul>
    </div>
  ));
  const counts = groups.map(([rc, ms]) => t.count(ms.length, ms.length === 1 ? words[rc].one : words[rc].many)).join(t.sep);
  return (
    <section className="prose entry-board" aria-labelledby="editorial-board">
      <h2 id="editorial-board">{t.heading}</h2>
      <p className="entry-meta">
        {t.intro(board.board_url, board.read)}
      </p>
      {board.members.length > LONG_BOARD ? (
        <details className="board-details">
          <summary>{t.all(board.members.length, counts)}</summary>
          {list}
        </details>
      ) : (
        list
      )}
      <p className="entry-meta">
        {t.fix(venue)}
      </p>
    </section>
  );
}

// ---------- the cross-board page ----------

export function boardsPage(lang: Lang, lastmod: string | null): PageMeta {
  return {
    id: "boards",
    lang,
    path: localePath(lang, BOARDS_PATH),
    langPaths: { en: BOARDS_PATH, "zh-Hant": localePath("zh-Hant", BOARDS_PATH) },
    ...BOARDS_TEXT[lang],
    sources: [],
    lastmod,
  };
}

interface PageWords {
  h1: string;
  lede: (people: number, boards: number) => ReactNode;
  read: ReactNode;
  sameHead: string;
  same: ReactNode;
  notHead: string;
  not: ReactNode;
  fixHead: string;
  fix: (lang: Lang) => ReactNode;
  peopleHead: string;
  boardsOf: (n: number) => string;
  journalsHead: string;
  cols: [string, string, string];
  boardPage: string;
}

const PAGE_WORDS: Record<Lang, PageWords> = {
  en: {
    h1: "Editorial boards across journals",
    lede: (people, boards) => (
      <>
        Who sits on the editorial board of more than one of the journals covered so far, as each journal&apos;s own
        board page lists it. Of the {boards} boards read so far, {people} people sit on two or more.
      </>
    ),
    read: (
      <>
        Each board was copied from the journal&apos;s own editorial-board page on the date given in the list of journals
        below. Boards change without notice, so a listing can be out of date. Only current members are listed: past
        editors, people the page marks as deceased and publisher staff are left out. Journal names and roles are given
        as the journals write them.
      </>
    ),
    sameHead: "Who counts as the same person",
    same: (
      <>
        Two listings count as one person when the name and the institution are the same, or when a public source such
        as ORCID shows it is the same person; people who moved institution are joined only with such evidence. So the
        list can miss someone who sits on two boards, but it does not guess.
      </>
    ),
    notHead: "What is not recorded",
    not: (
      <>
        Only the name, role and institution as each journal&apos;s page prints them, and an ORCID where the page links
        one. No e-mail address, nationality or photograph, and no description or rating of anyone.
      </>
    ),
    fixHead: "Corrections and removal",
    fix: (lang) => (
      <>
        If you are listed and something is wrong, or you want your entry removed, use the{" "}
        <a href={localePath(lang, "/contribute/")}>contribute form</a> (no account needed). Removal is made without
        asking why. How removal works is on the <a href={localePath(lang, "/privacy/#editorial-boards")}>Privacy page</a>.
      </>
    ),
    peopleHead: "People on more than one board",
    boardsOf: (n) => `(${n} boards)`,
    journalsHead: "Journals covered",
    cols: ["Journal", "Board page read", "Current members"],
    boardPage: "board page",
  },
  "zh-Hant": {
    h1: "跨刊編委",
    lede: (people, boards) => (
      <>
        目前收錄的期刊中，誰同時在不只一本期刊的編輯委員會，依各刊自己的編委頁面列出。已讀取的 {boards} 個編委會中，有{" "}
        {people} 人同時在兩個以上。
      </>
    ),
    read: (
      <>
        每個編委會都抄自該刊自己的編委頁面，讀取日期列在下方的期刊清單。編委會可能隨時改組而不另行通知，所以名單可能已經過時。只列現任成員：前任編輯、頁面註明已過世的人與出版社職員都不列入。期刊名稱與職稱照各刊頁面的英文原文列出。
      </>
    ),
    sameHead: "怎樣算同一個人",
    same: (
      <>
        兩筆名單在姓名與所屬機構都相同時，或有 ORCID 等公開來源顯示是同一人時，才算同一個人；換過機構的人只在有這類證據時才合併。因此這份名單可能漏掉同時在兩個編委會的人，但不會用猜的。
      </>
    ),
    notHead: "不記錄的內容",
    not: (
      <>
        只記錄各刊頁面上印出的姓名、職稱與所屬機構，頁面有連結時另記 ORCID。不記錄任何人的 email、國籍或照片，也不對任何人做描述或評價。
      </>
    ),
    fixHead: "更正與移除",
    fix: (lang) => (
      <>
        如果你在名單上，發現資料有誤，或希望移除自己的資料，請使用<a href={localePath(lang, "/contribute/")}>貢獻表單</a>
        （不需帳號）。移除不需要說明理由。移除的做法寫在<a href={localePath(lang, "/privacy/#editorial-boards")}>隱私頁</a>。
      </>
    ),
    peopleHead: "同時在多個編委會的人",
    boardsOf: (n) => `（${n} 個編委會）`,
    journalsHead: "收錄的期刊",
    cols: ["期刊", "編委頁面讀取日期", "現任成員"],
    boardPage: "編委頁面",
  },
};

export function renderBoardsPage(page: PageMeta, data: BoardData, slugs: Set<string>): string {
  const w = PAGE_WORDS[page.lang];
  const journals = [...data.boards.values()].sort((a, b) => a.title.localeCompare(b.title, "en"));
  return renderToString(
    <LangContext.Provider value={page.lang}>
      <Layout page={page}>
        <article className="prose boards-page">
          <h1>{w.h1}</h1>
          <p className="lede">{w.lede(data.multi.length, data.boards.size)}</p>
          <p>{w.read}</p>
          <h2 id="same-person">{w.sameHead}</h2>
          <p>{w.same}</p>
          <h2 id="not-recorded">{w.notHead}</h2>
          <p>{w.not}</p>
          <h2 id="corrections">{w.fixHead}</h2>
          <p>{w.fix(page.lang)}</p>
          <h2 id="people">{w.peopleHead}</h2>
          <ul className="board-people">
            {data.multi.map((p) => (
              <li key={`${p.name}\u0000${p.boards[0].venue}`}>
                <span className="board-person">{p.name}</span>{" "}
                <span className="board-count">{w.boardsOf(new Set(p.boards.map((b) => b.venue)).size)}</span>
                <ul>
                  {p.boards.map((b) => (
                    <li key={b.venue}>
                      {b.role}, <JournalLink venue={b.venue} data={data} slugs={slugs} lang={page.lang} />
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
          <h2 id="journals">{w.journalsHead}</h2>
          <div className="table-scroll">
            <table className="plain-table">
              <thead>
                <tr>
                  {w.cols.map((c) => (
                    <th key={c} scope="col">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {journals.map((j) => (
                  <tr key={j.venue}>
                    <th scope="row">
                      <JournalLink venue={j.venue} data={data} slugs={slugs} lang={page.lang} hash="#editorial-board" />
                    </th>
                    <td>
                      {j.read} (
                      <a href={j.board_url} target="_blank" rel="noreferrer">
                        {w.boardPage}
                      </a>
                      )
                    </td>
                    <td>{j.members.length}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      </Layout>
    </LangContext.Provider>,
  );
}
